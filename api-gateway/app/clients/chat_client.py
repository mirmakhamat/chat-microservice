import grpc
import logging
from typing import Optional

from app.config import settings
from app.generated import chat_pb2, chat_pb2_grpc

logger = logging.getLogger(__name__)


class ChatServiceClient:
    def __init__(self):
        self.channel: Optional[grpc.aio.Channel] = None
        self.stub: Optional[chat_pb2_grpc.ChatServiceStub] = None
    
    async def connect(self):
        try:
            self.channel = grpc.aio.insecure_channel(
                settings.CHAT_GRPC_HOST,
            )
            
            self.stub = chat_pb2_grpc.ChatServiceStub(self.channel)        
        except Exception as e:
            logger.error(f"Failed to connect to Chat Service: {e}")
            raise
    
    async def disconnect(self):
        if self.channel:
            await self.channel.close()
            logger.info("Disconnected from Chat Service")
    
    async def create_chat(
        self,
        user1_id: int,
        user2_id: int
    ) -> chat_pb2.CreateChatResponse:
        request = chat_pb2.CreateChatRequest(
            user1_id=user1_id,
            user2_id=user2_id
        )
        
        response = await self.stub.CreateChat(
            request,
            timeout=settings.GRPC_TIMEOUT
        )
        
        return response
    
    async def send_message(
        self,
        chat_id: int,
        sender_id: int,
        content: str
    ) -> chat_pb2.SendMessageResponse:
        request = chat_pb2.SendMessageRequest(
            chat_id=chat_id,
            sender_id=sender_id,
            content=content
        )
        
        response = await self.stub.SendMessage(
            request,
            timeout=settings.GRPC_TIMEOUT
        )
        
        return response
    
    async def list_messages(
        self,
        chat_id: int,
        limit: int = 50,
    ) -> chat_pb2.ListMessagesResponse:
        request = chat_pb2.ListMessagesRequest(
            chat_id=chat_id,
            limit=limit,
        )
        
        response = await self.stub.ListMessages(
            request,
            timeout=settings.GRPC_TIMEOUT
        )
        
        return response


chat_client = ChatServiceClient()

async def get_chat_client() -> ChatServiceClient:
    return chat_client