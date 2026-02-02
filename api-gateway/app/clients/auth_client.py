import grpc
import logging
from typing import Optional

from app.config import settings
from app.generated import auth_pb2, auth_pb2_grpc

logger = logging.getLogger(__name__)


class AuthServiceClient:
    def __init__(self):
        self.channel: Optional[grpc.aio.Channel] = None
        self.stub: Optional[auth_pb2_grpc.AuthServiceStub] = None

    async def connect(self):
        try:
            self.channel = grpc.aio.insecure_channel(
                settings.AUTH_GRPC_HOST,
            )

            self.stub = auth_pb2_grpc.AuthServiceStub(self.channel)

            await self._test_connection()
        except Exception as e:
            logger.error(f"Failed to connect to Auth Service: {e}")
            raise

    async def disconnect(self):
        if self.channel:
            await self.channel.close()
            logger.info("Disconnected from Auth Service")

    async def _test_connection(self):
        try:
            await self.stub.ValidateToken(
                auth_pb2.ValidateTokenRequest(token="test"),
                timeout=5
            )
        except grpc.RpcError:
            pass

    async def register(
        self,
        username: str,
        email: str,
        password: str,
        full_name: str = ""
    ) -> auth_pb2.RegisterResponse:
        request = auth_pb2.RegisterRequest(
            username=username,
            email=email,
            password=password,
            full_name=full_name
        )
        response = await self.stub.Register(
            request,
            timeout=settings.GRPC_TIMEOUT
        )
        return response

    async def login(
        self,
        username: str,
        password: str
    ) -> auth_pb2.LoginResponse:
        request = auth_pb2.LoginRequest(
            username=username,
            password=password
        )

        response = await self.stub.Login(
            request,
            timeout=settings.GRPC_TIMEOUT
        )

        return response

    async def validate_token(
        self,
        token: str
    ) -> auth_pb2.ValidateTokenResponse:
        request = auth_pb2.ValidateTokenRequest(
            token=token
        )

        response = await self.stub.ValidateToken(
            request,
            timeout=settings.GRPC_TIMEOUT
        )

        return response

    async def refresh_token(
        self,
        refresh_token: str
    ) -> auth_pb2.RefreshTokenResponse:
        request = auth_pb2.RefreshTokenRequest(
            refresh_token=refresh_token
        )

        response = await self.stub.RefreshToken(
            request,
            timeout=settings.GRPC_TIMEOUT
        )

        return response

    async def logout(
        self,
        access_token: str,
        refresh_token: str,
        user_id: int
    ) -> auth_pb2.LogoutResponse:
        request = auth_pb2.LogoutRequest(
            access_token=access_token,
            refresh_token=refresh_token,
            user_id=user_id
        )

        response = await self.stub.Logout(
            request,
            timeout=settings.GRPC_TIMEOUT
        )

        return response

    async def get_user_info(
        self,
        user_id: int
    ) -> auth_pb2.GetUserInfoResponse:
        request = auth_pb2.GetUserInfoRequest(
            user_id=user_id
        )

        response = await self.stub.GetUserInfo(
            request,
            timeout=settings.GRPC_TIMEOUT
        )

        return response


auth_client = AuthServiceClient()


async def get_auth_client() -> AuthServiceClient:
    return auth_client
