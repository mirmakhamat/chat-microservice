from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any
import jwt

from app.config import settings



def create_access_token(
    data: Dict[str, Any],
    expires_delta: Optional[timedelta] = None
) -> str:
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
    
    to_encode.update({
        "exp": expire, 
        "iat": datetime.now(timezone.utc),
        "type": "access"
    })
    
    encoded_jwt = jwt.encode(
        to_encode,
        settings.JWT_SECRET,
        algorithm=settings.JWT_ALGORITHM
    )
    
    return encoded_jwt


def create_refresh_token(
    data: Dict[str, Any],
    expires_delta: Optional[timedelta] = None
) -> str:
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(
            days=settings.REFRESH_TOKEN_EXPIRE_DAYS
        )
    
    to_encode.update({
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "type": "refresh"
    })
    
    encoded_jwt = jwt.encode(
        to_encode,
        settings.JWT_SECRET,
        algorithm=settings.JWT_ALGORITHM
    )
    
    return encoded_jwt


def decode_token(token: str) -> Optional[Dict[str, Any]]:
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET,
            algorithms=[settings.JWT_ALGORITHM]
        )
        
        return payload
    except Exception as e:
        return None


def validate_access_token(token: str) -> Optional[Dict[str, Any]]:
    payload = decode_token(token)
    
    if not payload:
        return None

    if payload.get("type") != "access":
        return None
    
    return payload


def validate_refresh_token(token: str) -> Optional[Dict[str, Any]]:
    payload = decode_token(token)
    
    if not payload:
        return None
    
    if payload.get("type") != "refresh":
        return None
    
    return payload


def get_token_expiration(token: str) -> Optional[datetime]:
    payload = decode_token(token)
    
    if not payload:
        return None
    
    exp = payload.get("exp")
    if exp:
        return datetime.fromtimestamp(exp)
    
    return None


def is_token_expired(token: str) -> bool:
    expiration = get_token_expiration(token)
    
    if not expiration:
        return True
    
    return datetime.now(timezone.utc) > expiration


def get_user_id_from_token(token: str) -> Optional[int]:
    payload = decode_token(token)
    
    if not payload:
        return None
    
    return payload.get("user_id")