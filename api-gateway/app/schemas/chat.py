from pydantic import BaseModel, Field
from typing import List


class CreateChatRequest(BaseModel):
    user1_id: int = Field(..., gt=0, description="ID of the first user in the chat")
    user2_id: int = Field(..., gt=0, description="ID of the second user in the chat")
    
    class Config:
        json_schema_extra = {
            "example": {
                "user1_id": 123,
                "user2_id": 456
            }
        }


class CreateChatResponse(BaseModel):
    chat_id: int
    user1_id: int
    user2_id: int
    created_at: str
    message: str
    
    class Config:
        json_schema_extra = {
            "example": {
                "chat_id": 789,
                "user1_id": 123,
                "user2_id": 456,
                "created_at": "2024-01-01T12:00:00Z",
                "message": "Chat created successfully"
            }
        }


class SendMessageRequest(BaseModel):
    chat_id: int = Field(..., gt=0)
    content: str = Field(..., min_length=1, max_length=5000)
    
    class Config:
        json_schema_extra = {
            "example": {
                "chat_id": 789,
                "content": "Hello, how are you?"
            }
        }


class SendMessageResponse(BaseModel):
    id: int
    chat_id: int
    sender_id: int
    content: str
    created_at: str
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": 1001,
                "chat_id": 789,
                "sender_id": 123,
                "content": "Hello, how are you?",
                "created_at": "2024-01-01T12:00:00Z"
            }
        }


class Message(BaseModel):
    id: int
    sender_id: int
    content: str
    created_at: str


class ListMessagesResponse(BaseModel):
    messages: List[Message]
    
    class Config:
        json_schema_extra = {
            "example": {
                "chat_id": 789,
                "messages": [
                    {
                        "id": 1001,
                        "chat_id": 789,
                        "sender_id": 123,
                        "content": "Hello!",
                        "created_at": "2024-01-01T12:00:00Z"
                    },
                    {
                        "id": 1002,
                        "chat_id": 789,
                        "sender_id": 456,
                        "content": "Hi there!",
                        "created_at": "2024-01-01T12:01:00Z"
                    }
                ],
                "limit": 50,
            }
        }
