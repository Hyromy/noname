# AGENTS.md - Project Guidelines for AI Agents

Guidelines, architectural context, and operational guardrails for AI agents working on the **Noname** fullstack project (internal project, kanban, ticket billing, and collaborator management system).

## Project Overview

- **Backend:** Django 6.1.3 (Python 3.14+), Django Admin, WhiteNoise, `pydantic-settings`, PostgreSQL 19.
- **Frontend:** React 19 + TypeScript 7 + Vite 8 (SPA).
- **Deployment Target:** Low-traffic, resource-constrained VPS via Dokploy (~1 vCPU, 4 GB RAM) with an isolated, unexposed PostgreSQL instance.

## Project Structure

```txt
noname/
├── backend/
│   ├── apps/
│   │   ├── account/    # User contact data (`ContactType`, `UserContact`)
│   │   ├── balance/    # Tickets, concepts, recurring charges & payments
│   │   ├── core/       # Projects, clients, categories, resources & collaborator agreements
│   │   ├── currency/   # Currency definitions & the `money()` precision helper
│   │   └── kanban/     # Boards, sprints, columns, activities & activity history
│   ├── project/        # Settings (`settings.py`, `env.py`, `urls.py`)
│   ├── manage.py
│   └── pyproject.toml  # Python dependencies & Ruff config (`uv`)
├── frontend/
│   ├── src/
│   ├── package.json    # Node dependencies (`pnpm`)
│   ├── tsconfig.json
│   └── vite.config.ts
├── .github/
│   ├── workflows/      # CI: `tests.yml` (dev/PRs) & `docker.yml` (main/tags)
│   └── dependabot.yml  # Dependency updates: uv/pnpm weekly, actions monthly
├── compose.yaml        # Pre-production / local staging environment
└── docs/
    ├── ci/             # CI/CD reference (`README.md`)
    └── db/             # Database reference (`README.md`) & ER diagram (`diagram.drawio`)
```

## Development & Container Commands

### Backend (`backend/`)
- Install dependencies: `uv sync`
- Run dev server (default port `8000`): `uv run python manage.py runserver`
- Make / apply migrations: `uv run python manage.py makemigrations` / `uv run python manage.py migrate`
- Lint & format: `uv run ruff check .` and `uv run ruff format .`
- Tests: `uv run pytest`

### Frontend (`frontend/`)
- Install dependencies: `pnpm install`
- Run dev server (default Vite port `5173`): `pnpm dev`
- Typecheck & lint: `pnpm tsc -b` and `pnpm lint` (`oxlint`)
- Production build: `pnpm build`

### Docker & Compose
- `compose.yaml` is strictly for **pre-production / local integration testing** (`docker compose up -d --build`). It is **not** the production deployment path.
- **Each project ships its own `Dockerfile` and is deployed as its own container image** in Dokploy. `backend/Dockerfile` exists today; the frontend `Dockerfile` is still pending because the frontend is still the Vite template. Do not remove this separation or merge both services into a single image.
- `Dockerfile`s are tailored for **production** and must stay as **lean and minimal as possible**: never install unused packages, dev tools, caches, or copy unnecessary files into production images.
- Never copy a `.env` file into an image; `backend/.dockerignore` excludes it on purpose.

### CI/CD (`.github/workflows/`)
- `tests.yml` — runs on `push` to `dev` and on PRs to `dev`/`main`; also reusable via `workflow_call`. Jobs: `backend` (uv sync, ruff, `manage.py check`, migration drift check, `pytest`) and `frontend` (pnpm install, lint, build).
- `docker.yml` — runs on `push` to `main`, on `v*.*.*` tags, and manually. Calls `tests.yml` first, then builds and pushes `hyromy/noname-backend` to Docker Hub. Tags: `<version>` (from `backend/pyproject.toml` or the git tag), `sha-<short>`, plus `latest` only on `main`.
- **Ruff steps are intentionally non-blocking** (`continue-on-error: true`) while the project is young. Do not "fix" the reported warnings or make those steps blocking unless the user asks.
- **CD is not defined yet.** Deployment is handled by **Dokploy** (auto-deploy on push); there is no deploy workflow and none should be added without an explicit decision.
- Required repository secrets: `DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN`.
- Full reference, including locked design decisions: [`docs/ci/README.md`](docs/ci/README.md).

