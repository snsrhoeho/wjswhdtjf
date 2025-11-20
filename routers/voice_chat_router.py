from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.orm import Session

from container import llm_manager, session_manager, stt_service, tts_service
from core.errors import AppError
from database import get_db
from schemas.common import CharacterState
from schemas.voice import VoiceChatResponse

router = APIRouter(tags=["voice-chat"])


def _parse_character_state(raw: str | None) -> CharacterState | None:
    if not raw:
        return None
    try:
        payload: Any = json.loads(raw)
        if not isinstance(payload, dict):
            raise ValueError("character_state must be a JSON object")
        return CharacterState.model_validate(payload)
    except Exception as exc:
        raise AppError(
            code="INVALID_CHARACTER_STATE",
            message="character_state must be a valid JSON object",
            status_code=400,
            details=str(exc),
        ) from exc


@router.post("/api/v1/voice-chat", response_model=VoiceChatResponse)
@router.post("/voice_chat", response_model=VoiceChatResponse, include_in_schema=False)
async def voice_chat(
    file: UploadFile = File(...),
    session_id: str | None = Form(default=None),
    persona_id: str | None = Form(default=None),
    character_state: str | None = Form(default=None),
    db: Session = Depends(get_db),
) -> VoiceChatResponse:
    # 1) UI -> 음성 파일 전송
    audio_bytes = await file.read()
    if not audio_bytes:
        raise AppError(code="EMPTY_AUDIO", message="Uploaded audio file is empty", status_code=400)

    # 2) Router -> STT
    # 3) STT -> text 반환
    user_text = stt_service.transcribe_audio(file.filename or "input_audio", audio_bytes)

    # 4) Router -> Session Manager -> history load
    incoming_state = _parse_character_state(character_state)
    active_session_id = session_manager.ensure_session(
        db=db,
        session_id=session_id,
        persona_id=persona_id,
        initial_state=incoming_state,
    )
    history = session_manager.load_history(db=db, session_id=active_session_id, limit=20)

    if incoming_state is not None:
        session_manager.update_state(db, active_session_id, incoming_state)
        current_state = incoming_state
    else:
        current_state = session_manager.get_character_state(db=db, session_id=active_session_id)

    active_persona_id = persona_id or session_manager.get_persona_id(db, active_session_id)
    persona_profile = llm_manager.load_persona_profile(db, active_persona_id)

    # 5) Router -> LLM Manager 호출 (text + history + persona + character_state)
    # 6) LLM 반환: text + emotion + state_update(optional)
    llm_output = llm_manager.generate_dialogue(
        user_text=user_text,
        history=history,
        persona_profile=persona_profile,
        character_state=current_state,
    )

    # 7) Router -> TTS
    # 8) TTS -> audio 생성
    audio_url = tts_service.synthesize(llm_output.text)

    # 9) Session -> history update
    updated_state = session_manager.update_history(
        db=db,
        session_id=active_session_id,
        user_text=user_text,
        assistant_text=llm_output.text,
        emotion=llm_output.emotion,
        state_update=llm_output.state_update,
    )

    # 10) UI 반환
    return VoiceChatResponse(
        session_id=active_session_id,
        text=llm_output.text,
        emotion=llm_output.emotion,
        audio_url=audio_url,
        character_state=updated_state,
    )
