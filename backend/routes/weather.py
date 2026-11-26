from fastapi import APIRouter, Query
from services.weather_service import get_weather_data

router = APIRouter(prefix="/api", tags=["Weather"])


@router.get("/weather")
async def fetch_weather(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
):
    return await get_weather_data(lat, lon)