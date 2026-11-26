import asyncio
from fastapi import APIRouter
from pydantic import BaseModel, Field
from typing import Optional
from services.data_service import get_all_locations, get_location_by_id
from services.weather_service import get_weather_data
from services.river_service import haversine_km
from ml.predict import run_prediction

router = APIRouter(prefix="/api", tags=["Relocation"])


class RelocationRequest(BaseModel):
    source_location_id: Optional[str] = None
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    top_n: int = Field(default=3, ge=1, le=10)


@router.post("/relocation")
async def recommend_relocation(req: RelocationRequest):
    src_lat, src_lon = req.latitude, req.longitude
    if req.source_location_id:
        loc = get_location_by_id(req.source_location_id)
        if loc:
            src_lat = float(loc["latitude"])
            src_lon = float(loc["longitude"])

    locations = get_all_locations()
    max_elev = max((float(x["elevation_m"]) for x in locations), default=1.0)
    max_river = max((float(x["river_distance_km"]) for x in locations), default=1.0)

    filtered = []
    for loc in locations:
        if req.source_location_id and str(loc["location_id"]) == str(req.source_location_id):
            continue

        lat, lon = float(loc["latitude"]), float(loc["longitude"])
        dist_km = haversine_km(src_lat, src_lon, lat, lon)
        if dist_km < 0.5:
            continue
        filtered.append((loc, lat, lon, dist_km))

    weathers = await asyncio.gather(
        *(get_weather_data(lat, lon) for _, lat, lon, _ in filtered)
    )

    candidates = []
    for (loc, lat, lon, dist_km), weather in zip(filtered, weathers):
        features = {
            "rainfall_3d_mm": weather["rainfall_3d_mm"],
            "rainfall_7d_mm": weather["rainfall_7d_mm"],
            "rainfall_14d_mm": weather["rainfall_14d_mm"],
            "mean_temp_c": weather["mean_temp_c"],
            "elevation_m": float(loc["elevation_m"]),
            "river_distance_km": float(loc["river_distance_km"]),
            "population_density": float(loc["population_density"]),
        }
        pred = run_prediction(features)

        flood_safety = 100.0 - pred["anomaly_risk_score"]
        elev_score = (float(loc["elevation_m"]) / max_elev) * 100.0
        river_score = (float(loc["river_distance_km"]) / max_river) * 100.0
        road_score = float(loc.get("road_accessibility", 75))
        facility_score = float(loc.get("essential_facilities", 75))

        composite_safety = round(
            (flood_safety * 0.35)
            + (elev_score * 0.15)
            + (river_score * 0.15)
            + (road_score * 0.15)
            + (facility_score * 0.20),
            2,
        )

        candidates.append({
            "location_id": loc["location_id"],
            "name": loc["name"],
            "latitude": lat,
            "longitude": lon,
            "distance_km": dist_km,
            "composite_safety_score": composite_safety,
            "risk_level": pred["risk_level"],
            "elevation_m": float(loc["elevation_m"]),
            "river_distance_km": float(loc["river_distance_km"]),
            "road_accessibility": road_score,
            "essential_facilities": facility_score,
        })

    candidates.sort(key=lambda c: c["composite_safety_score"], reverse=True)
    return candidates[: req.top_n]