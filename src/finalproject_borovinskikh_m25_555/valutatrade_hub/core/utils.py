from datetime import datetime, timedelta
from typing import Optional
from ..core.currencies import get_currency
from ..core.exceptions import CurrencyNotFoundError
from ..infra.settings import SettingsLoader

_settings = SettingsLoader()

def validate_currency_code(code: str) -> str:
    """Проверяет корректность валютного кода."""
    if not isinstance(code, str) or not code.strip():
        raise CurrencyNotFoundError(f"Некорректный код валюты: {code!r}")
    code = code.strip().upper()
    # Попробуем получить объект валюты
    get_currency(code)
    return code

def is_rate_fresh(updated_at: Optional[str]) -> bool:
    """Проверяет, не устарел ли кеш курса."""
    if not updated_at:
        return False
    try:
        updated = datetime.fromisoformat(updated_at)
        age = datetime.now() - updated
        return age.total_seconds() < _settings.RATES_TTL_SECONDS
    except Exception:
        return False

def convert(amount: float, rate: float, precision: int = 4) -> float:
    """Простая функция конвертации валюты."""
    if not isinstance(amount, (int, float)) or not isinstance(rate, (int, float)):
        raise ValueError("Некорректные аргументы: amount и rate должны быть числами")
    return round(amount * rate, precision)
