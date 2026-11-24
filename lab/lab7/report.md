# ДЗ 7. Одна фича с тестами

## Фича и проверка документов до кода

Выбрана проверка порядка дат поездки, часть FR-003 / ФТ-003, сценарий С-1б. Допустимы равные даты, окончание раньше начала запрещено. Это независимая чистая функция, а не полное создание поездки. Проверены `spec.md`, `product.md`, архитектура, API, модель данных, четыре конкретных случая в `testing.md` и зависимость T-001 от T-000. Контракт `date → None` либо `InvalidTripDateRange`, отсутствие хранения и будущая обработка HTTP согласованы; случай равных дат соответствует продукту.

Перед кодом основной агент, действуя по поручению пользователя, утвердил границы и исправил противоречия: общие положения архитектуры об интеграционных фикстурах и CI отнесены к будущей интеграции, а в T-000 добавлены команды в корневом AGENTS.md. Идею этих уточнений независимо подтвердил пишущий агент. Владелец решения — основной агент; пользователь поручил самостоятельно утвердить документы, дополнительного согласования не было. После ревью исправлен ошибочный путь импорта в API: `app.trips...` при запуске из `backend`, без изменения поведения контракта; также обновлены статусы. Текст ошибки API «позже» неоднозначен для равных дат, это уже отмечено в API и требует отдельного продуктового решения.

## Процесс и промпты

Пользователь задал последовательность и потребовал одного пишущего агента и независимую проверку. Основной агент подготовил и проверил документы, а отдельный пишущий агент выполнил все изменения каркаса, тестов и кода. Основные поручения (текст сокращён до содержания):

1. «Ознакомься с документами и сообщи противоречия и план; не редактируй до моего сообщения». Агент указал на будущий CI и отсутствие AGENTS.md в T-000; основной агент исправил документы.
2. «Выполни только T-000, включая установку в чистом окружении и запуск smoke по инструкции. Не создавай коммит, тесты T-001 или реализацию». Созданы Python 3.12, lock зависимостей, команды и минимальный каркас. Установка по AGENTS.md завершилась успешно, smoke: `1 passed`, код 0.
3. «Напиши только тесты T-001 по testing.md и минимальную заглушку с NotImplementedError, запусти pytest, сохрани полный вывод и код возврата; не реализуй логику». Основной агент проверил падение и зафиксировал тесты.
4. «Красный прогон проверен, тесты и заглушка зафиксированы. Реализуй только T-001 по контракту, прогони полный pytest; контракты и тесты не меняй». Тот же агент реализовал функцию.
5. Другой новой сессии: «Изучи спецификацию, архитектуру, контракты, план, тесты, реализацию и diff. Найди расхождения, формальные тесты-заглушки, подгонку ожиданий под код, проблемы зависимостей и границ; не вноси правок». Результат ниже.

История: `aed7bb4` — документация до кода; `79e237d` — каркас; `abf1f34` — тесты и заглушка; `1ff86e1` — реализация. Порядок доказывает, что поведенческие тесты зафиксированы раньше реализации.

## Красный прогон до реализации

Из `backend`: `. .venv/bin/activate; python -m pytest > /tmp/travelmate-red.txt 2>&1`. Код возврата **1**. Импорты и сбор тестов работали, все четыре проверки фичи упали на намеренной заглушке `NotImplementedError`; smoke прошёл. Полный сохранённый вывод:

