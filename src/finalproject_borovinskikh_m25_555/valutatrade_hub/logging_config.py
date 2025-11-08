import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from datetime import datetime

from .infra.settings import SettingsLoader

def setup_logging():
    """Настройка логирования с ротацией."""
    settings = SettingsLoader()
    log_file = Path(settings.LOG_FILE)
    log_file.parent.mkdir(parents=True, exist_ok=True)

    handler = RotatingFileHandler(
        log_file,
        maxBytes=1_000_000,  # 1 MB
        backupCount=3,
        encoding="utf-8"
    )

    fmt = logging.Formatter(
        fmt="%(levelname)s %(asctime)s %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S"
    )

    handler.setFormatter(fmt)
    logger = logging.getLogger("valutatrade")
    logger.setLevel(settings.LOG_LEVEL)
    logger.addHandler(handler)
    logger.propagate = False  # чтобы не дублировалось в stdout

    return logger


# Инициализация логгера при импорте
logger = setup_logging()


def log_event(level: str, message: str):
    """Упрощённый вызов логирования."""
    logger = logging.getLogger("valutatrade")
    timestamp = datetime.now().isoformat(timespec="seconds")
    logger.log(getattr(logging, level.upper(), logging.INFO), f"{timestamp} {message}")

