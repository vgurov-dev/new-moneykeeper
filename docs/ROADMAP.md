# Roadmap: FastAPI + Vue 3 (auth + ledger)

Дата среза: 2026-12-19 (конец дня). Ветка: `feat/auth-sessions`.

## Статус

| Слой | Что | Статус |
|---|---|---|
| 0 | Каркас: `core/db.py` (async SQLAlchemy, `SessionLocal`), settings, Docker/compose, Alembic | done |
| 1 | `core/security`: argon2-хэш, Fernet для TOTP-секрета, pyotp, replay-защита (`totp_last_step`) | done |
| 2 | `users`: model, repo, service (Protocol + fake), CLI, миграция | done |
| 3a | `auth` service: login/authenticate/logout, `AuthSession`, серверные сессии (SHA-256 токена в БД) | done |
| 3b | `auth` HTTP: deps, cookie, router `/auth/login`, `/auth/logout`, `/auth/me` (проверено curl с cookie jar) | done |
| 4 | 2FA TOTP: enrollment, pre-auth login, Fernet settings, ADR-0004 | done |

## Принятые решения

- DI через конструктор; сборка в `deps.py` (Depends) и вручную в CLI.
- `UserRepoProtocol` описывает только `get_by_email` и `add`.
- Тесты плоско в `tests/`; `FakeUserRepo` живёт рядом с тестами.
- Email хранится в lower-case, уникальность задаёт UNIQUE в БД.
- Минимальная длина пароля 12 (зафиксировать в ADR).
- Драйвер БД: asyncpg (проверить в pyproject).
- Все модели регистрируются в `app/models_registry.py`, его импортирует `alembic/env.py`.
- Во всех пакетах есть `__init__.py`.

## Открытые вопросы

- [ ] Commit в роутерах: пока явный `session.commit()` в хэндлере, решить про unit of work.
- [ ] CSRF для cookie-сессий (SameSite=Lax + проверка Origin) до фронта.
- [ ] `ledger_accounts.owner_user_id`: int или UUID + FK на `users.id`. Решить до миграции ledger.
- [ ] Обработка `IntegrityError` -> `EmailTakenError` в repo (+ интеграционный тест).
- [ ] Commit/транзакция в роутерах: `get_session` или unit of work.
- [ ] Убрать/оставить SQLite для тестов (`aiosqlite`).
- [ ] Разобрать проблемы pyright/ruff в `test_security.py`, `test_core.py`; `git add` untracked.

## Остаток

### Слой 3: auth без 2FA
- [x] Тесты (red): login, неверный пароль, неизвестный email (одинаковый ответ), inactive user
- [x] Модель сессии + миграция
- [x] `auth.service`: login/logout, выпуск и проверка сессии
- [x] Cookie (HttpOnly, SameSite), dependency `current_user`
- [x] Роутер `/auth/login`, `/auth/logout`, `/auth/me`
- [ ] Rate limit / lockout на логин
- [x] Gate: pytest, ruff, pyright, lint-imports

**Остаток слоя 3:** rate limit / lockout на логин.

### Слой 4: 2FA (TOTP)
- [x] `users.service`: `begin_totp_setup`, `enable_totp`, `update_password_hash`, `verify_totp_code`
- [x] Enrollment: секрет, otpauth URI, подтверждение кодом (`/auth/totp/setup`, `/auth/totp/confirm`)
- [x] Логин в два шага (pre-auth `auth_pre_sessions` + cookie `preauth`)
- [x] Replay-защита через `totp_last_step`
- [x] Fernet keys в Settings / `.env.example` (ADR-0004)
- [ ] Recovery-коды (отложено)

### Слой 5: ledger
- [ ] Решение по типу `owner_user_id`, миграция
- [ ] Repo/service/router, проверка владельца
- [ ] Интеграционные тесты на Postgres (`tests/integration/` вместо плоской структуры)

### Слой 6: frontend (Vue 3)
- [ ] Vite + TS + `<script setup>` + Pinia + Vue Router
- [ ] Страница логина, 2FA, guard маршрутов
- [ ] Выбор UI-библиотеки (сравнить таблицей)
- [ ] CORS/cookie между фронтом и бэком

### Слой 7: качество и CI
- [ ] pre-commit (ruff, pyright)
- [ ] CI: pytest + coverage, lint-imports
- [ ] pip-audit, bandit, secret scan
- [ ] Playwright e2e: login + 2FA
- [ ] Dockerfile prod, healthcheck

## Gate для каждого слоя

```bash
uv run pytest
uv run ruff check && uv run pyright && uv run lint-imports
uv run alembic upgrade head && uv run alembic downgrade -1 && uv run alembic upgrade head
```

Критерий: тесты зелёные, миграция откатывается, ручная проверка слоя пройдена.
