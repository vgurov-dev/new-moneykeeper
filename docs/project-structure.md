# Структура проекта new-moneykeeper

Документ описывает **новое** приложение Moneykeeper: как устроен репозиторий, слои кода, инфраструктура и фронтенд. Папка `legacy/` — только справочник по старому Flask-приложению; в разработку новых фич она **не входит**.

Ориентир: **MVP быстро и просто**, без преждевременной оптимизации под нагрузку. Усложнение (воркеры, кэш, отдельный ingress, observability-stacks) — отдельными этапами после MVP.

Профиль стека: [`project-profile.yaml`](../project-profile.yaml) (`postgres`, `sqlalchemy`, `alembic`, `compose`, воркеры и LLM выключены).

---

## Дерево репозитория (что относится к продукту)

```
new-moneykeeper/
├── templates/
│   ├── app/                 # Backend: FastAPI, доменные модули, миграции, compose
│   └── web/                 # Frontend (Vue): целевое место для SPA (MVP)
├── templates/module/        # Шаблон спеки модуля и инкрементов (delta, verdicts)
├── docs/
│   ├── project-structure.md # этот файл
│   ├── adr/                 # архитектурные решения по домену
│   ├── kit/                 # детали kit (слои, compose, гейты)
│   └── process/             # pipeline агентов и процесс
├── .cursor/                 # правила, skills, агенты
├── scripts/                 # проверки process-kit в корне репо
├── project-profile.yaml
├── AGENTS.md
└── legacy/                  # только reference, не расширяем
```

**Где живёт рабочий код приложения**

| Путь | Роль |
|------|------|
| `templates/app/` | Единственный активный backend: API, БД, тесты, `docker compose` |
| `templates/web/` | Vue SPA: UI, вызовы REST API, сборка Vite (каталог добавляется по мере старта фронта) |
| `docs/adr/` | Решения, которые нельзя «размазать» по коду (например, [double-entry ledger](adr/0002-ledger-double-entry.md)) |
| `templates/module/` | Спека фичи, критерии приёмки, задачи инкремента — до/вместе с кодом в `app/modules/` |

Подробнее про слои в kit: [kit/architecture-layers.md](kit/architecture-layers.md).

---

## Backend: слоистая архитектура

Принцип: **вертикальные модули** (feature slices) + **общий core** без импортов из фич. Границы проверяются import-linter в `templates/app/.importlinter`.

### Слои внутри одного модуля

Каждая предметная область — каталог `templates/app/app/modules/<name>/`:

| Слой | Файл | Ответственность | Может импортировать |
|------|------|-----------------|---------------------|
| HTTP | `router.py` | Маршруты, `Depends`, `response_model`, статусы | `schemas`, `deps`, свой `service` |
| Контракт API | `schemas.py` | Pydantic v2: запрос/ответ, валидация на границе | только stdlib / pydantic |
| Приложение | `service.py` | Бизнес-правила, оркестрация, доменные ошибки (`Problem`) | свой `repo`, **чужой** `service` (не repo!) |
| Персистентность | `repo.py` | SQLAlchemy 2 async, запросы, транзакции на уровне репозитория | свой `models`, `app.core.db` |
| Доменная модель БД | `models.py` | SQLAlchemy mappings | `app.core` при необходимости |
| DI | `deps.py` | Фабрики сервисов/сессий для FastAPI | `service`, `repo`, `core` |

**Жёсткие правила (не обсуждаются на MVP)**

1. `app/core/*` **не импортирует** `app/modules/*`.
2. Модуль **не импортирует** `repo` или `models` **другого** модуля.
3. Межмодульное взаимодействие: **`service → service`** (или общие примитивы в `core`, если это truly shared infra).
4. В `router.py` нет SQL и сложной бизнес-логики — только HTTP-обвязка.
5. Ошибки домена → `Problem` → `application/problem+json` ([`app/core/errors.py`](../templates/app/app/core/errors.py)).

