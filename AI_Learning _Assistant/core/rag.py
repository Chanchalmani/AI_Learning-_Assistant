from uuid import uuid4

import chromadb

from core.config import settings
from core.llm import OllamaClient
from schemas.roadmap import RoadmapResponse, Task


class RoadmapVectorStore:
    def __init__(self) -> None:
        self.client = chromadb.PersistentClient(path=settings.chroma_path)
        self.collection = self.client.get_or_create_collection(name="roadmap_chunks")

    def index_roadmap(self, roadmap: RoadmapResponse, llm: OllamaClient) -> None:
        chunks = self._roadmap_chunks(roadmap)
        if not chunks:
            return

        ids = [f"{roadmap.roadmap_id}:{uuid4()}" for _ in chunks]
        embeddings = [llm.embed(chunk) for chunk in chunks]
        metadatas = [{"roadmap_id": roadmap.roadmap_id} for _ in chunks]

        self.collection.upsert(
            ids=ids,
            documents=chunks,
            embeddings=embeddings,
            metadatas=metadatas,
        )

    def retrieve(self, roadmap_id: str, query: str, llm: OllamaClient, limit: int = 5) -> list[str]:
        embedding = llm.embed_query(query)
        result = self.collection.query(
            query_embeddings=[embedding],
            n_results=limit,
            where={"roadmap_id": roadmap_id},
        )
        documents = result.get("documents") or [[]]
        return documents[0]

    @staticmethod
    def _roadmap_chunks(roadmap: RoadmapResponse) -> list[str]:
        chunks: list[str] = []
        for skill in roadmap.skills:
            for task in skill.tasks:
                chunks.append(RoadmapVectorStore._task_chunk(roadmap, skill.name, task))
        return chunks

    @staticmethod
    def _task_chunk(roadmap: RoadmapResponse, skill_name: str, task: Task) -> str:
        subtasks = "\n".join(f"- {subtask}" for subtask in task.subtasks)
        resources = "\n".join(f"- {resource}" for resource in task.resources)
        return (
            f"Roadmap: {roadmap.goal_title}\n"
            f"Skill: {skill_name}\n"
            f"Task: {task.title}\n"
            f"Description: {task.description}\n"
            f"Estimated hours: {task.estimated_hours}\n"
            f"Subtasks:\n{subtasks}\n"
            f"Resources:\n{resources}"
        )
