import requests
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from finalproject_borovinskikh_m25_555.valutatrade_hub.core.exceptions import ApiRequestError
from finalproject_borovinskikh_m25_555.valutatrade_hub.parser_service.config import ParserConfig


class BaseApiClient(ABC):
    """Абстрактный базовый класс для клиентов внешних API."""

    @abstractmethod
    def fetch_rates(self) -> dict:
        """Возвращает словарь с курсами валют."""
        pass


class CoinGeckoClient(BaseApiClient):
    """Клиент для получения курсов криптовалют с CoinGecko."""

    def __init__(self, config: ParserConfig):
        self.config = config

    def fetch_rates(self) -> dict:
        url = self.config.COINGECKO_URL
        ids = ",".join(self.config.CRYPTO_ID_MAP.values())
        vs_currency = self.config.BASE_CURRENCY.lower()
        params = {"ids": ids, "vs_currencies": vs_currency}

        try:
            response = requests.get(url, params=params, timeout=self.config.REQUEST_TIMEOUT)
            response.raise_for_status()
            data = response.json()
        except requests.exceptions.RequestException as e:
            raise ApiRequestError(f"CoinGecko: {e}")

        timestamp = datetime.now(timezone.utc).isoformat()
        result = {}
        for code, coin_id in self.config.CRYPTO_ID_MAP.items():
            if coin_id in data and vs_currency in data[coin_id]:
                rate = data[coin_id][vs_currency]
                pair_key = f"{code}_{self.config.BASE_CURRENCY}"
                result[pair_key] = {
                    "rate": rate,
                    "updated_at": timestamp,
                    "source": "CoinGecko"
                }
        if not result:
            raise ApiRequestError("CoinGecko: пустой ответ или нет нужных валют")
        return result


class ExchangeRateApiClient(BaseApiClient):
    """Клиент для получения курсов фиатных валют с ExchangeRate-API."""

    def __init__(self, config: ParserConfig):
        self.config = config

    def fetch_rates(self) -> dict:
        if not self.config.EXCHANGERATE_API_KEY:
            raise ApiRequestError("ExchangeRate-API: не задан ключ API (EXCHANGERATE_API_KEY)")

        url = f"{self.config.EXCHANGERATE_API_URL}/{self.config.EXCHANGERATE_API_KEY}/latest/{self.config.BASE_CURRENCY}"

        try:
            response = requests.get(url, timeout=self.config.REQUEST_TIMEOUT)
            response.raise_for_status()
            data = response.json()
        except requests.exceptions.RequestException as e:
            raise ApiRequestError(f"ExchangeRate-API: {e}")

        if data.get("result") != "success":
            raise ApiRequestError(f"ExchangeRate-API: ошибка API — {data.get('error-type', 'неизвестно')}")

        timestamp = datetime.now(timezone.utc).isoformat()
        result = {}
        for code in self.config.FIAT_CURRENCIES:
            if code in data["rates"]:
                rate = data["rates"][code]
                pair_key = f"{code}_{self.config.BASE_CURRENCY}"
                result[pair_key] = {
                    "rate": rate,
                    "updated_at": timestamp,
                    "source": "ExchangeRate-API"
                }

        if not result:
            raise ApiRequestError("ExchangeRate-API: нет данных для указанных валют")

        return result
