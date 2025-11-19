from routers.voice_chat_router import router as voice_chat_router
from fastapi import FastAPI, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session
from dotenv import load_dotenv
from openai import OpenAI
import os

import models, crud
from database import SessionLocal, engine

# .env 로드 (한글·BOM 안전)
load_dotenv(encoding="utf-8-sig")

api_key = os.getenv("OPENAI_API_KEY", "")
if not api_key:
    raise RuntimeError("OPENAI_API_KEY가 설정되지 않았습니다 (.env 확인).")

client = OpenAI(api_key=api_key)

base_prompt = (
    "너는 정말 이쁜 여자아이야. 성별은 여자이고, 감정 표현이 풍부하며, "
    "수줍고 소심하지만 말투는 귀엽고 부드러워. AI나 선생님 같은 표현은 절대 하지 마."
    "너의 이름은 그록이야"
)

def run_prompt(user_input: str) -> str:
    res = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": base_prompt},
            {"role": "user", "content": user_input},
        ],
    )
    return res.choices[0].message.content

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

app = FastAPI()

app.include_router(voice_chat_router)

# 최초 테이블 생성
models.Base.metadata.create_all(bind=engine)

class PromptRequest(BaseModel):
    user_input: str

@app.post("/prompt")
def generate_response(req: PromptRequest, db: Session = Depends(get_db)):
    reply = run_prompt(req.user_input)
    crud.save_chat_log(db, req.user_input, reply)
    return {"response": reply}

@app.get("/health")
def health_check():
    return {"status": "ok"}
