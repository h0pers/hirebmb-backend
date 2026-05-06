# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**hirebmb** - a career achievement tracker for developers. Users log wins, track skills, and generate evidence for performance reviews. Backend is Django REST API + Stripe payments. Frontend is Vue 3 + Tailwind + shadcn-vue served through Django via django-vite.

---

## Commands

All Python commands run from `website/` (where `manage.py` lives). All frontend commands run from `frontend/`.

### Backend

```bash
# Run dev server (requires Postgres + Redis running via docker-compose)
cd website && python manage.py runserver

# Run all tests (spins up Postgres + Redis containers automatically)
cd website && pytest

# Run a single test file
cd website && pytest apps/payments/tests/test_something.py

# Run tests with coverage
cd website && sh pytest.sh

# Lint (auto-fix)
ruff check --fix website/

# Migrations
cd website && python manage.py makemigrations
cd website && python manage.py migrate

# Install/update Python dependencies
uv sync
uv add <package>
```

### Frontend

```bash
cd frontend

# Dev server (required alongside Django for HMR in development)
npm run dev

# Production build → outputs to website/static/dist/
npm run build

# Add a shadcn-vue component
npx shadcn-vue@latest add <component>
```

### Docker

```bash
# Start infrastructure (Postgres, Redis, Traefik, nginx, backend)
docker compose up

# Start only infrastructure dependencies for local dev
docker compose up postgres redis
```

---

## Architecture

### Django project layout

```
website/
  manage.py
  website/          ← Django config package
    settings/
      __init__.py   ← loads components + environment via django-split-settings
      components/   ← base, database, cache, auth, stripe, vite, etc.
      environments/ ← development.py, production.py, test.py
    urls.py
    api.py          ← mounts tracker + payments API under /api/
  apps/
    core/           ← base models (TimestampModel, DescriptiveModel), landing views, SPA shell
    authentication/ ← custom user model
    tracker/        ← achievements, career events, analytics
    payments/       ← Stripe integration
  frontend/         ← Vue 3 app (see Frontend section)
  static/           ← static files; dist/ is gitignored (built by Vite)
  templates/        ← Django global templates
```

### Settings system

Settings are split via `django-split-settings`. Components in `settings/components/` are always loaded; the active environment file (`DJANGO_ENV` env var, default `development`) is loaded last and can override anything. `DEBUG` is only set in environment files, so components that depend on it (e.g. `DJANGO_VITE["default"]["dev_mode"]`) must set it in each environment file.

### URL structure

| Prefix | App |
|--------|-----|
| `/` | Landing page (Django template) |
| `/app/` and `/app/<path>` | SPA shell → Vue Router takes over |
| `/api/v1/` | REST API (tracker + payments) |
| `/api/v1/auth/` | drf-auth-kit (JWT) |
| `/payments/webhook/` | Stripe webhook (no auth) |
| `/admin/` | Django admin |
| `/api/docs/` | Swagger UI (drf-spectacular) |

### Authentication

JWT via `drf-auth-kit` (built on `djangorestframework-simplejwt`). Social auth via `django-allauth`. Custom user model in `apps.authentication`.

### Tracker app

Core models: `Achievement` (with `AchievementDocument`, `AchievementLink`), `CareerEvent`. Both extend abstract base classes from `apps.core.models`:
- `TimestampModel` — adds `created_at`, `updated_at`
- `DescriptiveModel` — adds `name`, `description` (plain text), `description_html` (CKEditor5), full-text search GIN indexes

Ownership filtering: all ViewSets filter by `request.user` — users only see their own data.

### Payments app

Stripe integration built around four service classes in `apps/payments/services/stripe/`:
- `StripeCustomerService` — `get_or_create_customer()` uses `select_for_update` on the user row to prevent duplicate Stripe customer creation under concurrent requests
- `StripeCheckoutService` — creates Stripe Checkout sessions; returns `checkout_url`
- `StripeCustomerPortalService` — creates Stripe Customer Portal sessions
- `StripeSubscriptionService` — idempotent `subscribe()` (get-or-initialize pattern), `sync_subscription()`, `switch_subscription()`, `cancel_subscription()`, `renew_subscription()`

**Key Stripe SDK gotcha**: `StripeObject` inherits from `dict`. Use `stripe_subscription["items"]` (bracket access) to get the `ListObject`, not `.items` (which returns `dict.items()`). Period fields (`current_period_start`/`current_period_end`) come from the first subscription item, not the top-level subscription object.

Webhook handling: `WebhookError` always returns HTTP 200 — Stripe retries non-2xx for 3 days, so business logic errors should return 200 and log. `StripeWebhookHandler` dispatches by `event.type` to specific handler methods.

Subscription → Django Group sync: `sync_user_groups_for_subscription()` adds/removes the user from Django Groups linked to the subscription's prices. This is the access-control mechanism.

### Frontend (Vue 3)

Two Vite entry points:
- `src/landing/main.js` — progressive enhancement for Django-rendered landing pages
- `src/app/main.js` — full SPA (Vue Router + Pinia), mounted at `/app/`

`base: '/static/dist/'` in `vite.config.js`. In development, `npm run dev` must be running alongside Django — templates reference `http://localhost:5173/static/dist/...`. In production, run `npm run build` first.

django-vite setting `static_url_prefix: "dist"` maps manifest asset paths (e.g. `assets/app-xxx.js`) to Django's static URL (`/static/dist/assets/app-xxx.js`).

shadcn-vue components live in `src/components/ui/`. Add new ones with `npx shadcn-vue@latest add <name>`.

### OpenAPI schema

Schema decorators for all ViewSets and APIViews live in `apps/<app>/api/v1/schema.py` and are applied with `extend_schema_view` / `extend_schema`. The schema is served at `/api/docs/`.