## Security & Defensive Design Priority

This application handles **third-party sensitive personal data and financial/payment records**. **Defensive design is mandatory** across all layers:

- **Zero Trust & Input Validation:** Never trust client input or assume valid state. Validate all inputs, boundaries, and permissions at both API/Form and ORM (`Model.clean()`) levels.
- **Financial Precision & Integrity:** Never use floating-point types (`float`) for monetary values or exchange rates; always use fixed-point `Decimal` (`DecimalField`) with explicit rounding and non-negative constraints where applicable. Prevent race conditions or double-processing on financial transactions (`transaction.atomic()`, `select_for_update()` when mutating balances/payments).
- **Data Exposure & Least Privilege:** Enforce strict object-level authorization so collaborators/users only access records they own or are explicitly assigned to. Never leak stack traces, internal IDs, or sensitive fields in API responses or logs.
- **Environment Hardening:** `backend/project/env.py` validates environment settings (`SECRET_KEY` must exceed 64 characters when `DEBUG=False`). Never expose PostgreSQL ports publicly in production, and never read, log, or commit `.env` files.

## Database Design & Domain Decisions

1. **Pragmatic & Maintainable Schema:** Designed for low-traffic internal operation. Keep business rules in Python/Django ORM rather than database stored procedures, and leverage Django's built-in auth/permissions and Django Admin before introducing custom abstractions.
2. **Auditability & Referential Protection:** Financial and operational entities must preserve historical accuracy—avoid cascading deletes (`on_delete=models.CASCADE`) on financial records, tickets, or agreements; prefer `PROTECT` or `RESTRICT` so historical balances cannot be silently corrupted.
3. **Domain Invariants (enforced in `Model.clean()` and dedicated helper/service classes):**
   - **Kanban (`apps/kanban`):**
     - Backlog activities belong to a sprint with `col = None` (column assignment happens when moved onto the board).
     - A sprint collaborator must reference a `CollaboratorWork` belonging to the board's project (enforced by the `validate_sprint_collaborators` signal). The agreement lives at project level; the sprint only selects which agreements participate, so a collaborator can take part in a single sprint without being assigned to the whole project.
   - **Balance & Billing (`apps/balance`, `apps/currency`):**
     - Tickets are decoupled from projects (a ticket does not require a linked project to exist).
     - Once an agreement is established, its currency is immutable to prevent accounting discrepancies.
     - Monetary amounts are **strictly positive** (`> 0`) for payments and recurring charges, and **non-negative** (`>= 0`) for subtotals and budgets.
     - Collaborators may hold multiple agreements, but `unique_project_collaborator_role` prevents duplicate `(project, user, work_role_type)` combinations.

## Code Style & Developer Preferences

- **Python / Django:**
  - Follow strict Ruff rules (`88` char line length, `from __future__ import annotations`, explicit type hints).
  - Keep views/endpoints thin; place business logic in `Model.clean()` and focused, single-responsibility helper/service classes.
  - Never edit existing migration files manually; always generate new migrations.
- **TypeScript / React:**
  - Strict TypeScript mode enabled; `any` is strictly forbidden.
  - Prefer standard `function` declarations over arrow functions for React components.
  - This is a client-side Vite SPA—do not introduce React Server Components (RSC) or Next.js-specific patterns.
- **Testing:**
  - When asked to write tests, cover happy paths, validation errors (`ValidationError` from `clean()`), edge cases (boundary amounts, duplicate agreements, partial sprint allocations), and unauthorized access attempts.

## Git Workflow & Agent Safety Guardrails

