from __future__ import annotations

import os
from typing import Generator

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, declarative_base, sessionmaker

load_dotenv(encoding="utf-8-sig")


def _build_database_url() -> str:
    explicit_url = os.getenv("DATABASE_URL")
    if explicit_url:
        return explicit_url

    use_postgres = (os.getenv("USE_POSTGRES", "0") or "0").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }

    if not use_postgres:
        return "sqlite:///./app.db"

    db_user = os.getenv("DOCKER_DB_USER") or os.getenv("DB_USER")
    db_password = os.getenv("DOCKER_DB_PASSWORD") or os.getenv("DB_PASSWORD")
    db_host = os.getenv("DOCKER_DB_HOST") or os.getenv("DB_HOST")
    db_port = os.getenv("DOCKER_DB_PORT") or os.getenv("DB_PORT")
    db_name = os.getenv("DOCKER_DB_NAME") or os.getenv("DB_NAME")

    if db_user and db_password and db_host and db_name:
        return str(
            URL.create(
                drivername="postgresql+psycopg",
                username=db_user,
                password=db_password,
                host=db_host,
                port=int(db_port or 5432),
                database=db_name,
            )
        )

    return "sqlite:///./app.db"


DATABASE_URL = _build_database_url()

if DATABASE_URL.startswith("postgresql"):
    try:
        import psycopg  # noqa: F401
    except ModuleNotFoundError:
        DATABASE_URL = "sqlite:///./app.db"

_is_sqlite = DATABASE_URL.startswith("sqlite")

engine = create_engine(
    DATABASE_URL,
    future=True,
    pool_pre_ping=not _is_sqlite,
    connect_args={"check_same_thread": False} if _is_sqlite else {},
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    import models

    global engine, SessionLocal, DATABASE_URL

    try:
        models.Base.metadata.create_all(bind=engine)
    except OperationalError:
        if DATABASE_URL.startswith("postgresql"):
            DATABASE_URL = "sqlite:///./app.db"
            engine = create_engine(
                DATABASE_URL,
                future=True,
                pool_pre_ping=False,
                connect_args={"check_same_thread": False},
            )
            SessionLocal = sessionmaker(
                bind=engine,
                autoflush=False,
                autocommit=False,
                future=True,
            )
            models.Base.metadata.create_all(bind=engine)
        else:
            raise
