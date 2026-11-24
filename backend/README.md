# Backend TravelMate

Текущий каркас предназначен для Python 3.12. Установка тестовых зависимостей и запуск из корня репозитория:

```sh
cd backend
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dev.lock
python -m pytest
```

`requirements-dev.lock` фиксирует версии pytest и его зависимостей для Python 3.12. Для повторного запуска в новом терминале достаточно перейти в `backend`, активировать `.venv` и выполнить `python -m pytest`. Приложение, API и база данных пока не реализованы.
