# database.py (psycopg3 + 안전 URL 생성)
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import sessionmaker, declarative_base

# 1) .env 로드 (BOM 안전)
load_dotenv(encoding="utf-8-sig")

# 2) 인코딩/환경변수 오염 차단
os.environ["PGCLIENTENCODING"] = "UTF8"
for k in ["PGHOST", "PGSERVICEFILE", "PGSERVICE", "PGPASSFILE"]:
    os.environ.pop(k, None)

# 3) 환경값
USER = os.getenv("DB_USER", "postgres")
PASSWORD = os.getenv("DB_PASSWORD", "6968")
HOST = os.getenv("DB_HOST", "localhost")
PORT = int(os.getenv("DB_PORT", "5432"))
DB = os.getenv("DB_NAME", "testdb")

# 4) URL 안전 생성 (psycopg3 드라이버 사용)
url = URL.create(
    drivername="postgresql+psycopg",
    username=USER,
    password=PASSWORD,
    host=HOST,
    port=PORT,
    database=DB,
    # client_encoding 강제
    query={"options": "-c client_encoding=UTF8"},
)

engine = create_engine(url, pool_pre_ping=True, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
Base = declarative_base()

# (선택) 단독 실행 테스트
if __name__ == "__main__":
    from sqlalchemy import text
    with engine.connect() as conn:
        print(conn.execute(text("select version()")).scalar())
#git 저장용!