from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Any, Optional
from services.db_service import (
    delete_saved_prediction,
    get_saved_predictions,
    save_prediction,
)

router = APIRouter(prefix="/api", tags=["Saved Predictions"])


class SavePredictionRequest(BaseModel):
    location_id: Optional[str] = None
    location_name: Optional[str] = None
    latitude: float
    longitude: float
    anomaly_risk_score: float
    risk_level: str
    zone_color: str
    features: dict[str, Any] = {}


@router.post("/saved-predictions")
def create_saved_prediction(req: SavePredictionRequest):
    return save_prediction(req.model_dump())


@router.get("/saved-predictions")
def list_saved_predictions(location_id: Optional[str] = Query(default=None)):
    return get_saved_predictions(location_id)


@router.delete("/saved-predictions/{record_id}")
def remove_saved_prediction(record_id: int):
    if not delete_saved_prediction(record_id):
        raise HTTPException(status_code=404, detail="Saved prediction not found")
    return {"deleted": True, "id": record_id}
