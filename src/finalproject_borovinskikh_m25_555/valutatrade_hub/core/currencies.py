from abc import ABC, abstractmethod
from dataclasses import dataclass
from .exceptions import CurrencyNotFoundError


class Currency(ABC):
    """Абстрактный класс валюты"""

    def __init__(self, name: str, code: str):
        if not name or not name.strip():
            raise ValueError("Название валюты не может быть пустым")
        if not (2 <= len(code) <= 5) or not code.isupper() or " " in code:
            raise ValueError(f"Некорректный код валюты: {code}")
        self.name = name.strip()
        self.code = code.strip().upper()

    @abstractmethod
    def get_display_info(self) -> str:
        """Возвращает строку для отображения"""
        pass


class FiatCurrency(Currency):
    """Фиатная валюта"""

    def __init__(self, name: str, code: str, issuing_country: str):
        super().__init__(name, code)
        self.issuing_country = issuing_country

    def get_display_info(self) -> str:
        return f"[FIAT] {self.code} — {self.name} (Issuing: {self.issuing_country})"


class CryptoCurrency(Currency):
    """Криптовалюта"""

    def __init__(self, name: str, code: str, algorithm: str, market_cap: float):
        super().__init__(name, code)
        self.algorithm = algorithm
        self.market_cap = market_cap

    def get_display_info(self) -> str:
        mc = f"{self.market_cap:.2e}" if self.market_cap else "N/A"
        return f"[CRYPTO] {self.code} — {self.name} (Algo: {self.algorithm}, MCAP: {mc})"


# Реестр валют
_registry = {
    "USD": FiatCurrency("US Dollar", "USD", "United States"),
    "EUR": FiatCurrency("Euro", "EUR", "Eurozone"),
    "RUB": FiatCurrency("Russian Ruble", "RUB", "Russia"),
    "BTC": CryptoCurrency("Bitcoin", "BTC", "SHA-256", 1.12e12),
    "ETH": CryptoCurrency("Ethereum", "ETH", "Ethash", 4.9e11),
}


def get_currency(code: str) -> Currency:
    """Возвращает объект валюты по коду"""
    code = code.strip().upper()
    if code not in _registry:
        raise CurrencyNotFoundError(code)
    return _registry[code]
