from datetime import date, datetime, time, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from .. import business
from ..database import get_db
from ..models import Attendance, Employee, utcnow
from ..schemas import AttendanceIn, AttendanceOut
from ..security import CurrentUser, require_level

router = APIRouter(prefix="/attendance", tags=["attendance"])


def _out(row: Attendance) -> AttendanceOut:
    return AttendanceOut(
        id=row.id,
        employee_id=row.employee_id,
        employee_name=f"{row.employee.first_name} {row.employee.last_name}",
        check_in=row.check_in,
        check_out=row.check_out,
        hours_worked=business.hours_worked(row.check_in, row.check_out),
    )


def _active_employee(db: Session, employee_id: int) -> Employee:
    employee = db.get(Employee, employee_id)
    if not employee:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Empleado no encontrado")
    if not employee.is_active:
        raise HTTPException(status.HTTP_409_CONFLICT, "El empleado está inactivo")
    return employee


def _open_record(db: Session, employee_id: int) -> Attendance | None:
    return db.scalar(
        select(Attendance)
        .where(Attendance.employee_id == employee_id, Attendance.check_out.is_(None))
        .options(joinedload(Attendance.employee))
    )


@router.post("/check-in", response_model=AttendanceOut, status_code=status.HTTP_201_CREATED)
def check_in(
    data: AttendanceIn,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_level("operador")),
):
    """CU-07 (entrada). La hora la fija el reloj de la API (RNF3)."""
    _active_employee(db, data.employee_id)
    if _open_record(db, data.employee_id):
        raise HTTPException(status.HTTP_409_CONFLICT, "El empleado ya tiene una entrada sin salida")
    row = Attendance(employee_id=data.employee_id, check_in=utcnow(), created_by=user.id)
    db.add(row)
    db.commit()
    db.refresh(row)
    return _out(row)


@router.post("/check-out", response_model=AttendanceOut)
def check_out(data: AttendanceIn, db: Session = Depends(get_db), _=Depends(require_level("operador"))):
    """CU-07 (salida)."""
    _active_employee(db, data.employee_id)
    row = _open_record(db, data.employee_id)
    if not row:
        raise HTTPException(status.HTTP_409_CONFLICT, "El empleado no tiene una entrada abierta")
    row.check_out = utcnow()
    db.commit()
    return _out(row)


@router.get("", response_model=list[AttendanceOut])
def list_attendance(
    employee_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    db: Session = Depends(get_db),
    _=Depends(require_level("operador")),
):
    """CU-08."""
    stmt = select(Attendance).options(joinedload(Attendance.employee)).order_by(Attendance.check_in.desc())
    if employee_id is not None:
        stmt = stmt.where(Attendance.employee_id == employee_id)
    if date_from:
        stmt = stmt.where(Attendance.check_in >= datetime.combine(date_from, time.min, tzinfo=timezone.utc))
    if date_to:
        stmt = stmt.where(Attendance.check_in <= datetime.combine(date_to, time.max, tzinfo=timezone.utc))
    return [_out(r) for r in db.scalars(stmt).all()]