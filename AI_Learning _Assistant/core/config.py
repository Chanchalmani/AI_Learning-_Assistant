from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AI Learning Assistant"
    ollama_base_url: str = Field(default="http://127.0.0.1:11434", validation_alias="OLLAMA_BASE_URL")
    ollama_model: str = Field(default="llama3.2:3b", validation_alias="OLLAMA_MODEL")
    ollama_embedding_model: str = Field(default="llama3.2:3b", validation_alias="OLLAMA_EMBEDDING_MODEL")
    database_url: str = Field(default="sqlite:///./data/learning_assistant.db", validation_alias="DATABASE_URL")
    chroma_path: str = Field(default="./data/chroma", validation_alias="CHROMA_PATH")
    cors_origins: list[str] = ["*"]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def data_dir(self) -> Path:
        return Path("./data")


settings = Settings()
