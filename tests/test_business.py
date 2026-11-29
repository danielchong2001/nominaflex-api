from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from app import business


def test_vacation_accrual_example_from_report():
    # 150 días de servicio / 11 = 13.636... -> 13.6 (RNF4)
    hire = date(2026, 1, 1)
    today = date(2026, 5, 31)  # 150 días
    assert business.service_days(hire, today) == 150
    assert business.vacation_accrued(hire, today, Decimal(11)) == Decimal("13.6")


def test_vacation_accrual_never_negative():
    assert business.service_days(date(2026, 6, 1), date(2026, 5, 1)) == 0


def test_vacation_days_inclusive():
    assert business.vacation_days(date(2026, 3, 2), date(2026, 3, 6)) == Decimal("5.0")
    assert business.vacation_days(date(2026, 3, 2), date(2026, 3, 2)) == Decimal("1.0")


def test_vacation_balance():
    assert business.vacation_balance(Decimal("13.6"), Decimal("5.0")) == Decimal("8.6")


def test_payroll_line_example_from_report():
    line = business.payroll_line(Decimal("1000.00"), Decimal("9.75"), Decimal("1.25"))
    assert line["css"] == Decimal("97.50")
    assert line["se"] == Decimal("12.50")
    assert line["net"] == Decimal("890.00")


def test_payroll_line_rounds_half_up():
    line = business.payroll_line(Decimal("1234.56"), Decimal("9.75"), Decimal("1.25"))
    assert line["css"] == Decimal("120.37")  # 120.3696
    assert line["se"] == Decimal("15.43")  # 15.432
    assert line["net"] == Decimal("1098.76")


def test_hours_worked():
    start = datetime(2026, 11, 27, 13, 0, tzinfo=timezone.utc)
    assert business.hours_worked(start, start + timedelta(hours=8, minutes=30)) == Decimal("8.50")
    assert business.hours_worked(start, start + timedelta(minutes=20)) == Decimal("0.33")
    assert business.hours_worked(start, None) is None
    # SQLite devuelve fechas sin zona horaria: se interpretan como UTC
    assert business.hours_worked(start.replace(tzinfo=None), start + timedelta(hours=1)) == Decimal("1.00")