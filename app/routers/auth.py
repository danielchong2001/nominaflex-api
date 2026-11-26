from fastapi import APIRouter, Header, HTTPException, status

from ..schemas import TokenOut, TokenRequest
from ..security import create_token, service_key_is_valid

router = APIRouter(tags=["auth"])


@router.post("/auth/token", response_model=TokenOut)
def issue_token(data: TokenRequest, x_service_key: str = Header(default="")):
    """Servicio a servicio: solo la WebApp, que ya validó la contraseña, puede pedir un token."""
    if not service_key_is_valid(x_service_key):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Clave de servicio inválida")
    token, expires_in = create_token(data.user_id, data.username, data.level)
    return TokenOut(access_token=token, expires_in=expires_in)
