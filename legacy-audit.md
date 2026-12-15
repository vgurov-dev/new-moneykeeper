# Legacy Moneykeeper audit

Audit of `legacy/` (Flask personal-finance app) as domain reference for the FastAPI rebuild under `templates/app/`.  
Source tree: ~5.3k LOC Python across 49 files. Seed JSON and Alembic migrations are **not** in this public tree.

Date: 2026-12-15 · Branch context: post–SDLC unpack.

---

## 1. Executive summary

| Item | Finding |
|------|---------|
| Stack | Flask 1.1 + SQLAlchemy 1.4 + MySQL (`mysqlclient`) + Jinja/Bootstrap UI |
| Core product | Ledger of signed transactions over a catalog (type → group → purchase) + dashboards/reports |
| Partial domains | Accounts + loans (models + tests; **no HTTP routes**); fonds stub |
| Dead / stub | Obligations, periodical payments, persisted analytics ORM, fond transfers |
| Rebuild stance | Reuse **domain semantics**, not code; drop server-rendered UI; fix ownership/auth gaps |

**Preserve carefully:** transaction sign-by-type rules, regular wallet (`account_id IS NULL`) vs named accounts, loan activation side effects, shared vs user-owned catalog (`author_id IS NULL`).

---

## 2. Stack & entrypoints

| Piece | Path | Notes |
|-------|------|--------|
| CLI / WSGI | `legacy/moneykeeper.py` | `create_app`, Flask-Migrate, `flask test`, numpy Jinja filter |
| Factory | `legacy/app/__init__.py` | Moment, SQLAlchemy, Mail, Bootstrap, LoginManager |
| Config | `legacy/config.py` | `development` / `testing` / `production`; URI from env |
| DB | Flask-SQLAlchemy | MySQL in prod/dev via `DEV_DATABASE_URI` / `PROD_DATABASE_URI` |
| Schema | `db.create_all()` + seed helpers | No checked-in `migrations/`; `/migrations` gitignored historically |

**Blueprint map**

| Blueprint | Prefix | HTTP surface |
|-----------|--------|----------------|
| `main` | `/` | Profile, transactions UI, settings catalog CRUD |
| `auth` | `/auth` | Register / login / confirm / password / email |
| `analytics` | `/analytics` | Dashboards, reports, Excel |
| `transactions` | `/transactions` | Comments API (+ broken category listing) |
| `accounts` | `/accounts` | Registered; **`views.py` empty** |

**Config knobs worth noting**

- Hardcoded fallback `SECRET_KEY` in source
- Date window `2000-01-01` … `2030-12-31`; report max limit 30
- Seed path `data/default_data.json` (**missing** here)
- Downloads under `files/`; admin via `MONEYKEEPER_ADMIN` email

---

## 3. Domain model

### 3.1 Catalog hierarchy (money taxonomy)

```
TransactionType (Доход=1 | Расход=2 | Internal=3)
        ↓
   GroupGoods          # category; author_id NULL = global default
        ↓
   Purchase            # line item + Priority; optional account_id, internal
        ↓
   Transaction.value   # sign forced by type → balances
```

| Model | Table | Key fields |
|-------|-------|------------|
| `TransactionType` | `transaction_types` | `id`, `name` (unique); constants `INCOME/OUTCOME/INTERNAL` |
| `GroupGoods` | `group_goods` | `name`, `transaction_type_id`, `author_id?`, `description` |
| `Purchase` | `purchase` | `name`, `author_id`, `group_goods_id`, `priority_id`, `disabled`, `internal`, `account_id?` |
| `Priority` | `priority` | `name`, `score` (high/low used in “useful vs useless” analytics) |

Seed: `insert_default_*` reads `MONEYKEEPER_DEFAULT_DATA` JSON (types, groups, purchases, priorities).

### 3.2 Ledger

**`Transaction`** (`transactions`)