- **Branching Strategy:** `main` is strictly reserved for **production**. Never work or commit directly on `main` or branches directly tied to `main`. All working branches must be `dev` or branched off `dev` (prefer creating a feature/working branch from `dev` rather than working directly on `dev`).
- **No Automatic Commits:** Never execute `git commit` or `git push` automatically.
- **Versioning:** Bump `version` in `backend/pyproject.toml` (and `frontend/package.json` if it ships) when releasing; the Docker workflow derives the image tag from it. Git tags follow `v<major>.<minor>.<patch>`.
- **Explicit Confirmation Required:** Before making major decisions involving abrupt refactors, altering architectural/database design rules, executing potentially destructive operations (resetting migrations, deleting files, altering schemas), or handling sensitive data (`.env`, secrets, credentials), present a concise summary of the planned operations and wait for explicit user confirmation.

## CI/CD Reference

Consult [`docs/ci/README.md`](docs/ci/README.md) before changing anything under `.github/workflows/`,
`backend/Dockerfile`, `compose.yaml`, or the release/versioning flow. It is the single source of truth
for triggers, required secrets, image tags, and the reasoning behind each decision.

### Branch model

- `main` is **production only**. It receives merges from `dev` once they are clean.
- `dev` integrates work; working branches are cut from `dev`.
- `push` to `dev` and PRs to `dev`/`main` run `tests.yml`.
- `push` to `main` and `v*.*.*` tags run `docker.yml` (tests, then image publish).

### Locked design decisions

Do not change these without explicit user approval:

1. Ruff steps stay **non-blocking** in CI while the project is young.
2. The migration drift check stays **blocking**.
3. `latest` is published **only** from `main`.
4. The image version comes from `backend/pyproject.toml`; git tags follow `v<major>.<minor>.<patch>`.
5. Actions are pinned by major (`@vN`), except `setup-uv` which is pinned by patch.
6. Images are built for `linux/amd64` only.
7. There is **no deploy workflow**; Dokploy owns CD.
8. Each project has its own `Dockerfile` and its own container image.
9. `compose.yaml` is local/pre-production only, never the production path.
10. Lockfiles are committed and CI uses `--locked` / `--frozen-lockfile`.
11. The backend CI job runs with `DEBUG=True` (SQLite, no secrets required).
12. Migrations are excluded from Ruff via `extend-exclude`.
13. Dependabot: `uv` and `pnpm` weekly, `github-actions` monthly.
14. The `uv` binary in `backend/Dockerfile` is unpinned (`ghcr.io/astral-sh/uv:latest`); the lockfile pins dependencies.

### Required secrets

`DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN` (a Docker Hub access token, not the password).

## Database Reference

Consult [`docs/db/README.md`](docs/db/README.md) before changing models, migrations, or domain rules.
It is the single source of truth for tables, fields, constraints, `on_delete` policy, and the business
rules enforced in `Model.clean()` / `save()` / signals. The ER diagram lives in
[`docs/db/diagram.drawio`](docs/db/diagram.drawio).

Key points to keep in mind:

- **`models.py` wins.** If the docs and the code disagree, the code is right; update the docs in the
  same PR that changes the schema.
- **`PROTECT` everywhere** except `UserContact.user` (`CASCADE`). Never cascade-delete financial or
  operational records.
- **Money is `Decimal`**, never `float`, via the `money()` helper in `apps/currency/models.py`.
- **`Activity.col = NULL` means backlog**; the sprint is always required.
- **`Activity.number` is unique per board**, not per sprint, and is assigned atomically through
  `Board.last_number` (gaps after deletions are intentional).
- **M2M through tables** carry their own `id` PK plus a `unique_together` on the FK pair.

## Key Reference Files

- `backend/pyproject.toml`
- `backend/project/settings.py`
- `backend/project/env.py`
- `frontend/package.json`
- `frontend/tsconfig.json`
- `compose.yaml`
- `.github/workflows/tests.yml`
- `.github/workflows/docker.yml`
- `.github/dependabot.yml`
- `docs/ci/README.md`
- `docs/db/README.md`
- `docs/db/diagram.drawio`

---

_This file should be updated as the project evolves_
