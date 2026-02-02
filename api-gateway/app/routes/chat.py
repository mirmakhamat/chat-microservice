from fastapi import APIRouter, HTTPException, status, Depends, Query
import grpc
import logging

from app.schemas.chat import (
    CreateChatRequest, CreateChatResponse,
    SendMessageRequest, SendMessageResponse,
    ListMessagesResponse, Message
)
from app.schemas.common import ErrorResponse
from app.clients.chat_client import chat_client
from app.middleware.auth import get_user_id

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post(
    "/chats",
    response_model=CreateChatResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        201: {"description": "Chat created successfully"},
        400: {"model": ErrorResponse, "description": "Invalid input"},
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        409: {"model": ErrorResponse, "description": "Chat already exists"},
        503: {"model": ErrorResponse, "description": "Service unavailable"}
    },
    summary="Create a new chat",
    description="Create a new chat between current user and another user"
)
async def create_chat(
    request: CreateChatRequest,
    user_id: int = Depends(get_user_id)
):
    try:
        if user_id == request.user2_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot create chat with yourself"
            )
        
        response = await chat_client.create_chat(
            user1_id=user_id,
            user2_id=request.user2_id
        )
        if not response.success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=response.message
            )
        logger.info(f"response: {type(response.chat.created_at)}")
        return CreateChatResponse(
            chat_id=response.chat.id,
            user1_id=user_id,
            user2_id=request.user2_id,
            created_at=response.chat.created_at.ToDatetime().isoformat(),
            message="Chat created successfully"
        )
    
    except grpc.RpcError as e:
        logger.error(f"gRPC error creating chat: {e}")
        
        if e.code() == grpc.StatusCode.ALREADY_EXISTS:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Chat already exists between these users"
            )
        
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Chat service unavailable"
        )
    
    except HTTPException:
        raise
    
    except Exception as e:
        logger.error(f"Unexpected error creating chat: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.post(
    "/chats/{chat_id}/messages",
    response_model=SendMessageResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        201: {"description": "Message sent successfully"},
        400: {"model": ErrorResponse, "description": "Invalid input"},
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Not a member of this chat"},
        404: {"model": ErrorResponse, "description": "Chat not found"},
        503: {"model": ErrorResponse, "description": "Service unavailable"}
    },
    summary="Send a message",
    description="Send a message in a chat"
)
async def send_message(
    chat_id: int,
    request: SendMessageRequest,
    user_id: int = Depends(get_user_id)
):
    try:
        if chat_id != request.chat_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Chat ID in path and body must match"
            )
        
        response = await chat_client.send_message(
            chat_id=chat_id,
            sender_id=user_id,
            content=request.content
        )
        if not response.success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=response.message
            )
        
        return SendMessageResponse(
            id=response.msg.id,
            chat_id=response.msg.chat_id,
            sender_id=response.msg.sender_id,
            content=request.content,
            created_at=response.msg.created_at.ToDatetime().isoformat()
        )
    
    except grpc.RpcError as e:
        
        if e.code() == grpc.StatusCode.NOT_FOUND:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chat not found"
            )
        
        if e.code() == grpc.StatusCode.PERMISSION_DENIED:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not a member of this chat"
            )
        
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Chat service unavailable"
        )
    
    except HTTPException:
        raise
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get(
    "/chats/{chat_id}/messages",
    response_model=ListMessagesResponse,
    status_code=status.HTTP_200_OK,
    responses={
        200: {"description": "Messages retrieved successfully"},
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        403: {"model": ErrorResponse, "description": "Not a member of this chat"},
        404: {"model": ErrorResponse, "description": "Chat not found"},
        503: {"model": ErrorResponse, "description": "Service unavailable"}
    },
    summary="Get messages",
    description="Get messages in a chat with pagination"
)
async def get_messages(
    chat_id: int,
    limit: int = Query(50, ge=1, le=100, description="Number of messages to return"),
    user_id: int = Depends(get_user_id)
):
    try:
        response = await chat_client.list_messages(
            chat_id=chat_id,
            limit=limit,
        )
        
        messages = [
            Message(
                id=msg.id,
                sender_id=msg.sender_id,
                content=msg.content,
                created_at=msg.created_at.ToDatetime().isoformat()
            )
            for msg in response.messages
        ]
        
        return ListMessagesResponse(
            chat_id=chat_id,
            messages=messages,
            limit=limit,
        )
    
    except grpc.RpcError as e:
        
        if e.code() == grpc.StatusCode.NOT_FOUND:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chat not found"
            )
        
        if e.code() == grpc.StatusCode.PERMISSION_DENIED:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not a member of this chat"
            )
        
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Chat service unavailable"
        )
    
    except HTTPException:
        raise
    
    except Exception as e:
        logger.error(f"Unexpected error retrieving messages: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )
