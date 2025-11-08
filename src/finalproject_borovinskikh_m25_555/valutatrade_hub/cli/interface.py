import argparse
from finalproject_borovinskikh_m25_555.valutatrade_hub.core.usecases import (
    register,
    login,
    buy,
    sell,
    show_portfolio,
    get_rate,
)
from finalproject_borovinskikh_m25_555.valutatrade_hub.core.exceptions import (
    InsufficientFundsError,
    CurrencyNotFoundError,
    ApiRequestError,
)

# new imports for parser service
from finalproject_borovinskikh_m25_555.valutatrade_hub.parser_service.config import ParserConfig
from finalproject_borovinskikh_m25_555.valutatrade_hub.parser_service.storage import RatesStorage
from finalproject_borovinskikh_m25_555.valutatrade_hub.parser_service.updater import RatesUpdater
from finalproject_borovinskikh_m25_555.valutatrade_hub.infra.settings import SettingsLoader
from finalproject_borovinskikh_m25_555.valutatrade_hub.infra.database import DatabaseManager


def main():
    parser = argparse.ArgumentParser(description="ValutaTrade Hub — консольный симулятор валютного кошелька.")
    subparsers = parser.add_subparsers(dest="command")

    # --- Регистрация ---
    reg = subparsers.add_parser("register", help="Регистрация нового пользователя")
    reg.add_argument("username")
    reg.add_argument("password")

    # --- Вход ---
    login_parser = subparsers.add_parser("login", help="Вход пользователя")
    login_parser.add_argument("username")
    login_parser.add_argument("password")

    # --- Покупка ---
    buy_parser = subparsers.add_parser("buy", help="Купить валюту")
    buy_parser.add_argument("username")
    buy_parser.add_argument("password")
    buy_parser.add_argument("currency_code")
    buy_parser.add_argument("amount", type=float)

    # --- Продажа ---
    sell_parser = subparsers.add_parser("sell", help="Продать валюту")
    sell_parser.add_argument("username")
    sell_parser.add_argument("password")
    sell_parser.add_argument("currency_code")
    sell_parser.add_argument("amount", type=float)

    # --- Портфель ---
    show_parser = subparsers.add_parser("show-portfolio", help="Показать портфель")
    show_parser.add_argument("username")
    show_parser.add_argument("password")

    # --- Курс валют ---
    rate_parser = subparsers.add_parser("get-rate", help="Получить курс валюты")
    rate_parser.add_argument("from_code")
    rate_parser.add_argument("to_code")

    # --- UPDATE-RATES (новое) ---
    upd = subparsers.add_parser("update-rates", help="Обновить кэш курсов из внешних API")
    upd.add_argument("--source", choices=["coingecko", "exchangerate"], help="Обновить только из выбранного источника")

    # --- SHOW-RATES (новое) ---
    sr = subparsers.add_parser("show-rates", help="Показать курсы из локального кэша")
    sr.add_argument("--currency", help="Фильтр по коду валюты, например BTC")
    sr.add_argument("--top", type=int, help="Показать N самых дорогих пар (по курсу)")
    # базовая валюта на этом этапе фиксирована USD, флаг --base опустим

    args = parser.parse_args()

    try:
        if args.command == "register":
            print(register(args.username, args.password))

        elif args.command == "login":
            user = login(args.username, args.password)
            print("Вход выполнен:", user.get_user_info())

        elif args.command == "buy":
            user = login(args.username, args.password)
            print(buy(user, args.currency_code, args.amount))

        elif args.command == "sell":
            user = login(args.username, args.password)
            print(sell(user, args.currency_code, args.amount))

        elif args.command == "show-portfolio":
            user = login(args.username, args.password)
            print(show_portfolio(user))

        elif args.command == "get-rate":
            rate, updated = get_rate(args.from_code, args.to_code)
            print(f"1 {args.from_code} = {rate:.6f} {args.to_code} (обновлено: {updated})")

        elif args.command == "update-rates":
            cfg = ParserConfig()
            storage = RatesStorage(cfg)
            updater = RatesUpdater(cfg, storage)
            summary = updater.run_update(source=args.source)
            print(f"Update successful. Total rates updated: {summary['total_pairs']}. Last refresh: {summary['last_refresh']}")

        elif args.command == "show-rates":
            settings = SettingsLoader()
            db = DatabaseManager()
            cache = db.read_json(settings.RATES_FILE)
            if not cache or not cache.get("pairs"):
                print("Локальный кеш курсов пуст. Выполните 'update-rates', чтобы загрузить данные.")
            else:
                pairs = cache.get("pairs", {})
                last = cache.get("last_refresh", "unknown")

                # фильтр по валюте
                if args.currency:
                    cur = args.currency.strip().upper()
                    pairs = {k: v for k, v in pairs.items() if k.startswith(f"{cur}_")}

                # сортировка
                items = list(pairs.items())
                items.sort(key=lambda kv: kv[1].get("rate", 0), reverse=True)

                if args.top and args.top > 0:
                    items = items[:args.top]

                print(f"Rates from cache (updated at {last}):")
                for k, v in items:
                    print(f"- {k}: {v.get('rate')} ({v.get('source')})")

        else:
            parser.print_help()

    except InsufficientFundsError as e:
        print(f"Ошибка: {e}")

    except CurrencyNotFoundError as e:
        print(f"Ошибка: {e}")
        print("Подсказка: используйте команду 'get-rate USD EUR' для проверки доступных валют.")

    except ApiRequestError as e:
        print(f"Ошибка API: {e}")
        print("Проверьте подключение к сети и попробуйте позже.")

    except ValueError as e:
        print(f"Ошибка данных: {e}")

    except Exception as e:
        print(f"Непредвиденная ошибка: {e}")


