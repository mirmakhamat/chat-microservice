from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, UniqueConstraint
from datetime import datetime, timezone

from app.database.db import Base


class ChatUser(Base):
    __tablename__ = "chat_users"

    id = Column(Integer, primary_key=True)
    auth_user_id = Column(Integer, unique=True, index=True)
    username = Column(String, nullable=False)


class Chat(Base):
    __tablename__ = "chats"

    id = Column(Integer, primary_key=True)
    user1_id = Column(Integer, ForeignKey("chat_users.id"), nullable=False)
    user2_id = Column(Integer, ForeignKey("chat_users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), default=datetime.now(timezone.utc))

    __table_args__ = (
        UniqueConstraint("user1_id", "user2_id", name="unique_chat_pair"),
    )
