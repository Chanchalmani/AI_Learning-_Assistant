import json

from sqlalchemy.orm import Session

from core.llm import get_llm
from core.rag import RoadmapVectorStore
from models.roadmap import RoadmapRecord
from prompts.templates import roadmap_prompt
from schemas.roadmap import RoadmapRequest, RoadmapResponse


class RoadmapService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create_roadmap(self, request: RoadmapRequest) -> RoadmapResponse:
        llm = get_llm()
        roadmap = llm.generate_json(roadmap_prompt(request), RoadmapResponse)
        roadmap.goal_title = request.goal_title

        record = RoadmapRecord(
            id=roadmap.roadmap_id,
            goal_title=roadmap.goal_title,
            payload_json=roadmap.model_dump_json(),
        )
        self.db.add(record)
        self.db.commit()

        RoadmapVectorStore().index_roadmap(roadmap, llm)
        return roadmap

    def get_roadmap(self, roadmap_id: str) -> RoadmapResponse | None:
        record = self.db.get(RoadmapRecord, roadmap_id)
        if not record:
            return None
        return RoadmapResponse.model_validate(json.loads(record.payload_json))