### Core (`templates/app/app/core/`)

Общая инфраструктура backend, без фич:

| Компонент | Назначение |
|-----------|------------|
| `settings.py` | Единая конфигурация через `pydantic-settings`, секреты — `SecretStr` |
| `db.py` | Async engine, session factory |
| `errors.py` | RFC 9457 problem+json |
| `logging.py` | structlog / уровни логов |
| `security.py` | Auth baseline (по мере появления логина) |
| `llm/` | Заготовка под LLM; при `llm.enabled: false` в профиле не используется в MVP |

### Точка входа и регистрация API

- [`app/main.py`](../templates/app/app/main.py): создание `FastAPI`, lifespan, подключение роутеров модулей.
- Префикс REST: `/api/v1/<module>/...` (см. `example`, `health`).
- OpenAPI — контракт с фронтом; снапшот в `templates/app/docs/api/openapi.json` (гейт в `check.sh`).

### Поток запроса (MVP)

```mermaid
sequenceDiagram
    participant C as Client (Vue)
    participant R as router.py
    participant S as service.py
    participant Rep as repo.py
    participant DB as PostgreSQL

    C->>R: HTTP + JSON
    R->>S: Depends(service)
    S->>Rep: доменные операции
    Rep->>DB: async SQLAlchemy
    DB-->>Rep: rows
    Rep-->>S: entities / DTO
    S-->>R: schemas (Pydantic)
    R-->>C: JSON response
```

### Доменные модули (текущее и планируемое)

| Модуль | Статус | Заметка |
|--------|--------|---------|
| `health` | есть | `/health`, `/ready` для compose и probes |
| `example` | есть | образец полного среза слоёв |
| `ledger` | в работе | double-entry; ADR-0002, миграции Alembic |
| остальные (счета, категории, отчёты, пользователь…) | план | каждый — отдельный каталог под `app/modules/` |

Спека нового модуля: копия/адаптация `templates/module/spec.yaml` + инкремент в `templates/module/increments/<NNN>/`.

### Модели данных (уже в коде и в БД)

ORM-классы лежат только в `app/modules/<name>/models.py` и наследуют [`Base`](../templates/app/app/core/db.py). Соответствующие таблицы создаются миграциями Alembic в `templates/app/alembic/versions/`. Pydantic-модели в `schemas.py` — **отдельный** слой API-контрактов; здесь перечислены именно сущности БД.

На сегодня в схеме **четыре таблицы** в двух модулях. У `ledger` пока есть `models.py` и доменная валидация [`entry.py`](../templates/app/app/modules/ledger/entry.py); HTTP (`router` / `service` / `repo`) ещё не подключены.

#### Модуль `example` (учебный срез kit)

| ORM-класс | Таблица | Миграция | Назначение |
|-----------|---------|----------|------------|
| `ExampleItem` | `example_items` | `001_example` | Демо CRUD и прохождение всех слоёв (`router` → `service` → `repo`). Поля: `id` (UUID), `title`. На продукта Moneykeeper не влияет; можно удалить, когда перестанет быть нужен как образец. |

#### Модуль `ledger` (ядро учёта, [ADR-0002](adr/0002-ledger-double-entry.md))

Double-entry журнал: проводки только через **пары IN/OUT** с положительными суммами; баланс счёта считается как Σ IN − Σ OUT и **не хранится** в отдельном поле.

| ORM-класс | Таблица | Миграция | Назначение |
|-----------|---------|----------|------------|
| `LedgerAccount` | `ledger_accounts` | `19f01d65ac94` | Счёт в книге пользователя: кошелёк, банковский счёт, статья дохода/расхода, займ и т.п. Поле `kind` (`wallet` \| `account` \| `income` \| `expense` \| `loan`) задаёт роль; отдельной таблицы «категорий» нет — категория = счёт. `owner_user_id` — владелец (пока целое число, без ORM-модели пользователя). |
| `JournalEntry` | `journal_entries` | `19f01d65ac94` | Одна операция в журнале (дата `posted_at`, текст `description`). Запись **неизменяемая**; исправления — новая запись со ссылкой `reverses_entry_id` на сторнируемую. `idempotency_key` — защита от повторной отправки той же операции. |
| `PostingRow` | `postings` | `19f01d65ac94` | Строка проводки внутри записи: ссылка на `journal_entries` и `ledger_accounts`, сумма `amount` (> 0, `NUMERIC(14,2)`), сторона `direction` (`in` / `out`). Класс назван `PostingRow`, чтобы не путать с доменным dataclass `Posting` в `entry.py`. |

