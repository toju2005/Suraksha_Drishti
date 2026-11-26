from fastapi import APIRouter
from pydantic import BaseModel, Field
from typing import Optional
from services.weather_service import get_weather_data
from services.geography_service import get_elevation, get_population_density
from services.river_service import get_nearest_river_distance_km
from services.data_service import get_location_by_id
from ml.predict import run_prediction

router = APIRouter(prefix="/api", tags=["Prediction"])


class PredictRequest(BaseModel):
    location_id: Optional[str] = None
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    population_density: Optional[float] = None
    extra_rainfall_mm: float = Field(default=0.0, ge=0.0, le=500.0)


@router.post("/predict")
async def predict_flood(req: PredictRequest):
    lat, lon = req.latitude, req.longitude
    pop_density = req.population_density
    elevation = None
    river_dist = None

    if req.location_id:
        loc = get_location_by_id(req.location_id)
        if loc:
            lat = float(loc["latitude"])
            lon = float(loc["longitude"])
            elevation = float(loc["elevation_m"])
            river_dist = float(loc["river_distance_km"])
            pop_density = float(loc["population_density"])

    weather = await get_weather_data(lat, lon)
    if elevation is None:
        elevation = await get_elevation(lat, lon)
    if river_dist is None:
        river_dist = await get_nearest_river_distance_km(lat, lon)
    if pop_density is None:
        pop_density = await get_population_density(lat, lon)

    extra = float(req.extra_rainfall_mm or 0.0)
    features = {
        "rainfall_3d_mm": round(weather["rainfall_3d_mm"] + extra, 2),
        "rainfall_7d_mm": round(weather["rainfall_7d_mm"] + extra, 2),
        "rainfall_14d_mm": round(weather["rainfall_14d_mm"] + extra, 2),
        "mean_temp_c": weather["mean_temp_c"],
        "elevation_m": elevation,
        "river_distance_km": river_dist,
        "population_density": pop_density,
    }

    prediction = run_prediction(features)
    return {
        "location_id": req.location_id,
        "latitude": lat,
        "longitude": lon,
        "features": features,
        **prediction,
    }