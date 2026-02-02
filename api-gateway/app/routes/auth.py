from fastapi import APIRouter, HTTPException, status, Depends
import grpc
import logging

from app.schemas.auth import (
    RegisterRequest, RegisterResponse,
    LoginRequest, LoginResponse,
    RefreshTokenRequest, RefreshTokenResponse,
    UserInfoResponse,
)
from app.schemas.common import ErrorResponse, SuccessResponse
from app.clients.auth_client import auth_client
from app.middleware.auth import get_current_user, get_user_id

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        201: {"description": "User registered successfully"},
        400: {"model": ErrorResponse, "description": "Invalid input"},
        409: {"model": ErrorResponse, "description": "Username or email already exists"},
        503: {"model": ErrorResponse, "description": "Service unavailable"}
    },
    summary="Register a new user",
    description="Create a new user account with username, email, and password"
)
async def register(request: RegisterRequest):
    try:
        response = await auth_client.register(
            username=request.username,
            email=request.email,
            password=request.password,
            full_name=request.full_name or ""
        )

        if not response.success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=response.message
            )

        return RegisterResponse(
            user_id=response.user_id,
            username=response.username,
            email=response.email,
            message=response.message
        )

    except grpc.RpcError as e:
        if e.code() == grpc.StatusCode.ALREADY_EXISTS:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Username or email already exists"
            )

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service unavailable"
        )

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.post(
    "/login",
    response_model=LoginResponse,
    status_code=status.HTTP_200_OK,
    responses={
        200: {"description": "Login successful"},
        401: {"model": ErrorResponse, "description": "Invalid credentials"},
        503: {"model": ErrorResponse, "description": "Service unavailable"}
    },
    summary="User login",
    description="Authenticate user and receive access tokens"
)
async def login(request: LoginRequest):
    try:
        response = await auth_client.login(
            username=request.username,
            password=request.password
        )

        if not response.success:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=response.message,
                headers={"WWW-Authenticate": "Bearer"}
            )

        return LoginResponse(
            access_token=response.access_token,
            refresh_token=response.refresh_token,
            token_type="bearer",
            user_id=response.user_id,
            username=response.username,
            email=response.email
        )

    except grpc.RpcError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service unavailable"
        )

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.post(
    "/refresh",
    response_model=RefreshTokenResponse,
    status_code=status.HTTP_200_OK,
    responses={
        200: {"description": "Token refreshed successfully"},
        401: {"model": ErrorResponse, "description": "Invalid refresh token"},
        503: {"model": ErrorResponse, "description": "Service unavailable"}
    },
    summary="Refresh access token",
    description="Get a new access token using refresh token"
)
async def refresh_token(request: RefreshTokenRequest):
    try:
        response = await auth_client.refresh_token(
            refresh_token=request.refresh_token
        )

        if not response.success:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=response.message,
                headers={"WWW-Authenticate": "Bearer"}
            )

        return RefreshTokenResponse(
            access_token=response.access_token,
            refresh_token=response.refresh_token,
            token_type="bearer"
        )

    except grpc.RpcError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service unavailable"
        )

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.post(
    "/logout",
    response_model=SuccessResponse,
    status_code=status.HTTP_200_OK,
    responses={
        200: {"description": "Logout successful"},
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        503: {"model": ErrorResponse, "description": "Service unavailable"}
    },
    summary="User logout",
    description="Logout user and invalidate tokens"
)
async def logout(
    request: RefreshTokenRequest,
    current_user: dict = Depends(get_current_user)
):
    try:
        access_token = ""

        response = await auth_client.logout(
            access_token=access_token,
            refresh_token=request.refresh_token,
            user_id=current_user["user_id"]
        )

        return SuccessResponse(
            success=response.success,
            message=response.message
        )

    except grpc.RpcError as e:
        logger.error(f"gRPC error during logout: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service unavailable"
        )

    except Exception as e:
        logger.error(f"Unexpected error during logout: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get(
    "/me",
    response_model=UserInfoResponse,
    status_code=status.HTTP_200_OK,
    responses={
        200: {"description": "User info retrieved successfully"},
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        404: {"model": ErrorResponse, "description": "User not found"},
        503: {"model": ErrorResponse, "description": "Service unavailable"}
    },
    summary="Get current user info",
    description="Get authenticated user's information"
)
async def get_me(user_id: int = Depends(get_user_id)):
    try:
        response = await auth_client.get_user_info(user_id=user_id)

        if not response.success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=response.message
            )

        return UserInfoResponse(
            user_id=response.user_id,
            username=response.username,
            email=response.email,
            full_name=response.full_name,
            is_active=response.is_active,
            is_verified=response.is_verified,
            created_at=response.created_at
        )

    except grpc.RpcError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service unavailable"
        )

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )
