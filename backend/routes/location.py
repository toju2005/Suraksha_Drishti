from fastapi import APIRouter, HTTPException, Query
from typing import Optional
from services.data_service import get_all_locations, get_location_by_id, get_flood_history
from services.db_service import get_saved_predictions

router = APIRouter(prefix="/api", tags=["Locations & History"])


@router.get("/locations")
def list_locations():
    return get_all_locations()


@router.get("/locations/{location_id}")
def location_detail(location_id: str):
    loc = get_location_by_id(location_id)
    if not loc:
        raise HTTPException(status_code=404, detail="Location not found")
    return loc


@router.get("/history")
def flood_history(location_id: Optional[str] = Query(default=None)):
    history = get_flood_history(location_id)
    if location_id:
        loc = get_location_by_id(location_id)
        if loc and loc.get("saved_id"):
            return history + get_saved_predictions(f"SAVED-{loc['saved_id']}")
    return history + get_saved_predictions(location_id)