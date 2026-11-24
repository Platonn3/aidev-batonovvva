# Правила для агента

## Дизайн и Figma
- Макеты — в Figma, файл https://www.figma.com/design/J2jkZo0siKrEA4ei5OviDC (fileKey `J2jkZo0siKrEA4ei5OviDC`), страница «Экраны». Чужие страницы не трогать.
- С Figma — только через MCP-сервер `figma-console`; своих скриптов не писать.
- В каждый вызов с параметром fileKey передавать `J2jkZo0siKrEA4ei5OviDC`; `figma_navigate` не вызывать.
- Асинхронный API: `setCurrentPageAsync`, `getNodeByIdAsync`; у больших `figma_execute` — timeout до 300000; строй экран за вызов; упал на середине — удали недоделанное и повтори.
- Цифры и тексты брать только из `docs/design.md` (часть 2, тестовые данные), ничего не придумывать.
- После каждого экрана — снимок и проверка: наложения, обрезанный текст, цифры по `docs/design.md`.
- В итоге — раздел «Сбои и отступления»: ошибки инструментов, упавшие попытки, расхождения с ТЗ, что не проверено.


## Backend: окружение и проверки

Из корня репозитория создайте окружение Python 3.12, установите зафиксированные зависимости и запустите тесты:

```sh
cd backend
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dev.lock
python -m pytest
```

Подробности — в `backend/README.md`; `.venv` не добавлять в Git.
