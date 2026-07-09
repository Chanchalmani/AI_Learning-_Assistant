from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


class LearningAssistantError(Exception):
    status_code = 500
    error = "learning_assistant_error"

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class LLMError(LearningAssistantError):
    status_code = 502
    error = "llm_error"


class NotFoundError(LearningAssistantError):
    status_code = 404
    error = "not_found"


class ParsingError(LearningAssistantError):
    status_code = 502
    error = "parsing_error"


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(LearningAssistantError)
    async def learning_assistant_exception_handler(
        request: Request,
        exc: LearningAssistantError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message, "error": exc.error},
        )

    @app.exception_handler(Exception)
    async def unexpected_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=500,
            content={"detail": "Unexpected server error.", "error": "internal_server_error"},
        )
