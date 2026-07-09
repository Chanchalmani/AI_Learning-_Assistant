from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from models.database import get_db
from schemas.project import ProjectRequest, ProjectResponse
from services.project_service import ProjectService

router = APIRouter(prefix="/project", tags=["project"])


@router.post("", response_model=ProjectResponse)
def recommend_project(request: ProjectRequest, db: Session = Depends(get_db)) -> ProjectResponse:
    return ProjectService(db).recommend_project(request)
