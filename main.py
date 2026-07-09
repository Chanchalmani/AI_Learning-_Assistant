from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from core.config import settings
from core.exceptions import register_exception_handlers
from models.database import Base, engine
from models import chat_history, roadmap  # noqa: F401
from routers import chat, project, roadmap as roadmap_router


def create_app() -> FastAPI:
    Base.metadata.create_all(bind=engine)

    app = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        description="AI Learning Assistant backend powered by local Llama 3, SQLite, and ChromaDB.",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)
    app.include_router(roadmap_router.router)
    app.include_router(project.router)
    app.include_router(chat.router)

    @app.get("/health", tags=["health"])
    def health_check() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
