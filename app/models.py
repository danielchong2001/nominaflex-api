from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def utcnow() -> datetime:
    """Reloj del servidor de la API (RNF3): el cliente nunca aporta la hora."""
    return datetime.now(timezone.utc)


class Employee(Base):
    __tablename__ = "employees"

    id: Mapped[int] = mapped_column(primary_key=True)
    cedula: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    first_name: Mapped[str] = mapped_column(String(80))
    last_name: Mapped[str] = mapped_column(String(80))
    email: Mapped[str | None] = mapped_column(String(120), nullable=True)
    position: Mapped[str] = mapped_column(String(80))
    department: Mapped[str] = mapped_column(String(80))
    base_salary: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    hire_date: Mapped[date] = mapped_column(Date)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Attendance(Base):
    __tablename__ = "attendance"

    id: Mapped[int] = mapped_column(primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"), index=True)
    check_in: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    check_out: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[int] = mapped_column()  # id de usuario (viene del token)

    employee: Mapped[Employee] = relationship()


class Vacation(Base):
    __tablename__ = "vacations"

    id: Mapped[int] = mapped_column(primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"), index=True)
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    days: Mapped[Decimal] = mapped_column(Numeric(6, 1))
    created_by: Mapped[int] = mapped_column()
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Payroll(Base):
    __tablename__ = "payroll"

    id: Mapped[int] = mapped_column(primary_key=True)
    period: Mapped[str] = mapped_column(String(7), unique=True)  # AAAA-MM
    created_by: Mapped[int] = mapped_column()
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    employees_count: Mapped[int] = mapped_column()
    total_gross: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    total_deductions: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    total_net: Mapped[Decimal] = mapped_column(Numeric(14, 2))

    details: Mapped[list["PayrollDetail"]] = relationship(
        back_populates="payroll", cascade="all, delete-orphan", order_by="PayrollDetail.id"
    )


class PayrollDetail(Base):
    __tablename__ = "payroll_details"

    id: Mapped[int] = mapped_column(primary_key=True)
    payroll_id: Mapped[int] = mapped_column(ForeignKey("payroll.id"), index=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"))
    gross: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    css: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    se: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    net: Mapped[Decimal] = mapped_column(Numeric(12, 2))

    payroll: Mapped[Payroll] = relationship(back_populates="details")
    employee: Mapped[Employee] = relationship()


class Parameter(Base):
    __tablename__ = "parameters"

    key: Mapped[str] = mapped_column(String(60), primary_key=True)
    value: Mapped[str] = mapped_column(String(60))
    description: Mapped[str] = mapped_column(String(200), default="")


DEFAULT_PARAMETERS = [
    ("vacation_accrual_days", "11", "Días de servicio por cada día de vacaciones (Art. 54, Código de Trabajo)"),
    ("css_employee_rate", "9.75", "Seguro Social, cuota del empleado (%)"),
    ("se_employee_rate", "1.25", "Seguro Educativo, cuota del empleado (%)"),
]