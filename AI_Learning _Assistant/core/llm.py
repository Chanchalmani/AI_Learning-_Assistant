import json
import re
from typing import Any, TypeVar

import requests
from pydantic import BaseModel, ValidationError

from core.config import settings
from core.exceptions import LLMError, ParsingError

SchemaT = TypeVar("SchemaT", bound=BaseModel)


class OllamaClient:
    def __init__(self) -> None:
        self.base_url = settings.ollama_base_url.rstrip("/")
        self.model = settings.ollama_model
        self.embedding_model = settings.ollama_embedding_model

    def generate_json(self, prompt: str, schema: type[SchemaT]) -> SchemaT:
        response = self._generate(prompt)
        payload = self._extract_json(response)
        try:
            return schema.model_validate(payload)
        except ValidationError as exc:
            raise ParsingError(f"Llama 3 response did not match the expected schema: {exc}") from exc

    def embed(self, text: str) -> list[float]:
        return self._embed(text)

    def embed_query(self, text: str) -> list[float]:
        return self._embed(text)

    def _generate(self, prompt: str) -> str:
        try:
            response = requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "format": "json",
                    "options": {"temperature": 0.35},
                },
                timeout=180,
            )
            response.raise_for_status()
        except requests.RequestException as exc:
            raise LLMError(f"Ollama generation request failed: {exc}") from exc

        payload = response.json()
        text = payload.get("response", "")
        if not text:
            raise LLMError("Ollama returned an empty response.")
        return text

    def _embed(self, text: str) -> list[float]:
        try:
            response = requests.post(
                f"{self.base_url}/api/embed",
                json={"model": self.embedding_model, "input": text},
                timeout=120,
            )
            response.raise_for_status()
            payload = response.json()
            embeddings = payload.get("embeddings")
            if embeddings and isinstance(embeddings, list):
                first_embedding = embeddings[0]
                if first_embedding:
                    return first_embedding
        except requests.RequestException:
            pass

        try:
            response = requests.post(
                f"{self.base_url}/api/embeddings",
                json={"model": self.embedding_model, "prompt": text},
                timeout=120,
            )
            response.raise_for_status()
        except requests.RequestException as exc:
            raise LLMError(f"Ollama embedding request failed: {exc}") from exc

        embedding = response.json().get("embedding")
        if not embedding:
            raise LLMError("Ollama embedding response did not include an embedding.")
        return embedding

    @staticmethod
    def _extract_json(text: str) -> dict[str, Any]:
        cleaned = text.strip()
        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
            cleaned = re.sub(r"\s*```$", "", cleaned)

        try:
            parsed = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            match = re.search(r"\{.*\}", cleaned, re.DOTALL)
            if not match:
                raise ParsingError("Llama 3 response was not valid JSON.") from exc
            try:
                parsed = json.loads(match.group(0))
            except json.JSONDecodeError as nested_exc:
                raise ParsingError("Llama 3 response was not valid JSON.") from nested_exc

        if not isinstance(parsed, dict):
            raise ParsingError("Llama 3 response must be a JSON object.")
        return parsed


def get_llm() -> OllamaClient:
    return OllamaClient()
