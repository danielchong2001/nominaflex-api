# NominaFlex · API (nominaflex-api)

API REST de NominaFlex (FastAPI + SQLAlchemy + PostgreSQL). Guarda empleados y marcaciones en `api-db`. No conoce contraseñas de usuarios: la WebApp las valida y pide aquí un token.

El despliegue completo está en el repositorio `nominaflex-Script`.

## Autenticación y niveles

1. La WebApp valida la contraseña y llama `POST /auth/token` con la cabecera `X-Service-Key`.
2. La API devuelve un token firmado (HS256, 30 min) con el usuario y su nivel.
3. Cada petición lleva `Authorization: Bearer <token>`.

Respuestas: `401` token ausente/inválido/vencido · `403` nivel insuficiente · `404` no existe · `409` duplicado o regla de integridad · `422` datos inválidos.

## Endpoints

| Método y ruta | Nivel mínimo | Caso de uso |
|---|---|---|
| `POST /auth/token` | clave de servicio | CU-01 (emite el token; la contraseña la valida la WebApp) |
| `POST /employees` | Operador | CU-04 |
| `PUT /employees/{id}` | Administrador | CU-05 |
| `GET /employees`, `GET /employees/{id}` | Operador | CU-06 |
| `POST /attendance/check-in`, `/check-out` | Operador | CU-07 |
| `GET /attendance` | Operador | CU-08 |
| `GET /health` | público | — |

Documentación interactiva (solo dentro de la red de Docker o en desarrollo local): `/docs`.

## Reglas de negocio

- La hora de las marcaciones la fija el servidor (RNF3). Los empleados no se borran, se desactivan.

## Alcance de esta versión (MVP)

Incluye CU-01 y CU-04 a CU-08 de la Asignación 5 (token de acceso, empleados y marcaciones). Vacaciones (CU-09, CU-10) y planilla (CU-11, CU-12) quedan para la entrega final.

## Desarrollo local

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest                      # usa SQLite en memoria, no necesita PostgreSQL
```

Variables de entorno: `DATABASE_URL`, `JWT_SECRET`, `SERVICE_KEY`, opcional `TOKEN_MINUTES` (30).
