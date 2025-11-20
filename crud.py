from __future__ import annotations

from typing import Any
from uuid import uuid4

from sqlalchemy import asc, select
from sqlalchemy.orm import Session

from models import (
    ChatLog,
    ConversationSessionRecord,
    CreationAssetRecord,
    PersonaProfileRecord,
    SessionMessageRecord,
)


def save_chat_log(db: Session, user_input: str, response: str) -> ChatLog:
    log = ChatLog(user_input=user_input, response=response)
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


def get_persona_by_id(db: Session, persona_id: str) -> PersonaProfileRecord | None:
    return db.get(PersonaProfileRecord, persona_id)


def upsert_persona(db: Session, persona_payload: dict[str, Any]) -> PersonaProfileRecord:
    persona_id = persona_payload["persona_id"]
    existing = db.get(PersonaProfileRecord, persona_id)

    if existing:
        existing.name = persona_payload["name"]
        existing.role = persona_payload["role"]
        existing.speaking_style = persona_payload["speaking_style"]
        existing.background = persona_payload["background"]
        existing.traits = persona_payload["traits"]
        existing.system_prompt = persona_payload["system_prompt"]
        db.add(existing)
        db.commit()
        db.refresh(existing)
        return existing

    created = PersonaProfileRecord(
        id=persona_id,
        name=persona_payload["name"],
        role=persona_payload["role"],
        speaking_style=persona_payload["speaking_style"],
        background=persona_payload["background"],
        traits=persona_payload["traits"],
        system_prompt=persona_payload["system_prompt"],
    )
    db.add(created)
    db.commit()
    db.refresh(created)
    return created


def get_or_create_session(
    db: Session,
    session_id: str | None,
    persona_id: str | None,
    initial_state: dict[str, Any] | None,
) -> ConversationSessionRecord:
    if session_id:
        existing = db.get(ConversationSessionRecord, session_id)
        if existing:
            if persona_id and not existing.persona_id:
                existing.persona_id = persona_id
                db.add(existing)
                db.commit()
                db.refresh(existing)
            return existing

    new_session = ConversationSessionRecord(
        id=session_id or str(uuid4()),
        persona_id=persona_id,
        character_state=initial_state or {},
    )
    db.add(new_session)
    db.commit()
    db.refresh(new_session)
    return new_session


def get_session(db: Session, session_id: str) -> ConversationSessionRecord | None:
    return db.get(ConversationSessionRecord, session_id)


def list_session_messages(
    db: Session,
    session_id: str,
    limit: int = 20,
) -> list[SessionMessageRecord]:
    stmt = (
        select(SessionMessageRecord)
        .where(SessionMessageRecord.session_id == session_id)
        .order_by(asc(SessionMessageRecord.created_at), asc(SessionMessageRecord.id))
    )
    rows = db.execute(stmt).scalars().all()
    if limit <= 0:
        return rows
    return rows[-limit:]


def add_session_message(
    db: Session,
    session_id: str,
    role: str,
    text: str,
    emotion: dict[str, Any] | None = None,
) -> SessionMessageRecord:
    message = SessionMessageRecord(
        session_id=session_id,
        role=role,
        text=text,
        emotion=emotion,
    )
    db.add(message)
    db.commit()
    db.refresh(message)
    return message


def update_session_state(
    db: Session,
    session_id: str,
    new_state: dict[str, Any],
) -> ConversationSessionRecord:
    session = db.get(ConversationSessionRecord, session_id)
    if not session:
        raise ValueError(f"session not found: {session_id}")

    session.character_state = new_state
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def save_creation_asset(
    db: Session,
    session_id: str | None,
    base_image_url: str,
    emotion_image_set: dict[str, str],
    rig_data: dict[str, Any],
    persona_profile: dict[str, Any],
) -> CreationAssetRecord:
    asset = CreationAssetRecord(
        id=str(uuid4()),
        session_id=session_id,
        base_image_url=base_image_url,
        emotion_image_set=emotion_image_set,
        rig_data=rig_data,
        persona_profile=persona_profile,
    )
    db.add(asset)
    db.commit()
    db.refresh(asset)
    return asset
