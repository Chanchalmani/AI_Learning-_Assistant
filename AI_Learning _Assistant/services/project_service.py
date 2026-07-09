from sqlalchemy.orm import Session

from core.exceptions import NotFoundError
from core.llm import get_llm
from models.roadmap import RoadmapRecord
from prompts.templates import project_prompt
from schemas.project import ProjectRequest, ProjectResponse
from schemas.roadmap import RoadmapResponse


class ProjectService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def recommend_project(self, request: ProjectRequest) -> ProjectResponse:
        llm = get_llm()
        context = self._build_context(request)
        return llm.generate_json(project_prompt(context), ProjectResponse)

    def _build_context(self, request: ProjectRequest) -> str:
        if request.roadmap_id:
            record = self.db.get(RoadmapRecord, request.roadmap_id)
            if not record:
                raise NotFoundError(f"Roadmap '{request.roadmap_id}' was not found.")

            roadmap = RoadmapResponse.model_validate_json(record.payload_json)
            skills = ", ".join(skill.name for skill in roadmap.skills)
            milestones = "\n".join(f"- {milestone}" for milestone in roadmap.milestones)
            return (
                f"Goal: {roadmap.goal_title}\n"
                f"Summary: {roadmap.summary}\n"
                f"Skills: {skills}\n"
                f"Milestones:\n{milestones}"
            )

        skills = ", ".join(request.skills or [])
        return f"Goal: {request.goal_title}\nSkills: {skills}"
