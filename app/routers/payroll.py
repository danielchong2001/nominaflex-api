from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from .. import business
from ..database import get_db
from ..models import Employee, Parameter, Payroll, PayrollDetail
from ..schemas import PayrollDetailOut, PayrollIn, PayrollOut
from ..security import CurrentUser, require_level

router = APIRouter(prefix="/payroll", tags=["payroll"])


def _out(payroll: Payroll, with_details: bool) -> PayrollOut:
    details = []
    if with_details:
        details = [
            PayrollDetailOut(
                employee_id=d.employee_id,
                cedula=d.employee.cedula,
                employee_name=f"{d.employee.first_name} {d.employee.last_name}",
                gross=d.gross,
                css=d.css,
                se=d.se,
                net=d.net,
            )
            for d in payroll.details
        ]
    return PayrollOut(
        id=payroll.id,
        period=payroll.period,
        created_at=payroll.created_at,
        employees_count=payroll.employees_count,
        total_gross=payroll.total_gross,
        total_deductions=payroll.total_deductions,
        total_net=payroll.total_net,
        details=details,
    )


@router.post("", response_model=PayrollOut, status_code=status.HTTP_201_CREATED)
def generate_payroll(
    data: PayrollIn,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_level("administrador")),
):
    """CU-11. Una planilla por periodo; incluye a los empleados activos."""
    if db.scalar(select(Payroll.id).where(Payroll.period == data.period)):
        raise HTTPException(status.HTTP_409_CONFLICT, f"Ya existe la planilla del periodo {data.period}")
    employees = db.scalars(select(Employee).where(Employee.is_active.is_(True)).order_by(Employee.id)).all()
    if not employees:
        raise HTTPException(status.HTTP_409_CONFLICT, "No hay empleados activos para generar la planilla")

    css_pct = Decimal(db.get(Parameter, "css_employee_rate").value)
    se_pct = Decimal(db.get(Parameter, "se_employee_rate").value)

    payroll = Payroll(
        period=data.period,
        created_by=user.id,
        employees_count=len(employees),
        total_gross=Decimal("0"),
        total_deductions=Decimal("0"),
        total_net=Decimal("0"),
    )
    gross_total = deductions_total = net_total = Decimal("0")
    for employee in employees:
        line = business.payroll_line(employee.base_salary, css_pct, se_pct)
        payroll.details.append(PayrollDetail(employee_id=employee.id, **line))
        gross_total += line["gross"]
        deductions_total += line["css"] + line["se"]
        net_total += line["net"]
    payroll.total_gross = business.q2(gross_total)
    payroll.total_deductions = business.q2(deductions_total)
    payroll.total_net = business.q2(net_total)

    db.add(payroll)
    db.commit()
    return get_payroll(payroll.id, db)


@router.get("", response_model=list[PayrollOut])
def list_payrolls(db: Session = Depends(get_db), _=Depends(require_level("administrador"))):
    rows = db.scalars(select(Payroll).order_by(Payroll.period.desc())).all()
    return [_out(p, with_details=False) for p in rows]


@router.get("/{payroll_id}", response_model=PayrollOut)
def get_payroll(payroll_id: int, db: Session = Depends(get_db), _=Depends(require_level("administrador"))):
    """CU-12."""
    payroll = db.scalar(
        select(Payroll)
        .where(Payroll.id == payroll_id)
        .options(selectinload(Payroll.details).joinedload(PayrollDetail.employee))
    )
    if not payroll:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Planilla no encontrada")
    return _out(payroll, with_details=True)