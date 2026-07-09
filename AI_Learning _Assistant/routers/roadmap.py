from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from models.database import get_db
from schemas.roadmap import RoadmapRequest, RoadmapResponse
from services.roadmap_service import RoadmapService

router = APIRouter(prefix="/roadmap", tags=["roadmap"])


@router.post("", response_model=RoadmapResponse, status_code=status.HTTP_201_CREATED)
def create_roadmap(request: RoadmapRequest, db: Session = Depends(get_db)) -> RoadmapResponse:
    return RoadmapService(db).create_roadmap(request)