Доменный enum `Direction` и функция `validate_entry()` в [`entry.py`](../templates/app/app/modules/ledger/entry.py) проверяют, что в операции есть проводки и **Σ IN = Σ OUT** до записи в БД. В миграции на таблице `postings` уже есть check `amount > 0`; deferred trigger на балансировку всей записи в ADR запланирован, в ревизии Alembic его пока нет.

```mermaid
erDiagram
    ledger_accounts ||--o{ postings : "account_id"
    journal_entries ||--o{ postings : "entry_id"
    journal_entries ||--o| journal_entries : "reverses_entry_id"

    ledger_accounts {
        uuid id PK
        int owner_user_id
        string name
        string kind
    }
    journal_entries {
        uuid id PK
        timestamptz posted_at
        timestamptz created_at
        string description
        string idempotency_key UK
        uuid reverses_entry_id FK
    }
    postings {
        int id PK
        uuid entry_id FK
        uuid account_id FK
        numeric amount
        enum direction
    }
    example_items {
        uuid id PK
        string title
    }
```

**Чего в ORM пока нет (ожидаемые следующие шаги MVP):** пользователь/сессия, валюты (сейчас одна валюта по ADR), теги, импорт выписок, отчёты как отдельные таблицы (часть отчётов может остаться запросами к `postings`).

### Тесты и миграции

| Путь | Назначение |
|------|------------|
| `templates/app/tests/` | pytest async, httpx `AsyncClient`, без live LLM |
| `templates/app/alembic/` | Миграции схемы; бизнес-логики в revisions нет |
| `templates/app/scripts/check.sh` | Локальный T0: ruff, pyright, import-linter, pytest, openapi |

---

## Frontend: Vue (MVP)

Отдельное приложение в **`templates/web/`** (рядом с `templates/app/`, не внутри Python-пакета). Backend остаётся чистым JSON API.

### Целевая структура (простая)

```
templates/web/
├── package.json
├── vite.config.ts
├── index.html
├── src/
│   ├── main.ts              # createApp, router, pinia (по необходимости)
│   ├── App.vue
│   ├── api/                 # клиент к OpenAPI-базе (fetch или openapi-fetch)
│   │   └── client.ts
│   ├── views/               # страницы (операции, счета, отчёты…)
│   ├── components/          # переиспользуемые UI-блоки
│   ├── composables/         # useXxx — логика без раздувания компонентов
│   └── router/              # vue-router
├── public/
└── .env.example             # VITE_API_BASE_URL=http://localhost:8000
```

### Слои на фронте (аналогия с backend)

| Слой | Где | Правило |
|------|-----|---------|
| View | `views/*.vue` | Разметка, навигация, минимум логики |
| Компоненты | `components/` | Презентация + события вверх |
| Composables | `composables/` | Состояние экрана, вызовы API |
| API | `api/` | HTTP, типы (желательно из OpenAPI), без UI |
| Router | `router/` | Только маршруты и guards |

**MVP-упрощения**

- Один origin в dev: Vite proxy на `http://localhost:8000` или CORS на API.
- Аутентификация — позже; до этого API в `ENV_KIND=dev` по согласованным правилам stand.
- Без SSR: чистый SPA.
- Стили: один подход на выбор команды (например, простой CSS + компонентная библиотека позже).

Контракт с backend: **только** описанные в OpenAPI эндпоинты и `problem+json` при ошибках.

