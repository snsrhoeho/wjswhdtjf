from sqlalchemy import Column, Integer, Text
from database import Base

class ChatLog(Base):
    __tablename__ = "chat_logs"
    id = Column(Integer, primary_key=True, index=True)
    user_input = Column(Text)
    response = Column(Text)
#git 저장용!