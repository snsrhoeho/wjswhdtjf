from sqlalchemy.orm import Session
from models import ChatLog

def save_chat_log(db: Session, user_input: str, response: str) -> ChatLog:
    log = ChatLog(user_input=user_input, response=response)
    db.add(log)
    db.commit()
    db.refresh(log)
    return log
#git 저장용!