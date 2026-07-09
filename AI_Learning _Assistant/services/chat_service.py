from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from core.exceptions import NotFoundError
from core.llm import get_llm
from core.rag import RoadmapVectorStore
from models.chat_history import ChatMessageRecord
from models.roadmap import RoadmapRecord
from prompts.templates import chat_prompt
from schemas.chat import ChatRequest, ChatResponse


class ChatService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def chat(self, request: ChatRequest) -> ChatResponse:
        record = self.db.get(RoadmapRecord, request.roadmap_id)
        if not record:
            raise NotFoundError(f"Roadmap '{request.roadmap_id}' was not found.")

        session_id = request.session_id or str(uuid4())
        llm = get_llm()
        history = self._format_history(session_id)
        rag_context = self._format_rag_context(
            RoadmapVectorStore().retrieve(request.roadmap_id, request.message, llm)
        )

        response = llm.generate_json(
            chat_prompt(
                rag_context=rag_context,
                history=history,
                message=request.message,
            ),
            ChatResponse,
        )
        response.session_id = session_id

        self._save_message(session_id, request.roadmap_id, "user", request.message)
        self._save_message(session_id, request.roadmap_id, "assistant", response.response)
        self.db.commit()
        return response

    def _format_history(self, session_id: str, limit: int = 12) -> str:
        statement = (
            select(ChatMessageRecord)
            .where(ChatMessageRecord.session_id == session_id)
            .order_by(ChatMessageRecord.created_at.desc())
            .limit(limit)
        )
        messages = list(reversed(self.db.scalars(statement).all()))
        if not messages:
            return "No previous messages."
        return "\n".join(f"{message.role}: {message.content}" for message in messages)

    @staticmethod
    def _format_rag_context(chunks: list[str]) -> str:
        if not chunks:
            return "No relevant roadmap sections found."
        return "\n\n---\n\n".join(chunks)

    def _save_message(self, session_id: str, roadmap_id: str, role: str, content: str) -> None:
        self.db.add(
            ChatMessageRecord(
                session_id=session_id,
                roadmap_id=roadmap_id,
                role=role,
                content=content,
            )
        )
