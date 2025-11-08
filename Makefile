.PHONY: install run lint check clean

# Установка зависимостей
install:
	poetry install

# Запуск CLI с аргументами (пример: make run ARGS="register alice 1234")
run:
	poetry run python3 src/finalproject_borovinskikh_m25_555/main.py $(ARGS)

# Проверка синтаксиса
lint:
	poetry run ruff check src

# Проверка pyproject.toml и зависимостей
check:
	poetry check

# Очистка кэшей и файлов __pycache__
clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

