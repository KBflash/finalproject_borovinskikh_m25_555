import functools
import traceback
from datetime import datetime
from .logging_config import log_event

def log_action(action_name: str, verbose: bool = False):
    """
    Декоратор логирования действий.
    Пример:
        @log_action("BUY")
        def buy(...):
            ...
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            user = None
            currency = kwargs.get("currency_code") or (args[1] if len(args) > 1 else None)
            amount = kwargs.get("amount") or (args[2] if len(args) > 2 else None)
            result_status = "OK"

            # Пытаемся вытащить пользователя
            if args:
                for a in args:
                    if hasattr(a, "username"):
                        user = getattr(a, "username", None)
                        break

            try:
                result = func(*args, **kwargs)
                log_msg = f"{action_name} user='{user}' currency='{currency}' amount={amount} result={result_status}"
                if verbose:
                    log_msg += f" OUTPUT={repr(result)}"
                log_event("INFO", log_msg)
                return result
            except Exception as e:
                result_status = "ERROR"
                error_type = type(e).__name__
                error_msg = str(e)
                log_msg = (
                    f"{action_name} user='{user}' currency='{currency}' "
                    f"amount={amount} result={result_status} "
                    f"error_type={error_type} error_message={error_msg}"
                )
                log_event("ERROR", log_msg)
                # Не глотаем исключение
                raise
        return wrapper
    return decorator
