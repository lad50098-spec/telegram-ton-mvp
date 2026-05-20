from decimal import Decimal, InvalidOperation
from typing import Any


def to_decimal(value: Any, field_name: str = "value") -> Decimal:
    try:
        d = Decimal(str(value))
    except (InvalidOperation, TypeError) as exc:
        raise ValueError(f"Invalid {field_name}") from exc
    if not d.is_finite():
        raise ValueError(f"Invalid {field_name}")
    return d


def decimal_to_str(value: Decimal) -> str:
    return format(value.normalize() if value == value else value, "f")
