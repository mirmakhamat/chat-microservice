import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

import grpc

from app.generated import auth_pb2, auth_pb2_grpc
from app.database.db import get_async_session
from app.models.user import User, RefreshToken

from app.utils.password import (
    hash_password,
    verify_password,
    validate_password
)
from app.utils.jwt import (
    create_access_token,
    create_refresh_token,
    validate_access_token,
    validate_refresh_token,
)
from app.kafka.producer import publish_event
from app.config import settings

logger = logging.getLogger(__name__)


class AuthServiceServicer(auth_pb2_grpc.AuthServiceServicer):
    async def Register(
        self, 
        request: auth_pb2.RegisterRequest, 
        context: grpc.aio.ServicerContext
    ) -> auth_pb2.RegisterResponse:        
        try:
            if not request.username or not request.email or not request.password:
                return auth_pb2.RegisterResponse(
                    success=False,
                    message="Username, email, and password are required"
                )
            
            if len(request.username) < settings.USERNAME_MIN_LENGTH:
                return auth_pb2.RegisterResponse(
                    success=False,
                    message=f"Username must be at least {settings.USERNAME_MIN_LENGTH} characters"
                )
            is_strong, error_msg = validate_password(request.password)
            if not is_strong:
                return auth_pb2.RegisterResponse(
                    success=False,
                    message=error_msg
                )
            async with get_async_session() as session:
                
                result = await session.execute(
                    select(User).where(User.username == request.username)
                )
                existing_user = result.scalar_one_or_none()
                
                if existing_user:
                    return auth_pb2.RegisterResponse(
                        success=False,
                        message="Username already exists"
                    )
                
                result = await session.execute(
                    select(User).where(User.email == request.email)
                )
                existing_email = result.scalar_one_or_none()
                
                if existing_email:
                    return auth_pb2.RegisterResponse(
                        success=False,
                        message="Email already registered"
                    )
                
                password_hash = hash_password(request.password)
                
                new_user = User(
                    username=request.username,
                    email=request.email,
                    password_hash=password_hash,
                    full_name=request.full_name or "",
                    is_active=True,
                )
                
                session.add(new_user)
                await session.commit()
                await session.refresh(new_user)
                
                try:
                    await publish_event(
                        topic=settings.KAFKA_TOPIC_USER_REGISTERED,
                        event_type="user.registered",
                        data={
                            "user_id": new_user.id,
                            "username": new_user.username,
                            "email": new_user.email,
                            "registered_at": datetime.now(timezone.utc).isoformat()
                        }
                    )
                except Exception as e:
                    logger.warning(f"Failed to publish Kafka event: {e}")
                
                return auth_pb2.RegisterResponse(
                    user_id=new_user.id,
                    username=new_user.username,
                    email=new_user.email,
                    message="User registered successfully",
                    success=True
                )
        
        except IntegrityError as e:
            return auth_pb2.RegisterResponse(
                success=False,
                message="Registration failed: duplicate data"
            )
        
        except Exception as e:
            return auth_pb2.RegisterResponse(
                success=False,
                message="Internal server error"
            )
    
    
    async def Login(
        self, 
        request: auth_pb2.LoginRequest, 
        context: grpc.aio.ServicerContext
    ) -> auth_pb2.LoginResponse:
        
        try:
            async with get_async_session() as session:
                result = await session.execute(
                    select(User).where(User.username == request.username)
                )
                user = result.scalar_one_or_none()
                
                if not user:
                    return auth_pb2.LoginResponse(
                        success=False,
                        message="Invalid username or password"
                    )
                if not user.is_active:
                    return auth_pb2.LoginResponse(
                        success=False,
                        message="Account is inactive"
                    )
                if not verify_password(request.password, user.password_hash):
                    return auth_pb2.LoginResponse(
                        success=False,
                        message="Invalid username or password"
                    )
                access_token = create_access_token(
                    data={
                        "user_id": user.id,
                        "username": user.username,
                        "email": user.email
                    }
                )
                
                refresh_token_str = create_refresh_token(
                    data={
                        "user_id": user.id,
                        "username": user.username
                    }
                )
                
                refresh_token_obj = RefreshToken(
                    user_id=user.id,
                    token=refresh_token_str,
                    expires_at=datetime.now(timezone.utc) + timedelta(
                        days=settings.REFRESH_TOKEN_EXPIRE_DAYS
                    )
                )
                
                session.add(refresh_token_obj)
                await session.commit()
                                
                try:
                    await publish_event(
                        topic=settings.KAFKA_TOPIC_USER_LOGIN,
                        event_type="user.login",
                        data={
                            "user_id": user.id,
                            "username": user.username,
                            "login_at": datetime.now(timezone.utc).isoformat()
                        }
                    )
                except Exception as e:
                    logger.warning(f"Failed to publish Kafka event: {e}")
                
                return auth_pb2.LoginResponse(
                    access_token=access_token,
                    refresh_token=refresh_token_str,
                    user_id=user.id,
                    username=user.username,
                    email=user.email,
                    full_name=user.full_name or "",
                    success=True,
                    message="Login successful"
                )
        
        except Exception as e:
            return auth_pb2.LoginResponse(
                success=False,
                message="Internal server error"
            )
    
    
    async def ValidateToken(
        self, 
        request: auth_pb2.ValidateTokenRequest, 
        context: grpc.aio.ServicerContext
    ) -> auth_pb2.ValidateTokenResponse:
        try:
            payload = validate_access_token(request.token)
            
            if not payload:
                return auth_pb2.ValidateTokenResponse(
                    is_valid=False,
                    message="Invalid or expired token"
                )
            user_id = payload.get("user_id")
            username = payload.get("username")
            email = payload.get("email", "")
            
            if not user_id or not username:
                return auth_pb2.ValidateTokenResponse(
                    is_valid=False,
                    message="Invalid token payload"
                )
            
            return auth_pb2.ValidateTokenResponse(
                is_valid=True,
                user_id=user_id,
                username=username,
                email=email,
                message="Token is valid"
            )
        
        except Exception as e:
            return auth_pb2.ValidateTokenResponse(
                is_valid=False,
                message="Validation error"
            )
    
    
    async def RefreshToken(
        self, 
        request: auth_pb2.RefreshTokenRequest, 
        context: grpc.aio.ServicerContext
    ) -> auth_pb2.RefreshTokenResponse:        
        try:
            payload = validate_refresh_token(request.refresh_token)
            
            if not payload:
                return auth_pb2.RefreshTokenResponse(
                    success=False,
                    message="Invalid refresh token"
                )
            
            user_id = payload.get("user_id")
            
            async with get_async_session() as session:
                
                result = await session.execute(
                    select(RefreshToken).where(
                        RefreshToken.token == request.refresh_token
                    )
                )
                refresh_token_obj = result.scalar_one_or_none()
                
                if not refresh_token_obj:
                    return auth_pb2.RefreshTokenResponse(
                        success=False,
                        message="Refresh token not found"
                    )
                
                if refresh_token_obj.is_expired():
                    await session.delete(refresh_token_obj)
                    await session.commit()
                    
                    return auth_pb2.RefreshTokenResponse(
                        success=False,
                        message="Refresh token expired"
                    )
                result = await session.execute(
                    select(User).where(User.id == user_id)
                )
                user = result.scalar_one_or_none()
                
                if not user or not user.is_active:
                    return auth_pb2.RefreshTokenResponse(
                        success=False,
                        message="User not found or inactive"
                    )
                
                new_access_token = create_access_token(
                    data={
                        "user_id": user.id,
                        "username": user.username,
                        "email": user.email
                    }
                )
                
                new_refresh_token_str = create_refresh_token(
                    data={
                        "user_id": user.id,
                        "username": user.username
                    }
                )
                
                await session.delete(refresh_token_obj)
                
                new_refresh_token_obj = RefreshToken(
                    user_id=user.id,
                    token=new_refresh_token_str,
                    expires_at=datetime.now(timezone.utc) + timedelta(
                        days=settings.REFRESH_TOKEN_EXPIRE_DAYS
                    )
                )
                
                session.add(new_refresh_token_obj)
                await session.commit()
   
                return auth_pb2.RefreshTokenResponse(
                    access_token=new_access_token,
                    refresh_token=new_refresh_token_str,
                    success=True,
                    message="Token refreshed successfully"
                )
        
        except Exception as e:
            logger.error(f"Token refresh error: {e}", exc_info=True)
            return auth_pb2.RefreshTokenResponse(
                success=False,
                message="Internal server error"
            )
    
    
    async def Logout(
        self, 
        request: auth_pb2.LogoutRequest, 
        context: grpc.aio.ServicerContext
    ) -> auth_pb2.LogoutResponse:
        try:
            async with get_async_session() as session:
                
                if request.refresh_token:
                    result = await session.execute(
                        select(RefreshToken).where(
                            RefreshToken.token == request.refresh_token
                        )
                    )
                    refresh_token_obj = result.scalar_one_or_none()
                    
                    if refresh_token_obj:
                        await session.delete(refresh_token_obj)
                        await session.commit()
            
                try:
                    await publish_event(
                        topic=settings.KAFKA_TOPIC_USER_LOGOUT,
                        event_type="user.logout",
                        data={
                            "user_id": request.user_id,
                            "logout_at": datetime.now(timezone.utc).isoformat()
                        }
                    )
                except Exception as e:
                    logger.warning(f"Failed to publish Kafka event: {e}")
                
                return auth_pb2.LogoutResponse(
                    success=True,
                    message="Logout successful"
                )
        
        except Exception as e:
            return auth_pb2.LogoutResponse(
                success=False,
                message="Logout failed"
            )
    
    
    async def GetUserInfo(
        self, 
        request: auth_pb2.GetUserInfoRequest, 
        context: grpc.aio.ServicerContext
    ) -> auth_pb2.GetUserInfoResponse:
        
        try:
            async with get_async_session() as session:
                
                result = await session.execute(
                    select(User).where(User.id == request.user_id)
                )
                user = result.scalar_one_or_none()
                
                if not user:
                    return auth_pb2.GetUserInfoResponse(
                        success=False,
                        message="User not found"
                    )
                
                return auth_pb2.GetUserInfoResponse(
                    user_id=user.id,
                    username=user.username,
                    email=user.email,
                    full_name=user.full_name or "",
                    is_active=user.is_active,
                    created_at=user.created_at.isoformat(),
                    success=True,
                    message="User found"
                )
        
        except Exception as e:
            return auth_pb2.GetUserInfoResponse(
                success=False,
                message="Internal server error"
            )