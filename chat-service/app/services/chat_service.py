import logging

from sqlalchemy import select

import grpc

from app.generated import chat_pb2, chat_pb2_grpc
from app.database.db import get_async_session
from app.models.chat import Chat, ChatUser
from app.models.message import Message

from app.kafka.producer import publish_event
from app.config import settings

logger = logging.getLogger(__name__)


class ChatServiceServicer(chat_pb2_grpc.ChatServiceServicer):
    async def CreateChat(
        self,
        request: chat_pb2.CreateChatRequest,
        context: grpc.aio.ServicerContext
    ) -> chat_pb2.CreateChatResponse:
        async with get_async_session() as session:

            user1, user2 = sorted([request.user1_id, request.user2_id])

            result = await session.execute(
                select(ChatUser).where(ChatUser.auth_user_id.in_([request.user1_id, request.user2_id]))
            )
            users = result.scalars().all()

            if len(users) < 2:
                return chat_pb2.CreateChatResponse(
                    success=False,
                    message="One or both users do not exist"
                )

            result = await session.execute(
                select(Chat).where(Chat.user1_id ==
                                   user1, Chat.user2_id == user2)
            )
            chat_obj = result.scalar_one_or_none()

            if chat_obj:
                return chat_pb2.CreateChatResponse(
                    success=True,
                    message="Chat already exists",
                    chat=chat_pb2.Chat(
                        id=chat_obj.id,
                        user1_id=chat_obj.user1_id,
                        user2_id=chat_obj.user2_id,
                        created_at=chat_obj.created_at
                    )
                )

            chat_obj = Chat(user1_id=user1, user2_id=user2)
            session.add(chat_obj)
            await session.commit()
            await session.refresh(chat_obj)

            await publish_event(
                topic=settings.KAFKA_TOPIC_CHAT_CREATED,
                event_type="chat.chat_created",
                data={
                    "user1_id": user1,
                    "user2_id": user2,
                    "chat_id": chat_obj.id
                }
            )

            return chat_pb2.CreateChatResponse(
                success=True,
                message="Chat created successfully",
                chat=chat_pb2.Chat(
                    id=chat_obj.id,
                    user1_id=chat_obj.user1_id,
                    user2_id=chat_obj.user2_id,
                    created_at=chat_obj.created_at
                )
            )

    async def SendMessage(
        self,
        request: chat_pb2.SendMessageRequest,
        context: grpc.aio.ServicerContext
    ) -> chat_pb2.SendMessageResponse:
        async with get_async_session() as session:
            result = await session.execute(select(Chat).where(Chat.id == request.chat_id))
            chat_obj = result.scalar_one_or_none()
            if not chat_obj:
                return chat_pb2.SendMessageResponse(
                    success=False,
                    message="Chat not found"
                )

            msg = Message(
                chat_id=request.chat_id,
                sender_id=request.sender_id,
                content=request.content
            )
            session.add(msg)
            await session.commit()
            await session.refresh(msg)

            await publish_event(
                topic=settings.KAFKA_TOPIC_MESSAGE_SENT,
                event_type="chat.message_sent",
                data={
                    "chat_id": request.chat_id,
                    "sender_id": request.sender_id,
                    "content": request.content,
                    "message_id": msg.id
                }
            )

            return chat_pb2.SendMessageResponse(
                success=True,
                message="Message sent",
                msg=chat_pb2.Message(
                    id=msg.id,
                    chat_id=msg.chat_id,
                    sender_id=msg.sender_id,
                    content=msg.content,
                    created_at=msg.created_at
                )
            )

    async def ListMessages(
            self,
            request: chat_pb2.ListMessagesRequest,
            context: grpc.aio.ServicerContext
    ) -> chat_pb2.ListMessagesResponse:
        async with get_async_session() as session:
            result = await session.execute(
                select(Message)
                .where(Message.chat_id == request.chat_id)
                .order_by(Message.created_at.desc())
                .limit(request.limit or 50)
            )
            messages = result.scalars().all()

            return chat_pb2.ListMessagesResponse(
                messages=[
                    chat_pb2.Message(
                        id=m.id,
                        chat_id=m.chat_id,
                        sender_id=m.sender_id,
                        content=m.content,
                        created_at=m.created_at
                    ) for m in messages
                ]
            )
