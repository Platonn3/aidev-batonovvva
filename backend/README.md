# Backend TravelMate — локальный S2

Python 3.12; установка из корня: `make dev-setup`. Зафиксированы прямые и
транзитивные Python-зависимости в requirements-dev.lock, npm — package-lock.json.
Node 24.13.1, npm 11.8.0. Docker Desktop должен работать.

`make test-db-up` запускает PostgreSQL 17.12 только на 127.0.0.1:55439.
Локальные базы: travelmate_dev, travelmate_test, travelmate_load. Trust-auth
только для локальной разработки, не конфигурация стенда. Пример переменных
в .env.example; переменные экспортируются оболочкой, .env автоматически не читается.
`make test-db-upgrade`/`make test-db-downgrade` меняют только test DB;
совпадение имени test/dev отклоняется независимо от пароля или host alias.

Из backend: `.venv/bin/python -m pytest`. Из корня: `make check`, `make test-db`.
Интеграционные тесты требуют настоящую отдельную БД; недоступная БД — ошибка.
Никогда не запускайте тесты на рабочих данных. Миграционный тест удаляет
только схему тестовой базы. Не запускайте pytest одновременно с E2E/нагрузкой.

`make dev` запускает API и Vite (127.0.0.1:5173, proxy /api); Ctrl-C останавливает
оба. `make test-tls` запускает временный HTTPS на localhost:8443, проверяет TLS
и завершает процесс. Самоподписанный локальный сертификат/ключ в .local/tls
не добавляются в Git. Проверка не доказывает TLS будущего стенда. Деплоя нет.

`make serve-built` собирает клиент и раздаёт его самим FastAPI на localhost:8000,
без Vite; мигрируется только настроенная локальная dev DB. `make test-e2e`
использует отдельную test DB, реальный сервер и сборку; предварительно
`cd frontend && npx playwright install chromium firefox webkit`.
В macOS bundled Firefox получает отдельный временный app-data каталог;
ограничение macOS на очистку такого каталога показывается предупреждением,
права доступа не изменяются. Playwright WebKit не является проверкой Safari.
`make test-load-smoke`/`make test-load` используют отдельную load DB и локальный
HTTPS; последний прогревает 1 минуту и измеряет 5 минут, 50 пользователей.
Нельзя параллельно запускать pytest/E2E/нагрузку или несколько серверов на
8000/8443. Ctrl-C завершает запущенные скриптами дочерние процессы.
