from fastapi import APIRouter, UploadFile, File, Depends
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from openai import OpenAI
import uuid
import os
from dotenv import load_dotenv

import crud   # DB 저장용
from database import SessionLocal  # DB 연결용

load_dotenv(encoding="utf-8-sig")
api_key = os.getenv("OPENAI_API_KEY")

router = APIRouter()
client = OpenAI(api_key=api_key)

# -------------------------
# 시스템 프롬프트 (그록이 성격)
# -------------------------
base_prompt = (
    "너는 정말 이쁜 여자아이야. 성별은 여자이고, 감정 표현이 풍부하며, "
    "수줍고 소심하지만 말투는 귀엽고 부드러워. "
    "AI나 선생님 같은 표현은 절대 하지 마. "
    "너의 이름은 그록이야."
)

# mp3 저장 폴더
OUTPUT_DIR = "static/media/tts"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# DB 세션 제공
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/voice_chat")
async def voice_chat(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    1) STT: 음성 → 텍스트
    2) LLM: 텍스트 → 응답 생성 (그록이 말투)
    3) TTS: 응답 텍스트 → mp3 생성
    4) DB 저장: user_input + answer_text
    5) mp3 파일 반환
    """

    # -------------------------
    # 1) STT 처리
    # -------------------------
    audio_bytes = await file.read()

    stt_result = client.audio.transcriptions.create(
        model="gpt-4o-mini-transcribe",
        file=("input_audio.m4a", audio_bytes)
    )

    user_text = stt_result.text
    print("STT 결과:", user_text)

    # -------------------------
    # 2) LLM 응답 생성
    # -------------------------
    gpt_result = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": base_prompt},
            {"role": "user", "content": user_text}
        ]
    )

    answer_text = gpt_result.choices[0].message.content
    print("LLM 응답:", answer_text)

    # -------------------------
    # 3) TTS 변환
    # -------------------------
    speech = client.audio.speech.create(
        model="gpt-4o-mini-tts",
        voice="alloy",
        input=answer_text,
    )

    filename = f"{uuid.uuid4()}.mp3"
    filepath = os.path.join(OUTPUT_DIR, filename)

    with open(filepath, "wb") as f:
        f.write(speech.read())

    # -------------------------
    # 4) DB 자동 저장
    # -------------------------
    crud.save_chat_log(db, user_text, answer_text)

    # -------------------------
    # 5) mp3 파일 반환
    # -------------------------
    return FileResponse(
        filepath,
        media_type="audio/mpeg",
        filename="answer.mp3"
    )