```text
============================= test session starts ==============================
platform darwin -- Python 3.12.3, pytest-8.3.5, pluggy-1.5.0
rootdir: /Users/platonovaekaterina/Desktop/ии/aidev-batonovvva/backend
configfile: pyproject.toml
testpaths: tests
collected 5 items

tests/test_smoke.py .                                                    [ 20%]
tests/trips/test_date_validation.py FFFF                                 [100%]

=================================== FAILURES ===================================
__________________ test_valid_trip_dates_return_none[normal] ___________________

start_date = datetime.date(2027, 6, 1), end_date = datetime.date(2027, 6, 5)

    @pytest.mark.parametrize(
        ("start_date", "end_date"),
        [
            (date(2027, 6, 1), date(2027, 6, 5)),
            (date(2027, 6, 1), date(2027, 6, 1)),
            (date(2027, 12, 31), date(2028, 1, 1)),
        ],
        ids=["normal", "same-day", "year-boundary"],
    )
    def test_valid_trip_dates_return_none(start_date: date, end_date: date) -> None:
>       assert validate_trip_dates(start_date, end_date) is None

tests/trips/test_date_validation.py:20: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

start_date = datetime.date(2027, 6, 1), end_date = datetime.date(2027, 6, 5)

    def validate_trip_dates(start_date: date, end_date: date) -> None:
        """Validate the order of the trip dates."""
>       raise NotImplementedError
E       NotImplementedError

app/trips/date_validation.py:12: NotImplementedError
_________________ test_valid_trip_dates_return_none[same-day] __________________

start_date = datetime.date(2027, 6, 1), end_date = datetime.date(2027, 6, 1)

    @pytest.mark.parametrize(
        ("start_date", "end_date"),
        [
            (date(2027, 6, 1), date(2027, 6, 5)),
            (date(2027, 6, 1), date(2027, 6, 1)),
            (date(2027, 12, 31), date(2028, 1, 1)),
        ],
        ids=["normal", "same-day", "year-boundary"],
    )
    def test_valid_trip_dates_return_none(start_date: date, end_date: date) -> None:
>       assert validate_trip_dates(start_date, end_date) is None

tests/trips/test_date_validation.py:20: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

start_date = datetime.date(2027, 6, 1), end_date = datetime.date(2027, 6, 1)

    def validate_trip_dates(start_date: date, end_date: date) -> None:
        """Validate the order of the trip dates."""
>       raise NotImplementedError
E       NotImplementedError

app/trips/date_validation.py:12: NotImplementedError
_______________ test_valid_trip_dates_return_none[year-boundary] _______________

start_date = datetime.date(2027, 12, 31), end_date = datetime.date(2028, 1, 1)

    @pytest.mark.parametrize(
        ("start_date", "end_date"),
        [
            (date(2027, 6, 1), date(2027, 6, 5)),
            (date(2027, 6, 1), date(2027, 6, 1)),
            (date(2027, 12, 31), date(2028, 1, 1)),
        ],
        ids=["normal", "same-day", "year-boundary"],
    )
    def test_valid_trip_dates_return_none(start_date: date, end_date: date) -> None:
>       assert validate_trip_dates(start_date, end_date) is None

tests/trips/test_date_validation.py:20: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

start_date = datetime.date(2027, 12, 31), end_date = datetime.date(2028, 1, 1)

    def validate_trip_dates(start_date: date, end_date: date) -> None:
        """Validate the order of the trip dates."""
>       raise NotImplementedError
E       NotImplementedError

app/trips/date_validation.py:12: NotImplementedError
______________ test_end_before_start_raises_value_error_subclass _______________

    def test_end_before_start_raises_value_error_subclass() -> None:
        assert issubclass(InvalidTripDateRange, ValueError)
        with pytest.raises(InvalidTripDateRange):
>           validate_trip_dates(date(2027, 6, 1), date(2027, 5, 1))

tests/trips/test_date_validation.py:26: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

start_date = datetime.date(2027, 6, 1), end_date = datetime.date(2027, 5, 1)

    def validate_trip_dates(start_date: date, end_date: date) -> None:
        """Validate the order of the trip dates."""
>       raise NotImplementedError
E       NotImplementedError

app/trips/date_validation.py:12: NotImplementedError
=========================== short test summary info ============================
FAILED tests/trips/test_date_validation.py::test_valid_trip_dates_return_none[normal]
FAILED tests/trips/test_date_validation.py::test_valid_trip_dates_return_none[same-day]
FAILED tests/trips/test_date_validation.py::test_valid_trip_dates_return_none[year-boundary]
FAILED tests/trips/test_date_validation.py::test_end_before_start_raises_value_error_subclass
========================= 4 failed, 1 passed in 0.02s ==========================

Exit code: 1
```

## Независимое ревью и итог

Новая сессия не обнаружила дефектов логики, отклонения от FR-003 или подгонки ожиданий. Она отметила неточный путь импорта и устаревшие статусы; основной агент исправил оба пункта. Smoke `assert True` проверяет только запуск pytest и не засчитывается как проверка фичи. Четыре проверки фичи содержательно сверяют заранее заданные даты и исключение. После исправлений повторён полный запуск: из `backend` — `. .venv/bin/activate && python -m pytest`; код возврата **0**, полный вывод:

```text
============================= test session starts ==============================
platform darwin -- Python 3.12.3, pytest-8.3.5, pluggy-1.5.0
rootdir: /Users/platonovaekaterina/Desktop/ии/aidev-batonovvva/backend
configfile: pyproject.toml
testpaths: tests
collected 5 items

tests/test_smoke.py .                                                    [ 20%]
tests/trips/test_date_validation.py ....                                 [100%]

============================== 5 passed in 0.01s ===============================
```

## Сбои и отступления

- Первый запуск пишущего агента не стартовал: рабочий каталог `backend` ещё не существовал. Каталоги созданы из корня, повтор прошёл; до ошибки изменений не было.
- При применении замечаний ревью основной агент запустил скрипт правки документов из `backend`, получил `FileNotFoundError`; файлы изменены не были. Повтор из корня прошёл; итоговые тесты перезапущены после исправлений. В той же первоначальной команде pytest прошёл, но не заменяет повтор после исправлений.
- Не реализованы HTTP, обработка строковых дат, авторизация, сохранение поездки и членства, БД, клиент и интеграционные тесты. Поэтому ни отказ API без записи, ни полная FR-003 ещё не проверены. Figma не использовалась.
- Рабочее время текущей части: начало 24.11.2026 около 15:44 по Екатеринбургу; окончание около 15:47, примерно 3 минуты; время части 1 в оценку не входит. Данные о расходе токенов и нейрокредитов инструментом не предоставлены; не оцениваются.
