import json
import tempfile
import os
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime, timezone

from finalproject_borovinskikh_m25_555.valutatrade_hub.infra.settings import SettingsLoader
from .config import ParserConfig


class RatesStorage:
    """Хранилище кэша курсов и истории. Пишет атомарно."""

    def __init__(self, cfg: ParserConfig):
        self.cfg = cfg
        self.settings = SettingsLoader()
        self.rates_path = (self.settings.PROJECT_ROOT / self.cfg.RATES_FILE_PATH).resolve()
        self.history_path = (self.settings.PROJECT_ROOT / self.cfg.HISTORY_FILE_PATH).resolve()
        self.rates_path.parent.mkdir(parents=True, exist_ok=True)
        self.history_path.parent.mkdir(parents=True, exist_ok=True)

        # инициализация файлов
        if not self.rates_path.exists():
            self._atomic_write(self.rates_path, {"pairs": {}, "last_refresh": None})
        if not self.history_path.exists():
            self._atomic_write(self.history_path, [])

    @staticmethod
    def _atomic_write(path: Path, data: Any) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile("w", delete=False, dir=path.parent, encoding="utf-8") as tmp:
            json.dump(data, tmp, ensure_ascii=False, indent=2)
            tmp_name = tmp.name
        os.replace(tmp_name, path)

    @staticmethod
    def _read_json(path: Path) -> Any:
        if not path.exists():
            return None
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)

    # КЭШ
    def read_cache(self) -> Dict[str, Any]:
        data = self._read_json(self.rates_path)
        return data or {"pairs": {}, "last_refresh": None}

    def write_cache(self, merged_pairs: Dict[str, Dict[str, Any]], last_refresh_iso: str | None = None) -> None:
        """Пишем новый срез в rates.json.
        Для совместимости с уже написанным Core добавляем пары и в корень."""
        last_refresh = last_refresh_iso or datetime.now(timezone.utc).isoformat()
        payload = {"pairs": merged_pairs, "last_refresh": last_refresh}
        # legacy-совместимость: дублируем пары в корневой уровень
        legacy = {k: v for k, v in merged_pairs.items()}
        payload.update(legacy)
        self._atomic_write(self.rates_path, payload)

    # ИСТОРИЯ
    def append_history(self, entries: List[Dict[str, Any]]) -> int:
        history = self._read_json(self.history_path)
        if not isinstance(history, list):
            history = []
        history.extend(entries)
        self._atomic_write(self.history_path, history)
        return len(entries)
