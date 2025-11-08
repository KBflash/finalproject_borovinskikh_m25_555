from __future__ import annotations
from pathlib import Path
from typing import Any, Optional
import tomllib

class SettingsLoader:
    """Простой Singleton для конфигурации проекта."""
    _instance: Optional["SettingsLoader"] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init()
        return cls._instance

    def _init(self) -> None:
        # Корень проекта = 4 уровня вверх от этого файла
        self.PROJECT_ROOT = Path(__file__).resolve().parents[4]
        self.DATA_DIR = self.PROJECT_ROOT / "data"
        self.LOG_DIR = self.PROJECT_ROOT / "logs"

        self.RATES_TTL_SECONDS = 300
        self.DEFAULT_BASE = "USD"
        self.LOG_LEVEL = "INFO"
        self.LOG_FILE = self.LOG_DIR / "actions.log"

        # Путь к JSON
        self.USERS_FILE = self.DATA_DIR / "users.json"
        self.PORTFOLIOS_FILE = self.DATA_DIR / "portfolios.json"
        self.RATES_FILE = self.DATA_DIR / "rates.json"

        # Попробуем подтянуть из pyproject.toml → [tool.valutatrade]
        pyproject = self.PROJECT_ROOT / "pyproject.toml"
        if pyproject.exists():
            try:
                with open(pyproject, "rb") as f:
                    data = tomllib.load(f)
                cfg = data.get("tool", {}).get("valutatrade", {})
                self.RATES_TTL_SECONDS = int(cfg.get("rates_ttl_seconds", self.RATES_TTL_SECONDS))
                self.DEFAULT_BASE = str(cfg.get("default_base", self.DEFAULT_BASE)).upper()
                self.LOG_LEVEL = str(cfg.get("log_level", self.LOG_LEVEL)).upper()
            except Exception:
                pass  # не убиваем приложение, если конфиг битый

        # Создадим директории
        self.DATA_DIR.mkdir(parents=True, exist_ok=True)
        self.LOG_DIR.mkdir(parents=True, exist_ok=True)

    def get(self, key: str, default: Any = None) -> Any:
        return getattr(self, key, default)
