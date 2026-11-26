from fastapi import APIRouter
from ml.predict import run_prediction
from services.weather_service import get_batch_flood_and_weather

router = APIRouter(prefix="/api", tags=["Live Alerts"])

FLOOD_BASIN_CITIES = [
    {"id": "ALT01", "name": "Howrah (Hooghly River)", "latitude": 22.5958, "longitude": 88.2636, "elevation_m": 8.0},
    {"id": "ALT02", "name": "Kolkata (Hooghly Basin)", "latitude": 22.5726, "longitude": 88.3639, "elevation_m": 9.0},
    {"id": "ALT03", "name": "Guwahati (Brahmaputra)", "latitude": 26.1445, "longitude": 91.7362, "elevation_m": 55.0},
    {"id": "ALT04", "name": "Patna (Ganga Basin)", "latitude": 25.5941, "longitude": 85.1376, "elevation_m": 53.0},
    {"id": "ALT05", "name": "Silchar (Barak River)", "latitude": 24.8333, "longitude": 92.7789, "elevation_m": 22.0},
    {"id": "ALT06", "name": "Cuttack (Mahanadi)", "latitude": 20.4625, "longitude": 85.8830, "elevation_m": 36.0},
    {"id": "ALT07", "name": "Dibrugarh (Brahmaputra)", "latitude": 27.4728, "longitude": 94.9120, "elevation_m": 108.0},
    {"id": "ALT08", "name": "Bhagalpur (Ganga)", "latitude": 25.2425, "longitude": 86.9842, "elevation_m": 42.0},
    {"id": "ALT09", "name": "Malda (Mahananda)", "latitude": 25.0108, "longitude": 88.1411, "elevation_m": 17.0},
    {"id": "ALT10", "name": "Surat (Tapi River)", "latitude": 21.1702, "longitude": 72.8311, "elevation_m": 13.0},
    {"id": "ALT11", "name": "Gorakhpur (Rapti)", "latitude": 26.7606, "longitude": 83.3732, "elevation_m": 84.0},
    {"id": "ALT12", "name": "Srinagar (Jhelum)", "latitude": 34.0837, "longitude": 74.7973, "elevation_m": 1585.0},
]


@router.get("/live-alerts")
async def get_live_alerts():
    entries = await get_batch_flood_and_weather(FLOOD_BASIN_CITIES)
    alerts = []

    for item in entries:
        features = {
            "rainfall_3d_mm": item["rainfall_3d_mm"],
            "rainfall_7d_mm": item["rainfall_7d_mm"],
            "rainfall_14d_mm": item["rainfall_14d_mm"],
            "mean_temp_c": item["mean_temp_c"],
            "elevation_m": item["elevation_m"],
            "river_distance_km": 0.8,
            "population_density": 10000.0,
        }
        pred = run_prediction(features)
        risk_score = pred["anomaly_risk_score"]
        discharge = item["river_discharge"]
        d_mean = item["river_discharge_mean"]
        d_max = item["river_discharge_max"]

        approaches_max = (
            d_max > 0
            and d_max > (d_mean * 1.1)
            and discharge >= (d_max * 0.90)
            and discharge >= 100.0
        )
        exceeds_mean = d_mean > 0 and discharge > (2.5 * d_mean)
        high_risk_score = risk_score > 75.0

        if approaches_max or exceeds_mean or high_risk_score:
            reasons = []
            if approaches_max:
                reasons.append("Discharge near/above max")
            if exceeds_mean:
                reasons.append("Discharge > 2.5x mean")
            if high_risk_score:
                reasons.append("Risk score > 75")

            alerts.append({
                "id": item["id"],
                "name": item["name"],
                "latitude": item["latitude"],
                "longitude": item["longitude"],
                "river_discharge": discharge,
                "river_discharge_mean": d_mean,
                "river_discharge_max": d_max,
                "risk_score": risk_score,
                "risk_level": pred["risk_level"],
                "trigger_reason": " · ".join(reasons),
            })

    alerts.sort(key=lambda a: a["risk_score"], reverse=True)
    return {"alerts": alerts, "total_monitored": len(FLOOD_BASIN_CITIES)}
