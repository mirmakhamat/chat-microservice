from fastapi import FastAPI, Request, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import logging

from app.config import settings

from app.clients.auth_client import auth_client
from app.clients.chat_client import chat_client

from app.routes import auth, chat

from app.middleware.auth import get_current_user

logging.basicConfig(
    level=settings.LOG_LEVEL,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting API Gateway...")
    try:
        await auth_client.connect()
    except Exception as e:
        logger.error(f"Auth Service connection failed: {e}")
        raise
    
    try:
        await chat_client.connect()
    except Exception as e:
        logger.error(f"Chat Service connection failed: {e}")
        raise
    
    yield

    await auth_client.disconnect()
    await chat_client.disconnect()

    logger.info("API Gateway stopped")

app = FastAPI(
    title="Chat Microservice API Gateway",
    description="REST API Gateway for Auth and Chat microservices",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": str(exc) if settings.DEBUG else "An error occurred"
        }
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "status_code": exc.status_code
        }
    )


@app.get("/health", tags=["Health"])
async def health_check():
    return {
        "status": "healthy",
        "service": "api-gateway",
        "version": "1.0.0"
    }

@app.get("/", tags=["Root"])
async def root():
    return {
        "message": "Chat Microservice API Gateway",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }


app.include_router(
    auth.router,
    prefix="/api/v1/auth",
    tags=["Authentication"]
)

app.include_router(
    chat.router,
    prefix="/api/v1/chat",
    tags=["Chat"]
)

@app.on_event("startup")
async def startup_info():
    logger.info(f"HTTP Port: {settings.HTTP_PORT}")
    logger.info(f"Auth Service: {settings.AUTH_GRPC_HOST}")
    logger.info(f"Chat Service: {settings.CHAT_GRPC_HOST}")
    logger.info(f"CORS Origins: {settings.ALLOWED_ORIGINS}")
