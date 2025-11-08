from datetime import datetime
import hashlib
import os


class User:
    def __init__(self, user_id: int, username: str, hashed_password: str, salt: str, registration_date: str):
        self.user_id = user_id
        self.username = username
        self.hashed_password = hashed_password
        self.salt = salt
        self.registration_date = registration_date

    @staticmethod
    def _hash_password(password: str, salt: str) -> str:
        return hashlib.sha256((password + salt).encode()).hexdigest()

    @classmethod
    def create(cls, user_id: int, username: str, password: str):
        salt = os.urandom(4).hex()
        hashed = cls._hash_password(password, salt)
        registration_date = datetime.now().isoformat()
        return cls(user_id, username, hashed, salt, registration_date)

    def verify_password(self, password: str) -> bool:
        return self.hashed_password == self._hash_password(password, self.salt)

    def to_dict(self):
        return {
            "user_id": self.user_id,
            "username": self.username,
            "hashed_password": self.hashed_password,
            "salt": self.salt,
            "registration_date": self.registration_date
        }

    @classmethod
    def from_dict(cls, data: dict):
        return cls(
            user_id=data["user_id"],
            username=data["username"],
            hashed_password=data["hashed_password"],
            salt=data["salt"],
            registration_date=data["registration_date"]
        )


class Wallet:
    def __init__(self, currency_code: str, balance: float = 0.0):
        self.currency_code = currency_code
        self.balance = balance

    def deposit(self, amount: float):
        if amount <= 0:
            raise ValueError("Сумма пополнения должна быть положительной")
        self.balance += amount

    def withdraw(self, amount: float):
        if amount <= 0:
            raise ValueError("Сумма вывода должна быть положительной")
        if amount > self.balance:
            raise ValueError("Недостаточно средств")
        self.balance -= amount

    def to_dict(self):
        return {"currency_code": self.currency_code, "balance": self.balance}

    @classmethod
    def from_dict(cls, data: dict):
        return cls(currency_code=data["currency_code"], balance=data["balance"])


class Portfolio:
    def __init__(self, user_id: int, wallets: dict[str, "Wallet"] | None = None):
        self.user_id = user_id
        self.wallets = wallets or {}

    def add_currency(self, currency_code: str):
        """Добавляет новую валюту, если ее еще нет в портфеле."""
        if currency_code not in self.wallets:
            self.wallets[currency_code] = Wallet(currency_code)

    def get_wallet(self, currency_code: str):
        """Возвращает кошелек по коду валюты (или None)."""
        return self.wallets.get(currency_code)

    def to_dict(self):
        """Преобразует объект в словарь для записи в JSON."""
        return {
            "user_id": self.user_id,
            "wallets": {code: wallet.to_dict() for code, wallet in self.wallets.items()}
        }

    @classmethod
    def from_dict(cls, data: dict):
        """Создает объект Portfolio из словаря (как при чтении из JSON)."""
        wallets_data = data.get("wallets", {})
        wallets = {
            code: Wallet.from_dict(w_data)
            for code, w_data in wallets_data.items()
            if isinstance(w_data, dict)
        }
        return cls(user_id=data["user_id"], wallets=wallets)

