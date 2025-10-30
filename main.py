from fastapi import FastAPI, Depends
from openai import OpenAI
from sqlalchemy.orm import Session, sessionmaker
from database import SessionLocal, engine
import models, crud
from dotenv import load_dotenv
from pydantic import BaseModel
import os


# env 파일 로드
load_dotenv()
api_key = os.getenv("OPENAI_API_KEY")

client = OpenAI(api_key=api_key)

# 프롬프트 설정
base_prompt = base_prompt = (
    "너는 정말 이쁜 여자아이야. "
    "성별은 여자이고, 감정 표현이 풍부하며, 수줍고 소심하지만 말투는 귀엽고 부드러워. "
    "AI나 선생님 같은 표현은 절대 하지 마."
)
"""
프롬프트를 바꾸려면 base_prompt = "너는 유치원 아이와 대화하는 한국어 AI 선생님이야." 
여기서 # base_prompt = ("너는 유치원 아이와 대화하는 한국어 AI 선생님이야." "~~" )하면 돼

가령 
base_prompt = ("너는 유치원 아이와 대화하는 한국어 AI 선생님이야." "그리고 지금 굉장히 화가난 상태야") 이런식으로 말이지...
"""

#모델 정보와 모델의 룰
def run_prompt(user_input):
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": base_prompt},
            {"role": "user", "content": user_input}
        ]
    )
    return response.choices[0].message.content

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


#fast api
app = FastAPI()

# DB 테이블 생성
models.Base.metadata.create_all(bind=engine)

class PromptRequest(BaseModel):
    user_input: str

@app.post("/prompt")
def generate_response(request: PromptRequest, db: Session = Depends(get_db)):
    reply = run_prompt(request.user_input)
    crud.save_chat_log(db, request.user_input, reply)
    return {"response": reply}

@app.get("/health")
def health_check():
    return {"status": "ok"}
