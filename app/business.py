"""Reglas de negocio de NominaFlex (sin dependencias externas).

Todo el cálculo de vacaciones y planilla vive aquí para poder probarse de forma
aislada. Los valores legales (días de acumulación, tasas) llegan como parámetros
desde la tabla `parameters`; nunca se escriben fijos en los endpoints.
"""
from datetime import date, datetime, timezone
from decimal import ROUND_HALF_UP, Decimal

ONE_DECIMAL = Decimal("0.1")
TWO_DECIMALS = Decimal("0.01")


def q1(value) -> Decimal:
    """Redondea a un decimal (RNF4)."""
    return Decimal(value).quantize(ONE_DECIMAL, rounding=ROUND_HALF_UP)


def q2(value) -> Decimal:
    """Redondea a dos decimales (importes en dólares)."""
    return Decimal(value).quantize(TWO_DECIMALS, rounding=ROUND_HALF_UP)


def hours_worked(check_in: datetime, check_out: datetime | None) -> Decimal | None:
    """Horas laboradas entre la entrada y la salida, con dos decimales (RF3).

    Devuelve None mientras la marcación siga abierta (sin salida).
    """
    if check_out is None:
        return None
    start = check_in if check_in.tzinfo else check_in.replace(tzinfo=timezone.utc)
    end = check_out if check_out.tzinfo else check_out.replace(tzinfo=timezone.utc)
    seconds = max((end - start).total_seconds(), 0)
    return q2(Decimal(str(seconds)) / Decimal(3600))


def service_days(hire_date: date, today: date) -> int:
    """Días transcurridos desde el ingreso; nunca negativo."""
    return max((today - hire_date).days, 0)


def vacation_accrued(hire_date: date, today: date, accrual_days: Decimal) -> Decimal:
    """Días de vacaciones ganados: días de servicio / accrual_days (11 por ley)."""
    return q1(Decimal(service_days(hire_date, today)) / Decimal(accrual_days))


def vacation_balance(accrued: Decimal, taken: Decimal) -> Decimal:
    """Saldo disponible = ganados - tomados."""
    return q1(Decimal(accrued) - Decimal(taken))


def vacation_days(start: date, end: date) -> Decimal:
    """Días calendario del periodo, ambos extremos incluidos."""
    return q1((end - start).days + 1)


def payroll_line(gross: Decimal, css_pct: Decimal, se_pct: Decimal) -> dict:
    """Calcula una línea de planilla mensual.

    Bruto = salario base mensual. Se descuenta Seguro Social y Seguro Educativo
    (porcentajes sobre el bruto). ISR y cuotas patronales quedan fuera del alcance.
    """
    gross = q2(gross)
    css = q2(gross * Decimal(css_pct) / Decimal(100))
    se = q2(gross * Decimal(se_pct) / Decimal(100))
    return {"gross": gross, "css": css, "se": se, "net": q2(gross - css - se)}