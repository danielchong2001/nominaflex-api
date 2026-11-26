import hmac
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .config import settings

ALGORITHM = "HS256"
LEVELS = {"operador": 1, "administrador": 2}

_bearer = HTTPBearer(auto_error=False)


class CurrentUser:
    def __init__(self, user_id: int, username: str, level: str) -> None:
        self.id = user_id
        self.username = username
        self.level = level


def service_key_is_valid(candidate: str) -> bool:
    return hmac.compare_digest(candidate.encode(), settings.service_key.encode())


def create_token(user_id: int, username: str, level: str) -> tuple[str, int]:
    expires = datetime.now(timezone.utc) + timedelta(minutes=settings.token_minutes)
    payload = {"sub": str(user_id), "usr": username, "lvl": level, "exp": expires}
    return jwt.encode(payload, settings.jwt_secret, algorithm=ALGORITHM), settings.token_minutes * 60


def current_user(creds: HTTPAuthorizationCredentials | None = Depends(_bearer)) -> CurrentUser:
    """401 si falta el token o es inválido/vencido."""
    if creds is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token requerido")
    try:
        data = jwt.decode(creds.credentials, settings.jwt_secret, algorithms=[ALGORITHM])
        level = data["lvl"]
        if level not in LEVELS:
            raise ValueError("nivel desconocido")
        return CurrentUser(int(data["sub"]), data["usr"], level)
    except (jwt.PyJWTError, KeyError, ValueError):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token inválido o vencido")


def require_level(minimum: str):
    """403 si el nivel del token es menor al mínimo exigido por el endpoint (RNF1)."""

    def checker(user: CurrentUser = Depends(current_user)) -> CurrentUser:
        if LEVELS[user.level] < LEVELS[minimum]:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Nivel de acceso insuficiente")
        return user

    return checker
