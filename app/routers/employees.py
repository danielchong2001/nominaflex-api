from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Employee
from ..schemas import EmployeeIn, EmployeeOut, EmployeeUpdate
from ..security import require_level

router = APIRouter(prefix="/employees", tags=["employees"])


@router.post("", response_model=EmployeeOut, status_code=status.HTTP_201_CREATED)
def create_employee(
    data: EmployeeIn, db: Session = Depends(get_db), _=Depends(require_level("operador"))
):
    """CU-05. Cédula única (RNF2)."""
    if db.scalar(select(Employee).where(Employee.cedula == data.cedula)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Ya existe un empleado con esa cédula")
    employee = Employee(**data.model_dump())
    db.add(employee)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Ya existe un empleado con esa cédula")
    return employee


@router.get("", response_model=list[EmployeeOut])
def list_employees(
    q: str | None = Query(default=None, description="Cédula, nombre o apellido"),
    only_active: bool = False,
    db: Session = Depends(get_db),
    _=Depends(require_level("operador")),
):
    """CU-07."""
    stmt = select(Employee).order_by(Employee.last_name, Employee.first_name)
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(Employee.cedula.ilike(like), Employee.first_name.ilike(like), Employee.last_name.ilike(like))
        )
    if only_active:
        stmt = stmt.where(Employee.is_active.is_(True))
    return db.scalars(stmt).all()


@router.get("/{employee_id}", response_model=EmployeeOut)
def get_employee(employee_id: int, db: Session = Depends(get_db), _=Depends(require_level("operador"))):
    employee = db.get(Employee, employee_id)
    if not employee:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Empleado no encontrado")
    return employee


@router.put("/{employee_id}", response_model=EmployeeOut)
def update_employee(
    employee_id: int,
    data: EmployeeUpdate,
    db: Session = Depends(get_db),
    _=Depends(require_level("administrador")),
):
    """CU-06. Los empleados no se borran: se desactivan con is_active."""
    employee = db.get(Employee, employee_id)
    if not employee:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Empleado no encontrado")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(employee, field, value)
    db.commit()
    return employee
