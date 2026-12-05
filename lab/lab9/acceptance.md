# S2 — матрица фактической приёмки

Код и проверки: 2c6ab17. Это результаты агента и read-only ревью,
не пользовательское «готов». Ожидания — docs/testing.md и принятые ADR.

| Проверки | Фактическое доказательство | Итог |
|---|---|---|
| A01–A03 регистрация, нормализация, гонка | test_auth_repository.py, test_auth_api.py; t008-final-check-after-clean-install.txt | Прошли на PostgreSQL |
| A04–A05 границы пароля/email | test_validation.py + HTTP boundary cases test_auth_api.py | Прошли, включая Unicode128 и email254/255 |
| A06 строгий payload/malformed JSON | test_auth_api.py, снимки таблиц до/после | 400 без записи и cookie |
| A07–A08 вход/неверная пара | repository + HTTP + реальный E2E | Прошли, одинаковая ошибка для неизвестной почты/неверного пароля |
| A09–A10 отсутствие/неизвестный/отозванный/истёкший токен | service + HTTP с внедрёнными часами | Прошли до/на/после границы, без sleep |
| A11–A12 выход/старый токен/тело logout | service + HTTP + E2E | Прошли, другая сессия сохраняется |
| A13 Origin до тела/сессии | test_auth_api.py | 403, таблицы неизменны |
| A14 ротация/неудачный вход | service + HTTP | Прошли, неудачный вход не отзывает сессию |
| A15 rollback регистрации/ротации | fault injection repository + HTTP500 | Прошли, внутренности не раскрываются |
| A16 Argon2id и digest | test_auth_repository.py | Разные солёные хеши, verifier, только digest токена |
| A17 cookie/cache/HTTPS | HTTP contract + t008-https-cookie.txt, review-runtime-tls.txt | Реальный Chromium HTTPS, Secure/HttpOnly/Lax, JS не читает session, старый токен 401; TLS1.2 принят,1.0/1.1 отклонены |
| A18 миграции | test_migrations.py; t008-clean-backend.txt | upgrade/introspection/downgrade/upgrade, ограничения и только users/sessions + alembic_version |
| A19 основной UI сценарий | t008-final-e2e.txt | Прошёл на трёх движках, реальный API/БД и сборка без Vite |
| A20 сетевая ошибка выхода/двойная отправка | App.test.tsx + новый E2E route.abort/pending login | Прошли компонентно и в браузере |
| A21 сборка,360px,фокус/контролы | make check, E2E, evidence/screens | Частично: типы/сборка/размеры/фокус/360px прошли; полная матрица двух версий Chrome/Firefox/Safari не выполнена |
| A22 реальные операции поездки после выхода | Принятое исключение объёма S2, проверка S3/S4 | Отложено по решению пользователя, полный FR-002/014 не закрыт |
| Защита среды после ревью | test_runtime_safety.py, env resolver, socket FD, t008-fresh-dev.json | Прошла; чужой сервер/настроенная dev DB не подставляются |
| NFR-001:50VU,1+5мин,p95≤500мс | t008-load.txt; финальный повтор t008-load-final.txt | FAIL: первая попытка p95=1.16с, финальная p95=1.06с; ошибок сценария0, критерий≤500мс не выполнен |
| Проверки стенда | Стенд не развёртывался | Не выполнены, localhost не подменяет стенд |

Команды, полный вывод и exit codes — evidence/*.txt; индекс — command-index.json.
Версии движков — browser-versions.json. Playwright WebKit27.2 не является Safari;
две версии настоящих Chrome/Firefox/Safari не объявляются проверенными.
Токены/cookie и настоящие персональные данные в артефакты не включены.
