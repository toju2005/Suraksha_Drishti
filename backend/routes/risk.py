import asyncio
from fastapi import APIRouter
from services.data_service import get_all_locations
from services.weather_service import get_weather_data
from ml.predict import run_prediction

router = APIRouter(prefix="/api", tags=["Risk Zones"])


@router.get("/risk-zones")
async def get_risk_zones():
    locations = get_all_locations()
    weathers = await asyncio.gather(
        *(get_weather_data(float(loc["latitude"]), float(loc["longitude"])) for loc in locations)
    )
    zones = []

    for loc, weather in zip(locations, weathers):
        lat, lon = float(loc["latitude"]), float(loc["longitude"])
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
        zones.append({
            "location_id": loc["location_id"],
            "name": loc["name"],
            "latitude": lat,
            "longitude": lon,
            "anomaly_risk_score": pred["anomaly_risk_score"],
            "risk_level": pred["risk_level"],
            "zone_color": pred["zone_color"],
        })

    return zones