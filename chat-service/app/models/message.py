from sqlalchemy import Column, Integer, DateTime, ForeignKey, Text
from datetime import datetime, timezone

from app.database.db import Base


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True)
    chat_id = Column(Integer, ForeignKey("chats.id"), index=True)
    sender_id = Column(Integer, ForeignKey("chat_users.id"))
    content = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=datetime.now(timezone.utc))
    read_at = Column(DateTime(timezone=True), nullable=True)
