# database.py (로컬 + Docker 자동 감지 / psycopg3 + 안전 URL 구성)

import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import sessionmaker, declarative_base

# ----------------------------------------
# 1) .env 로드 (BOM 안전)
# ----------------------------------------
load_dotenv(encoding="utf-8-sig")

# ----------------------------------------
# 2) 인코딩/환경변수 오염 차단
# ----------------------------------------
os.environ["PGCLIENTENCODING"] = "UTF8"
for k in ["PGHOST", "PGSERVICEFILE", "PGSERVICE", "PGPASSFILE"]:
    os.environ.pop(k, None)


# ----------------------------------------
# 3) 환경값 로드
# 로컬 + Docker 환경 자동 감지 방식
# DOCKER_* 값이 있으면 Docker 우선 사용
# ----------------------------------------

USER = os.getenv("DOCKER_DB_USER") or os.getenv("DB_USER", "postgres")
PASSWORD = os.getenv("DOCKER_DB_PASSWORD") or os.getenv("DB_PASSWORD", "6968")
HOST = os.getenv("DOCKER_DB_HOST") or os.getenv("DB_HOST", "localhost")
PORT = int(os.getenv("DOCKER_DB_PORT") or os.getenv("DB_PORT") or 5432)
DB = os.getenv("DOCKER_DB_NAME") or os.getenv("DB_NAME", "testdb")


# ----------------------------------------
# 4) URL 안전 생성 (psycopg3 드라이버)
# ----------------------------------------
url = URL.create(
    drivername="postgresql+psycopg",
    username=USER,
    password=PASSWORD,
    host=HOST,
    port=PORT,
    database=DB,
    query={"options": "-c client_encoding=UTF8"},
)

engine = create_engine(
    url,
    pool_pre_ping=True,
    future=True
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    future=True
)

Base = declarative_base()


# ----------------------------------------
# 5) 단독 실행 테스트
# ----------------------------------------
if __name__ == "__main__":
    from sqlalchemy import text
    with engine.connect() as conn:
        print("DB VERSION:", conn.execute(text("select version()")).scalar())
