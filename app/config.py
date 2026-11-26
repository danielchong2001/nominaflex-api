import os


def _required(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"Falta la variable de entorno {name}")
    return value


class Settings:
    """Configuración leída del entorno. Los secretos nunca van en el código."""

    def __init__(self) -> None:
        self.database_url = _required("DATABASE_URL")
        self.jwt_secret = _required("JWT_SECRET")
        self.service_key = _required("SERVICE_KEY")
        self.token_minutes = int(os.environ.get("TOKEN_MINUTES", "30"))


settings = Settings()
