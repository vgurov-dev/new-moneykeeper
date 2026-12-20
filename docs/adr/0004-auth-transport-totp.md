# ADR-0004: Cookie transport, pre-auth и enrollment TOTP

Status: accepted · Date: 2026-12-21

## Контекст

[ADR-0003](0003-auth.md) зафиксировал крипто-примитивы (Argon2, Fernet TOTP seed, SHA-256 session token). Слой 3 уже выдаёт opaque server session в HttpOnly cookie `session`. Для 2FA нужны: доставка Fernet-ключей из настроек, короткоживущее pre-auth состояние между паролем и TOTP, и HTTP-контракт enrollment без отдачи сырого seed клиенту сверх `otpauth://` URI.

## Decision

### 1. Fernet keys в settings

- Список ключей: `Settings.fernet_keys: list[SecretStr]` (порядок значим, как в ADR-0003 / `SecretBox`).
- Плейсхолдеры только в `.env.example`; реальные значения — локальный `.env` или SOPS на stand.
- `SecretBox` собирается в deps из `get_secret_value()`, значения не логируются.

### 2. Полная сессия — без изменений модели

- Cookie `session`, HttpOnly, SameSite=Lax, `secure` из `cookie_secure`.
- В БД — `auth_sessions` с SHA-256 `token_hash` (как слой 3).

### 3. Pre-auth после пароля при `totp_enabled`

- Отдельная таблица `auth_pre_sessions` (opaque token → SHA-256, `user_id`, `expires_at` ~5 мин, `revoked_at`).
- Cookie `preauth` с теми же флагами, что `session`.
- `POST /auth/login`: без 2FA → 204 + `session`; с 2FA → 200 `{ "status": "need_totp" }` + `preauth` (полная сессия не выдаётся).
- `POST /auth/login/totp`: код + cookie `preauth` → 204 + `session`, pre-auth revoke; cookie `preauth` удаляется.

### 4. Enrollment

- `POST /auth/totp/setup` (нужна полная сессия): генерирует seed, шифрует в `totp_secret_enc`, `totp_enabled` остаётся false до confirm; ответ — `{ "otpauth_uri": "..." }` (QR на бэке не рисуем).
- `POST /auth/totp/confirm`: проверяет код, ставит `totp_enabled=true` и `totp_last_step`.
- Граница модулей: `auth` вызывает только `UserService` для TOTP-персистентности; крипто — `app.core.security`.

### 5. Вне scope

- Recovery codes, rate limit / lockout, CSRF Origin-check (см. ROADMAP), Redis.

## Consequences

- Нужна миграция `auth_pre_sessions` и OpenAPI snapshot для новых маршрутов.
- Тесты логина без 2FA остаются на 204; сценарии с `totp_enabled` требуют time-machine / фиксированного `now` для TOTP.
- Без `FERNET_KEYS` enrollment и verify TOTP недоступны (явная ошибка конфигурации).

## Links

- ADR-0003, `docs/ROADMAP.md` слой 4
- Skills: `fastapi-security-baseline`, `alembic-migration-safety`, `openapi-contract-gate`