- Fields: `transaction_date`, `value Numeric(10,2)`, `purchase_id`, `user_id`, `loading_date`, `account_id?`
- Constructor: requires `purchase` + `purchase.group_goods`; value ≠ 0; **sign correction**:
  - income → `+abs(value)`
  - outcome → `-abs(value)`
  - internal → unchanged
- Paired transfer helpers (commit inside model): `add_from_regular_to_loan`, `add_from_loan_to_regular`
- Fond transfer helpers: empty stubs

**`TransactionComment`** (`transaction_comments`)

- `content`, timestamps, `transaction_id` CASCADE, `user_id` CASCADE
- `to_dict()` for JSON API

### 3.3 Identity & RBAC

**`Role` / `Permission` / `User`**

- Permissions bitmask: `ACCOUNTING=1`, `ADMIN=2`
- Roles seeded: User = ACCOUNTING; Administrator = ACCOUNTING|ADMIN
- User: credentials, profile, `confirmed`, Gravatar hash, `member_since` / `last_seen`
- Rels: transactions, group_goods, purchases, accounts, loans
- Auth tokens (itsdangerous): confirm, reset, change-email, **API auth token unused by HTTP**
- **Fat model (~800 LOC):** balance and most analytics queries live on `User`

**Balances**

- **Regular wallet:** `User.balance` = `sum(Transaction.value)` for user where **`account_id IS NULL`**
- **Named account:** `Account.balance` = sum for `(user_id, account_id)`
- **Loan outstanding:** `account.balance - loan.value` (model property)

### 3.4 Accounts / loans / fonds

**`Account`**

- Types: `LIFE | SAVING | LOANS` (`AccountType`)
- Status FSM: `UNDEFINED → DRAFT → ACTIVE ↔ FREEZED → CLOSED → ARCHIVE`
- Created as `DRAFT`; `set_active` / `set_closed` implemented; freeze stubby

**`Loan`**

- On create: auto-creates LOANS `Account` named via `AccountHelper.prefix_name + name`, status `DRAFT`
- `set_active()`: creates internal `Purchase` (`LoanHepler.purchase_prefix_name + name`), activates account
- `pay` / `send_to_regular`: paired transfer transactions
- FSM: `DRAFT → ACTIVE → CLOSED → ARCHIVE`

**`Fond` / `FondType`**

- Schema present; typo FK `purcahse_id`; `balance` always `0`; transfers unimplemented → **defer in rebuild**

**`RegularAccount`**

- Non-ORM helper object (not a table); balance stub returns `0` (real regular balance is on `User`)

### 3.5 Analytics persistence

`app/models/analytics.py` — **fully commented out** (`AnalyticsReport`, excludes). Live analytics are in-process pandas + Chart.js JSON, not ORM.

---

## 4. HTTP surface (routes)

### `main` (server-rendered)

| Methods | Path | View |
|---------|------|------|
| GET | `/` | `index` |
| GET | `/view-profile` | `profile` |
| GET | `/user/<username>` | `user` |
| GET/POST | `/edit-profile` | `edit_profile` |
| GET/POST | `/edit-profile/<id>` | `edit_profile_admin` (+ admin) |
| GET/POST | `/my-transactions/` | `trn_maintaining` |
| GET/POST | `/my-transactions/by_selected_date/<y>/<m>/<d>` | `trn_maintaining_by_date` |
| GET | `/my-transactions/change_date` | `trn_maintain_select_date` |
| GET/POST | `/my-transactions/add/<group_goods_id>` | `add_transaction` |
| GET | `/my-transactions/delete/<transaction_id>` | `delete_trn` |
| GET/POST | `/my-transactions/edit/<transaction_id>` | `edit_trn` |
| POST | `/my-transactions/batch_update_dates` | `batch_update_dates` |
| GET | `/settings` | `settings` |
| GET | `/settings/<type_name>` | `settings_select` (**no `@login_required`**) |
| GET/POST | `/settings/<type_name>/edit/<item_id>` | `settings_edit_card` |
| GET/POST | `/settings/<type_name>/add` | `settings_add_card` |
| GET | `/settings/<type_name>/delete/<item_id>` | `settings_delete_card` |
| GET | `/obligations` | stub |
| GET | `/periodical_payments` | returns `None` |

