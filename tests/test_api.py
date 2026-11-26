"""Pruebas de la API con SQLite en memoria. Se omiten si FastAPI no está instalado."""
from datetime import date, timedelta

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app, init_db  # noqa: E402

KEY = {"X-Service-Key": "clave-de-pruebas"}


@pytest.fixture(scope="module")
def client():
    init_db(retries=1)
    with TestClient(app) as c:
        yield c


def _auth(client, level, user_id=1):
    r = client.post("/auth/token", json={"user_id": user_id, "username": f"u{user_id}", "level": level}, headers=KEY)
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _employee(cedula="8-123-456", salary="1000.00", hired=None):
    return {
        "cedula": cedula,
        "first_name": "Ana",
        "last_name": "Pérez",
        "position": "Analista",
        "department": "Finanzas",
        "base_salary": salary,
        "hire_date": str(hired or date.today() - timedelta(days=150)),
    }


def test_token_needs_service_key(client):
    r = client.post("/auth/token", json={"user_id": 1, "username": "x", "level": "operador"})
    assert r.status_code == 401


def test_no_token_is_401_and_bad_token_is_401(client):
    assert client.get("/employees").status_code == 401
    assert client.get("/employees", headers={"Authorization": "Bearer basura"}).status_code == 401


def test_operator_cannot_edit_employees(client):
    op = _auth(client, "operador")
    emp = client.post("/employees", json=_employee("1-1-1"), headers=op)
    assert emp.status_code == 201
    assert client.put(f"/employees/{emp.json()['id']}", json={"position": "X"}, headers=op).status_code == 403


def test_duplicate_cedula_is_409(client):
    op = _auth(client, "operador")
    assert client.post("/employees", json=_employee("2-2-2"), headers=op).status_code == 201
    assert client.post("/employees", json=_employee("2-2-2"), headers=op).status_code == 409


def test_invalid_employee_is_422(client):
    op = _auth(client, "operador")
    assert client.post("/employees", json=_employee("3-3-3", salary="-5"), headers=op).status_code == 422


def test_missing_employee_is_404(client):
    op = _auth(client, "operador")
    assert client.get("/employees/99999", headers=op).status_code == 404


def test_attendance_flow(client):
    op = _auth(client, "operador")
    emp = client.post("/employees", json=_employee("4-4-4"), headers=op).json()
    body = {"employee_id": emp["id"]}
    assert client.post("/attendance/check-out", json=body, headers=op).status_code == 409
    r = client.post("/attendance/check-in", json=body, headers=op)
    assert r.status_code == 201 and r.json()["check_out"] is None
    assert client.post("/attendance/check-in", json=body, headers=op).status_code == 409
    assert client.post("/attendance/check-out", json=body, headers=op).status_code == 200
    rows = client.get(f"/attendance?employee_id={emp['id']}", headers=op).json()
    assert len(rows) == 1 and rows[0]["check_out"] is not None
