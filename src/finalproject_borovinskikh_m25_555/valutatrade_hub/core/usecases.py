import json
from datetime import datetime
from pathlib import Path
from ..decorators import log_action
from ..logging_config import log_event
from ..infra.database import DatabaseManager
from ..infra.settings import SettingsLoader
from .currencies import get_currency
from .exceptions import InsufficientFundsError, CurrencyNotFoundError, ApiRequestError
from .models import User, Wallet, Portfolio


settings = SettingsLoader()
db = DatabaseManager()


@log_action("REGISTER")
def register(username: str, password: str):
    users = db.read_json(settings.USERS_FILE)
    if any(u["username"] == username for u in users):
        raise ValueError(f"Имя пользователя '{username}' уже занято")

    user_id = max([u["user_id"] for u in users], default=0) + 1
    user = User.create(user_id, username, password)
    users.append(user.to_dict())
    db.write_json(settings.USERS_FILE, users)

    # Создаём пустой портфель
    portfolios = db.read_json(settings.PORTFOLIOS_FILE)
    portfolios.append({"user_id": user_id, "wallets": {}})
    db.write_json(settings.PORTFOLIOS_FILE, portfolios)

    return f"Пользователь '{username}' зарегистрирован (id={user_id})"


@log_action("LOGIN")
def login(username: str, password: str):
    users = db.read_json(settings.USERS_FILE)
    for user_data in users:
        if user_data["username"] == username:
            user = User.from_dict(user_data)
            if user.verify_password(password):
                return user
            else:
                raise ValueError("Неверный пароль")
    raise ValueError(f"Пользователь '{username}' не найден")


@log_action("BUY", verbose=True)
def buy(user: User, currency_code: str, amount: float):
    if amount <= 0:
        raise ValueError("'amount' должен быть положительным числом")

    try:
        currency = get_currency(currency_code)
    except CurrencyNotFoundError as e:
        raise e

    portfolios = db.read_json(settings.PORTFOLIOS_FILE)
    portfolio_data = next((p for p in portfolios if p["user_id"] == user.user_id), None)
    if not portfolio_data:
        raise ValueError("Портфель не найден")

    portfolio = Portfolio.from_dict(portfolio_data)

    wallet = portfolio.get_wallet(currency_code)
    if not wallet:
        portfolio.add_currency(currency_code)
        wallet = portfolio.get_wallet(currency_code)

    old_balance = wallet.balance
    wallet.deposit(amount)
    new_balance = wallet.balance

    db.update_portfolio(user.user_id, portfolio)

    # Курс для оценки
    rates = db.read_json(settings.RATES_FILE)
    key = f"{currency_code}_USD"
    rate = rates.get(key, {}).get("rate", 1.0)
    value_usd = round(amount * rate, 2)

    return (
        f"Покупка выполнена: {amount:.4f} {currency_code} по курсу {rate:.2f} USD/{currency_code}\n"
        f"Изменения: было {old_balance:.4f} → стало {new_balance:.4f}\n"
        f"Оценочная стоимость: {value_usd:.2f} USD"
    )


@log_action("SELL", verbose=True)
def sell(user: User, currency_code: str, amount: float):
    if amount <= 0:
        raise ValueError("'amount' должен быть положительным числом")

    try:
        currency = get_currency(currency_code)
    except CurrencyNotFoundError as e:
        raise e

    portfolios = db.read_json(settings.PORTFOLIOS_FILE)
    portfolio_data = next((p for p in portfolios if p["user_id"] == user.user_id), None)
    if not portfolio_data:
        raise ValueError("Портфель не найден")

    portfolio = Portfolio.from_dict(portfolio_data)
    wallet = portfolio.get_wallet(currency_code)
    if not wallet:
        raise CurrencyNotFoundError(currency_code)

    old_balance = wallet.balance
    if old_balance < amount:
        raise InsufficientFundsError(currency_code, old_balance, amount)

    wallet.withdraw(amount)
    new_balance = wallet.balance

    db.update_portfolio(user.user_id, portfolio)

    rates = db.read_json(settings.RATES_FILE)
    key = f"{currency_code}_USD"
    rate = rates.get(key, {}).get("rate", 1.0)
    value_usd = round(amount * rate, 2)

    return (
        f"Продажа: {amount:.4f} {currency_code} по курсу {rate:.2f} USD/{currency_code}\n"
        f"Изменения: было {old_balance:.4f} → стало {new_balance:.4f}\n"
        f"Выручка: {value_usd:.2f} USD"
    )


@log_action("GET-RATE")
def get_rate(from_code: str, to_code: str):
    """Получение курса валют с проверкой и TTL."""
    try:
        from_currency = get_currency(from_code)
        to_currency = get_currency(to_code)
    except CurrencyNotFoundError as e:
        raise e

    rates = db.read_json(settings.RATES_FILE)
    key = f"{from_code}_{to_code}"
    if key not in rates:
        raise ApiRequestError(f"Нет данных для {from_code}->{to_code}")

    rate_info = rates[key]
    updated_at = datetime.fromisoformat(rate_info["updated_at"])
    age = (datetime.now() - updated_at).total_seconds()
    if age > settings.RATES_TTL_SECONDS:
        raise ApiRequestError("Данные устарели")

    return f"Курс {from_code}→{to_code}: {rate_info['rate']} (обновлено: {rate_info['updated_at']})"
from datetime import datetime
from finalproject_borovinskikh_m25_555.valutatrade_hub.core.currencies import get_currency
from finalproject_borovinskikh_m25_555.valutatrade_hub.infra.database import DatabaseManager
from finalproject_borovinskikh_m25_555.valutatrade_hub.infra.settings import SettingsLoader

@log_action("SHOW_PORTFOLIO", verbose=False)
def show_portfolio(user):
    """Отображает состояние кошелька пользователя"""
    db = DatabaseManager()
    settings = SettingsLoader()

    portfolios = db.read_json(settings.PORTFOLIOS_FILE)
    portfolio_data = next((p for p in portfolios if p["user_id"] == user.user_id), None)

    if not portfolio_data or not portfolio_data.get("wallets"):
        return f"Портфель пользователя '{user.username}' пуст."

    wallets = portfolio_data["wallets"]
    total_usd = 0
    lines = [f"Портфель пользователя '{user.username}' (база: USD):"]

    for code, data in wallets.items():
        currency = get_currency(code)
        balance = data.get("balance", 0)
        rate, _ = get_rate(code, "USD")
        value_usd = balance * rate
        total_usd += value_usd
        lines.append(f"- {code}: {balance:.4f} → {value_usd:.2f} USD")

    lines.append("-----------------------------------")
    lines.append(f"ИТОГО: {total_usd:.2f} USD")

    return "\n".join(lines)