Settings `type_name`: groups / purchases / priorities (shared + user-owned rows).

### `auth` (`/auth`)

Login, logout, register, confirm (+ resend), change-password, password reset (request + token), change-email (request + token), unconfirmed page.  
`@auth.before_app_request` gates unconfirmed users and pings `last_seen`.

### `analytics` (`/analytics`)

| Path | Role |
|------|------|
| `/dashboard/main` | Main dashboard |
| `/dashboard/detailed_charts` | Chart payloads |
| `/dashboard/summary` (+ `/full`) | Summaries |
| `/dashboard/reports` | Report index |
| `/dashboard/reports/<report_type>` | `group_report` / `purchase_report` |
| `/dashboard/reports/<report_type>/excel` | Excel under `files/<user_id>/` |
| `/dashboard/change_date` | Period cookies |

### `transactions` (`/transactions`)

Comments CRUD + batch-delete; list by user; **`by-category` uses nonexistent `Purchase.category_id`** (broken).

### `accounts`

No routes.

---

## 5. Auth & security posture

| Mechanism | Behavior |
|-----------|----------|
| Session | Flask-Login; `login_view = auth.login` |
| Registration | Unconfirmed until email token; must be logged in to confirm |
| RBAC | `@permission_required` / `@admin_required`; admin also if email == `MONEYKEEPER_ADMIN` |
| Password | Werkzeug hashes; change + reset flows |
| API token | Generated/verified on User; **unused by routes** |

**Issues to fix in rebuild (do not copy)**

1. Default `SECRET_KEY` in repo  
2. Comment GET/POST: weak/missing check that parent transaction belongs to caller (IDOR risk)  
3. `settings_select` without login  
4. `/user/<username>` exposes another user’s transactions/comments to any logged-in user  
5. Mutating actions via GET (delete transaction / settings delete) — CSRF-friendly anti-pattern  
6. Broad bare `except:` in models/views  
7. 403 handler reportedly returns 404 status in places  
8. Excel written under writable download dir without strong path isolation story  

---

## 6. Business workflows (money flow)

1. **Catalog setup** — seed globals; user extends groups/purchases/priorities in Settings.  
2. **Day ledger** — calendar cookies → day view → add/edit/delete transaction by `group_goods_id` (form picks purchase). Outcome blocked in form logic if regular balance would go ≤ 0.  
3. **Balances** — regular (`account_id` null) vs account-scoped sums.  
4. **Loans** — create draft + LOANS account → activate (internal purchase) → `pay` / repay via paired internal txs.  
5. **Analytics** — pandas over user queries → Chart.js; parameterized reports + Excel export.  

---

## 7. Tests

| File | Covers | Gaps |
|------|--------|------|
| `test_basics.py` | App boot, TESTING, seed load | No HTTP |
| `test_user_model.py` | Password, tokens, roles, ping, income/cost/balance | No route tests; `to_json` skipped |
| `test_user_accounts.py` | Account/loan create + status transitions | No Fond; limited transfer/pay coverage |
| `test_user_reports.py` | `ReportParameters` / `ReportQuery` / `BaseReport` | No Excel/UI; persisted analytics dead |

**Uncovered HTTP:** auth views, main transaction/settings flows, analytics dashboards, comments API, batch date update.

Seed/tests expect `data/default_data.json` — **absent** in this checkout → local legacy test runs need that file restored from private history if ever re-run.

---

## 8. Dependencies (high level)

