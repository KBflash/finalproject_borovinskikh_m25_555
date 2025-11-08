from __future__ import annotations
from typing import Dict, List, Optional
from datetime import datetime, timezone

from finalproject_borovinskikh_m25_555.valutatrade_hub.core.exceptions import ApiRequestError
from finalproject_borovinskikh_m25_555.valutatrade_hub.logging_config import log_event
from .config import ParserConfig
from .api_clients import BaseApiClient, CoinGeckoClient, ExchangeRateApiClient
from .storage import RatesStorage


class RatesUpdater:
    """Оркестрирует опрос клиентов, сбор курсов и запись в файлы."""

    def __init__(self, cfg: ParserConfig, storage: RatesStorage,
                 clients: Optional[list[BaseApiClient]] = None):
        self.cfg = cfg
        self.storage = storage
        self.clients = clients or [CoinGeckoClient(cfg), ExchangeRateApiClient(cfg)]

    def run_update(self, source: Optional[str] = None) -> Dict[str, str | int]:
        """
        source: None | 'coingecko' | 'exchangerate'
        Возвращает сводку: {'total_pairs': N, 'last_refresh': iso}
        """
        log_event("INFO", "Starting rates update...")
        selected: list[BaseApiClient]

        if source is None:
            selected = self.clients
        else:
            s = source.lower()
            mapping = {
                "coingecko": CoinGeckoClient(self.cfg),
                "exchangerate": ExchangeRateApiClient(self.cfg),
            }
            if s not in mapping:
                raise ApiRequestError(f"Неизвестный источник: {source}")
            selected = [mapping[s]]

        merged: Dict[str, Dict[str, str | float]] = {}
        history_entries: List[dict] = []
        errors: List[str] = []

        for client in selected:
            name = client.__class__.__name__
            try:
                log_event("INFO", f"Fetching from {name}...")
                part = client.fetch_rates()  # {'BTC_USD': {rate, updated_at, source}, ...}
                log_event("INFO", f"{name}: OK ({len(part)} rates)")
                # мержим
                for pair_key, info in part.items():
                    merged[pair_key] = info
                    # добавим запись в историю
                    frm, to = pair_key.split("_", 1)
                    ts = info.get("updated_at")
                    src = info.get("source", name)
                    rec_id = f"{frm}_{to}_{ts}"
                    history_entries.append({
                        "id": rec_id,
                        "from_currency": frm,
                        "to_currency": to,
                        "rate": info.get("rate"),
                        "timestamp": ts,
                        "source": src,
                        "meta": {}
                    })
            except ApiRequestError as e:
                msg = f"{name}: {e}"
                errors.append(msg)
                log_event("ERROR", f"Failed to fetch from {name}: {e}")

        if not merged:
            raise ApiRequestError("Нет новых курсов ни от одного источника")

        last_refresh = datetime.now(timezone.utc).isoformat()
        self.storage.write_cache(merged, last_refresh_iso=last_refresh)
        wrote = self.storage.append_history(history_entries)

        if errors:
            log_event("ERROR", f"Update completed with errors: {errors}")

        return {"total_pairs": len(merged), "last_refresh": last_refresh, "history_appended": wrote}
