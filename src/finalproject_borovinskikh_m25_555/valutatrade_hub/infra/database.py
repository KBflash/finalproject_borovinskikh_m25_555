import json
from pathlib import Path
from threading import Lock
from .settings import SettingsLoader


class DatabaseManager:
    """Singleton для управления JSON-хранилищами."""

    _instance = None
    _lock = Lock()

    def __new__(cls, *args, **kwargs):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(DatabaseManager, cls).__new__(cls)
                cls._instance._initialized = False
            return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self.settings = SettingsLoader()
        self._initialized = True

    def read_json(self, path: str | Path) -> dict | list:
        """Безопасное чтение JSON."""
        p = Path(path)
        if not p.exists():
            return [] if p.name.endswith(".json") else {}
        with p.open("r", encoding="utf-8") as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                return [] if p.name.endswith(".json") else {}

    def write_json(self, path: str | Path, data: dict | list):
        """Безопасная запись JSON."""
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)

    def update_portfolio(self, user_id: int, portfolio):
        """Обновление портфеля конкретного пользователя."""
        portfolios = self.read_json(self.settings.PORTFOLIOS_FILE)
        found = False
        for idx, p in enumerate(portfolios):
            if p["user_id"] == user_id:
                portfolios[idx] = portfolio.to_dict()
                found = True
                break
        if not found:
            portfolios.append(portfolio.to_dict())
        self.write_json(self.settings.PORTFOLIOS_FILE, portfolios)

