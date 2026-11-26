import os
import sys
from pathlib import Path

# Variables de entorno de prueba: base SQLite en memoria, sin PostgreSQL.
os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("JWT_SECRET", "secreto-de-pruebas")
os.environ.setdefault("SERVICE_KEY", "clave-de-pruebas")

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
