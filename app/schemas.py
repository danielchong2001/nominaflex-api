from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TokenRequest(BaseModel):
    user_id: int
    username: str = Field(min_length=1, max_length=60)
    level: Literal["operador", "administrador"]


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class EmployeeIn(BaseModel):
    cedula: str = Field(min_length=5, max_length=20)
    first_name: str = Field(min_length=1, max_length=80)
    last_name: str = Field(min_length=1, max_length=80)
    email: str | None = Field(default=None, max_length=120)
    position: str = Field(min_length=1, max_length=80)
    department: str = Field(min_length=1, max_length=80)
    base_salary: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    hire_date: date

    @field_validator("hire_date")
    @classmethod
    def not_future(cls, value: date) -> date:
        if value > date.today():
            raise ValueError("La fecha de ingreso no puede ser futura")
        return value


class EmployeeUpdate(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=80)
    last_name: str | None = Field(default=None, min_length=1, max_length=80)
    email: str | None = Field(default=None, max_length=120)
    position: str | None = Field(default=None, min_length=1, max_length=80)
    department: str | None = Field(default=None, min_length=1, max_length=80)
    base_salary: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    is_active: bool | None = None


class EmployeeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    cedula: str
    first_name: str
    last_name: str
    email: str | None
    position: str
    department: str
    base_salary: Decimal
    hire_date: date
    is_active: bool


class AttendanceIn(BaseModel):
    employee_id: int


class AttendanceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_id: int
    employee_name: str = ""
    check_in: datetime
    check_out: datetime | None
    hours_worked: Decimal | None = None  # RF3: None mientras no haya salida


class VacationIn(BaseModel):
    start_date: date
    end_date: date

    @field_validator("end_date")
    @classmethod
    def order(cls, value: date, info) -> date:
        start = info.data.get("start_date")
        if start and value < start:
            raise ValueError("La fecha final no puede ser anterior a la inicial")
        return value


class VacationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_id: int
    start_date: date
    end_date: date
    days: Decimal


class VacationBalance(BaseModel):
    employee_id: int
    employee_name: str
    hire_date: date
    service_days: int
    accrued: Decimal
    taken: Decimal
    balance: Decimal
    history: list[VacationOut]


class PayrollIn(BaseModel):
    period: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")


class PayrollDetailOut(BaseModel):
    employee_id: int
    cedula: str
    employee_name: str
    gross: Decimal
    css: Decimal
    se: Decimal
    net: Decimal


class PayrollOut(BaseModel):
    id: int
    period: str
    created_at: datetime
    employees_count: int
    total_gross: Decimal
    total_deductions: Decimal
    total_net: Decimal
    details: list[PayrollDetailOut] = []