---

## Инфраструктура (MVP)

Что реально задействовано на первом этапе и что **намеренно отложено**.

### Задействовано сейчас

| Компонент | Где / как | Роль |
|-----------|-----------|------|
| **PostgreSQL 17** | `compose.yaml` → сервис `postgres` | Основное хранилище |
| **FastAPI + Uvicorn** | `templates/app`, порт `8000` | Async HTTP API |
| **SQLAlchemy 2 (async)** + **asyncpg** | `app/core/db.py`, repos | Доступ к БД |
| **Alembic** | `alembic/`, entrypoint `RUN_MIGRATIONS=1` | Версионирование схемы |
| **Docker Compose** | `templates/app/compose.yaml` | Локально и stand: `api` + `postgres` |
| **uv** | `pyproject.toml`, `uv.lock` | Зависимости Python, воспроизводимые сборки |
| **Multi-stage Dockerfile** | `templates/app/Dockerfile` | Образ API, non-root user |
| **Health probes** | `/health` (процесс), `/ready` (БД) | Compose healthcheck, оркестрация |
| **Process kit / CI helpers** | корень `scripts/`, `check.sh` | Качество и дисциплина репо |

Переменные окружения: см. `templates/app/.env.example`. Только `ENV_KIND=dev` или `stand`; production API/БД агентами не трогаем.

Локальная разработка API:

```bash
cd templates/app && uv sync && bash scripts/check.sh
docker compose up --build   # API :8000, Postgres на хосте :5433
```

Подробнее: [kit/container-runtime.md](kit/container-runtime.md).

### Отложено до post-MVP (профиль уже фиксирует «выкл»)

| Компонент | Сейчас | Когда понадобится |
|-----------|--------|-------------------|
| Фоновые воркеры (`arq` / `huey`) | `workers.kind: none` | Отложенная отправка, импорт выписок, тяжёлые отчёты |
| LLM / vector store | `llm.enabled: false` | Умные подсказки, категоризация — отдельный инкремент |
| Redis / кэш сессий | нет | Масштабирование сессий, rate limit |
| Отдельный reverse proxy + TLS | нет | Публичный stand/production |
| Observability stack (OTel, Langfuse…) | `tracing: none` | SLO, расследования под нагрузкой |
| Отдельный CDN для статики | нет | После выноса фронта в prod-сборку |

### Stand (кратко)

Тот же compose-образ и Postgres; секреты — по [kit/secrets-sops.md](kit/secrets-sops.md). Миграции — один раз при старте реплики API (`RUN_MIGRATIONS=1`), без гонок нескольких реплик на `upgrade head`.

---

## Связь частей системы (MVP)

```mermaid
flowchart LR
    subgraph dev["Локальная разработка"]
        WEB["templates/web<br/>Vue + Vite"]
        API["templates/app<br/>FastAPI"]
        PG[(PostgreSQL)]
    end

    WEB -->|"REST /api/v1"| API
    API --> PG
```

---

## Как добавлять фичу (чеклист)

1. ADR — если меняется доменная модель или import-linter контракты.
2. Спека / delta в `templates/module/` (критерии приёмки, API base path).
3. Каталог `app/modules/<name>/` со всеми слоями; роутер в `main.py`.
4. Alembic revision при изменении схемы ([alembic-migration-safety](kit/migration-safety.md)).
5. Тесты в `tests/`; прогон `bash scripts/check.sh`.
6. Экран(ы) во `templates/web/` + вызовы через `api/client`.
7. При изменении HTTP-контракта — обновить OpenAPI snapshot.

---

## См. также

- [README.md](../README.md) — быстрый старт
- [kit/architecture-layers.md](kit/architecture-layers.md) — углубление по слоям и import-linter
- [process/pipeline.md](process/pipeline.md) — как агенты ведут инкременты
- [kit/api-contracts.md](kit/api-contracts.md) — problem+json, пагинация, OpenAPI
