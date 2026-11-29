import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy.exc import OperationalError

from . import models  # noqa: F401  (registra las tablas)
from .database import Base, SessionLocal, engine
from .models import DEFAULT_PARAMETERS, Parameter
from .routers import attendance, auth, employees, payroll, vacations

log = logging.getLogger("nominaflex.api")


def init_db(retries: int = 20, delay: float = 2.0) -> None:
    """Crea las tablas y siembra los parámetros. Reintenta mientras api-db arranca."""
    for attempt in range(1, retries + 1):
        try:
            Base.metadata.create_all(engine)
            break
        except OperationalError:
            log.warning("api-db no responde (intento %s/%s)", attempt, retries)
            if attempt == retries:
                raise
            time.sleep(delay)
    with SessionLocal() as db:
        for key, value, description in DEFAULT_PARAMETERS:
            if db.get(Parameter, key) is None:
                db.add(Parameter(key=key, value=value, description=description))
        db.commit()


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="NominaFlex API", version="1.0.0", lifespan=lifespan)

for module in (auth, employees, attendance, vacations, payroll):
    app.include_router(module.router)


@app.get("/health", tags=["health"])
def health():
    return {"status": "ok"}