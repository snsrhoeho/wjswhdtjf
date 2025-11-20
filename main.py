from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

import crud
from container import llm_manager
from core.errors import (
    AppError,
    app_error_handler,
    unhandled_error_handler,
    validation_error_handler,
)
from database import SessionLocal, init_db
from routers.creation_router import router as creation_router
from routers.interaction_router import router as interaction_router
from routers.session_router import router as session_router
from routers.voice_chat_router import router as voice_chat_router
from schemas.common import CharacterState


class PromptRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    user_input: str


class PromptResponse(BaseModel):
    response: str
    emotion: dict


app = FastAPI(
    title="Voice Companion Backend",
    version="2.0.0",
    description="FastAPI backend with STT/LLM/TTS, session history, interaction, and creation pipeline.",
)

Path("static").mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")
if Path("imeage").exists():
    app.mount("/imeage", StaticFiles(directory="imeage"), name="imeage")

app.add_exception_handler(AppError, app_error_handler)
app.add_exception_handler(RequestValidationError, validation_error_handler)
app.add_exception_handler(Exception, unhandled_error_handler)

app.include_router(voice_chat_router)
app.include_router(interaction_router)
app.include_router(creation_router)
app.include_router(session_router)


@app.on_event("startup")
def on_startup() -> None:
    init_db()


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/prompt", response_model=PromptResponse)
def prompt(req: PromptRequest) -> PromptResponse:
    db: Session = SessionLocal()
    try:
        persona = llm_manager._default_persona_profile()
        result = llm_manager.generate_dialogue(
            user_text=req.user_input,
            history=[],
            persona_profile=persona,
            character_state=CharacterState(),
        )
        crud.save_chat_log(db, req.user_input, result.text)
        return PromptResponse(response=result.text, emotion=result.emotion.model_dump())
    finally:
        db.close()
