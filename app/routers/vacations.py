from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import business
from ..database import get_db
from ..models import Employee, Parameter, Vacation
from ..schemas import VacationBalance, VacationIn, VacationOut
from ..security import CurrentUser, require_level

router = APIRouter(prefix="/employees/{employee_id}/vacations", tags=["vacations"])


def _employee(db: Session, employee_id: int) -> Employee:
    employee = db.get(Employee, employee_id)
    if not employee:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Empleado no encontrado")
    return employee


def _balance(db: Session, employee: Employee) -> VacationBalance:
    accrual = Decimal(db.get(Parameter, "vacation_accrual_days").value)
    accrued = business.vacation_accrued(employee.hire_date, date.today(), accrual)
    taken = db.scalar(select(func.coalesce(func.sum(Vacation.days), 0)).where(Vacation.employee_id == employee.id))
    taken = business.q1(taken)
    history = db.scalars(
        select(Vacation).where(Vacation.employee_id == employee.id).order_by(Vacation.start_date.desc())
    ).all()
    return VacationBalance(
        employee_id=employee.id,
        employee_name=f"{employee.first_name} {employee.last_name}",
        hire_date=employee.hire_date,
        service_days=business.service_days(employee.hire_date, date.today()),
        accrued=accrued,
        taken=taken,
        balance=business.vacation_balance(accrued, taken),
        history=[VacationOut.model_validate(v) for v in history],
    )


@router.get("", response_model=VacationBalance)
def get_balance(employee_id: int, db: Session = Depends(get_db), _=Depends(require_level("operador"))):
    """CU-09."""
    return _balance(db, _employee(db, employee_id))


@router.post("", response_model=VacationBalance, status_code=status.HTTP_201_CREATED)
def register_vacation(
    employee_id: int,
    data: VacationIn,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_level("administrador")),
):
    """CU-10. No se puede tomar más de lo disponible ni solapar periodos (RNF2)."""
    employee = _employee(db, employee_id)
    if not employee.is_active:
        raise HTTPException(status.HTTP_409_CONFLICT, "El empleado está inactivo")
    days = business.vacation_days(data.start_date, data.end_date)
    current = _balance(db, employee)
    if days > current.balance:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Saldo insuficiente: solicita {days} días y dispone de {current.balance}",
        )
    overlap = db.scalar(
        select(Vacation.id).where(
            Vacation.employee_id == employee_id,
            Vacation.start_date <= data.end_date,
            Vacation.end_date >= data.start_date,
        )
    )
    if overlap:
        raise HTTPException(status.HTTP_409_CONFLICT, "El periodo se solapa con vacaciones ya registradas")
    db.add(
        Vacation(
            employee_id=employee_id,
            start_date=data.start_date,
            end_date=data.end_date,
            days=days,
            created_by=user.id,
        )
    )
    db.commit()
    return _balance(db, employee)