- **Web:** Flask 1.1.2, Flask-Login, Flask-Mail, Flask-WTF, Flask-Bootstrap(+4 dual), Flask-Moment  
- **ORM:** Flask-SQLAlchemy 2.5, SQLAlchemy 1.4, Flask-Migrate / Alembic 1.5, mysqlclient  
- **Analytics:** pandas 1.2, numpy 1.20, openpyxl  
- **Other:** Faker, email-validator, pydantic 2.3 (light use), Werkzeug 1.0 / Jinja2 2.11  

Stack is EOL vs Python 3.12 / FastAPI / SQLAlchemy 2 async target in `project-profile.yaml`.

---

## 9. Risks & tech debt (rebuild implications)

| Area | Risk | Rebuild guidance |
|------|------|------------------|
| Coupling | Fat `User` owns analytics + Chart shaping | Query/services in `analytics` / `ledger` modules only |
| Naming | `GroupGoods` / `Purchase` vs category/item | Keep DB semantics; clearer API names (`Category`, `Item`) with mapping ADR |
| Incomplete | Accounts HTTP empty; Fonds stub; obligations / periodical | Ship accounts/loans after ledger; defer fonds & stubs |
| Data | No migrations; seed JSON omitted | Fresh Alembic from day one; recreate seed as fixtures/YAML |
| Security | IDOR / GET deletes / secret fallback | Ownership deps on every resource; CSRF-irrelevant with JWT/session API; secrets via settings |
| Reports | Sync Excel on request | Optional async worker when `workers.kind` ≠ none |
| Labels | Russian type names baked into queries | Canonical codes (`income`/`outcome`/`internal`) + i18n labels |

---

## 10. Suggested FastAPI modules

Aligned with `docs/kit/architecture-layers.md` (`router` / `schemas` / `service` / `repo` / `models` / `deps`):

| Priority | Module | Owns |
|----------|--------|------|
| P0 | `identity` | User, roles/permissions, profile, confirm/reset/email-change |
| P0 | `auth` | Session or JWT; permission deps |
| P0 | `catalog` | Types, groups, purchases, priorities, seed |
| P0 | `ledger` | Transactions, sign rules, regular balance, batch date, ownership |
| P1 | `analytics` | Dashboards / aggregations (read models) |
| P1 | `reports` | Group/purchase reports + export |
| P2 | `accounts` | Account FSM + balances |
| P2 | `loans` | Loan FSM, auto-account/purchase, transfers |
| P2 | `comments` | Transaction comments with parent ownership |
| Later | `fonds` | Only if product still wants them |
| Skip | obligations, periodical payments, commented analytics ORM | Unless product reopens |

**Core (not modules):** settings, async DB, Alembic, problem+json, mail client, logging.

---

## 11. Semantics checklist (acceptance for first increments)

- [ ] Transaction value sign forced by type (income +, outcome −, internal as-is)  
- [ ] Regular balance excludes rows with `account_id` set  
- [ ] Catalog supports global (`author_id` null) and user-owned rows  
- [ ] Purchase soft-disable (`disabled`) respected in add flows  
- [ ] Loan activate creates LOANS account + internal purchase; pay/repay are paired txs  
- [ ] Date window and report limits configurable (not hardcoded forever)  
- [ ] Every read/write scoped to resource owner (or admin)  

---

## 12. Out of scope for port

- Jinja templates, Bootstrap/FontAwesome static, cookie calendar UX as-is  
- Flask-Mail thread email → replace with async/notification adapter  
- Dual Flask-Bootstrap packages  
- Copying `User` analytics methods verbatim  
- Publishing user/project JSON data (intentionally gitignored)

---

## Appendix: file hotspots

| LOC (approx) | Path |
|--------------|------|
| 797 | `app/models/users.py` |
| 463 | `app/utils.py` |
| 440 | `app/main/utils.py` |
| 374 | `app/main/views.py` |
| 363 | `app/models/accounts.py` |
| 311 | `app/analytics/views.py` |

Primary domain truth for rebuild: **models + transaction sign/transfer rules + account/loan FSMs**; views are a migration map of capabilities, not of architecture.
