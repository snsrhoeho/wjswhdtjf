from __future__ import annotations

from sqlalchemy import JSON, Column, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import relationship

from database import Base


class PersonaProfileRecord(Base):
    __tablename__ = "persona_profiles"

    id = Column(String(36), primary_key=True, index=True)
    name = Column(String(80), nullable=False)
    role = Column(String(80), nullable=False)
    speaking_style = Column(String(200), nullable=False)
    background = Column(Text, nullable=False)
    traits = Column(JSON, nullable=False, default=list)
    system_prompt = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    sessions = relationship("ConversationSessionRecord", back_populates="persona")


class ConversationSessionRecord(Base):
    __tablename__ = "conversation_sessions"

    id = Column(String(36), primary_key=True, index=True)
    persona_id = Column(String(36), ForeignKey("persona_profiles.id"), nullable=True)
    character_state = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    persona = relationship("PersonaProfileRecord", back_populates="sessions")
    messages = relationship(
        "SessionMessageRecord",
        back_populates="session",
        cascade="all, delete-orphan",
    )


class SessionMessageRecord(Base):
    __tablename__ = "session_messages"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(
        String(36),
        ForeignKey("conversation_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    role = Column(String(20), nullable=False)
    text = Column(Text, nullable=False)
    emotion = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    session = relationship("ConversationSessionRecord", back_populates="messages")


class CreationAssetRecord(Base):
    __tablename__ = "creation_assets"

    id = Column(String(36), primary_key=True, index=True)
    session_id = Column(
        String(36),
        ForeignKey("conversation_sessions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    base_image_url = Column(Text, nullable=False)
    emotion_image_set = Column(JSON, nullable=False, default=dict)
    rig_data = Column(JSON, nullable=False, default=dict)
    persona_profile = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class ChatLog(Base):
    __tablename__ = "chat_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_input = Column(Text, nullable=False)
    response = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
