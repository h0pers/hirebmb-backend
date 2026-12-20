# HireBMB

**A career tracker for developers: log your wins as they happen, then let an AI assistant turn them into a self-review, promotion case or bio.**

[![CI](https://github.com/h0pers/hirebmb-backend/actions/workflows/ci.yml/badge.svg)](https://github.com/h0pers/hirebmb-backend/actions/workflows/ci.yml)

Django REST API, Vue 3 single-page app, Stripe subscriptions and the Anthropic Claude API, shipped as Docker images to a VPS through GitHub Actions.

---

## The problem

By the time a performance review or promotion conversation comes round, most developers have forgotten half of what they did that year. The evidence is scattered across tickets, pull requests, chat threads and memory, so the self-review ends up vague and undersells the work.

## What HireBMB does

1. **Capture as you go.** Log achievements (with supporting documents, links and skill tags) and career events such as roles, projects and education, at the moment they happen. A CV can be imported to seed the history.
2. **See the pattern.** Analytics views (overview, timeline, skills, portfolio) show how your work and skills have grown.
3. **Write it up with AI.** A chat assistant built on Claude reads *your own* recorded achievements and career history and drafts self-reviews, promotion documents and bios from that data, not from generic templates.
4. **Export.** Generate a PDF report of your achievements in the background.

It is a freemium SaaS: plans differ in which features are unlocked and in usage quotas (AI generations, reports, CV imports and so on), billed through Stripe.

## Key features

| Area | What is implemented |
| --- | --- |
| Tracking | `Achievement` (documents, links, tags, status, completion date) and `CareerEvent`; per-user ownership on every query; PostgreSQL full-text search indexes |
| AI assistant | Streaming chat over Server-Sent Events; system prompt built from the user's career data; edit / retry with branching conversation history |
| CV import | Claude tool-use with a strict JSON schema extracts career events and achievements from an uploaded CV, validated with Pydantic before saving |
| Reports | Celery task builds a snapshot and renders a PDF with WeasyPrint; completion is pushed to the client via Redis Pub/Sub and SSE |
| Billing | Stripe Checkout (with one-time trial eligibility), Customer Portal, plan switching with proration preview, cancel / renew |
| Access control | Plans carry Django permissions (feature flags) and per-period quotas; per-user quota overrides for support |
| Auth | JWT (drf-auth-kit on top of simplejwt), Google social login (django-allauth), email verification and password reset |
| Content | Landing and marketing pages managed in Wagtail CMS |

## Architecture

```mermaid
flowchart LR
    subgraph Client
        SPA["Vue 3 SPA (/app/)"]
        Landing["Wagtail pages (/)"]
    end

    subgraph Django["Django (ASGI: Gunicorn + Uvicorn workers)"]
        API["DRF API /api/v1/"]
        WH["Stripe webhook /payments/webhook/"]
    end

    SPA -- "JWT, JSON, SSE" --> API
    Landing --> Django
    API --> PG[(PostgreSQL)]
    API --> Redis[(Redis: cache, broker, Pub/Sub)]
    API -- "streaming chat, CV parsing" --> Claude["Anthropic Claude API"]
    API -- "Checkout, Portal" --> Stripe["Stripe"]
    Stripe -- "signed events" --> WH
    WH --> PG
    Redis --> Celery["Celery worker + beat"]
    Celery --> PG
    Celery -- "report ready" --> Redis
```

Traefik terminates TLS in front of the backend in production. The Vue app is built by Vite and served by Django through django-vite, so the SPA and the API share one origin.

## Engineering decisions worth a look

**Stripe webhooks are idempotent and order-independent.**
Each event's ID is inserted into a `StripeWebhookEvent` table whose primary key *is* the Stripe event ID; a duplicate delivery fails the insert and is acknowledged with `200` without being processed again. Handlers do not trust the event payload: they re-fetch the subscription from Stripe and sync its current state, so out-of-order deliveries cannot leave stale data. Sync uses get-or-initialize and `update_or_create`, inside a transaction. See [`website/apps/payments/views.py`](website/apps/payments/views.py) and [`handlers/stripe_webhook_handler.py`](website/apps/payments/handlers/stripe_webhook_handler.py).

**No duplicate Stripe customers under concurrency.**
`StripeCustomerService.get_or_create_customer()` takes a row lock (`select_for_update`) on the user before creating the Stripe customer.

**Subscriptions drive access through plain Django permissions.**
Syncing a subscription sets the user's `Plan` (or falls back to the default free plan). A plan holds Django `Permission`s, and API views check them with a small `FeaturePermission` class, for example `CanChatWithAI`. Feature gating therefore uses Django's own `has_perm`, and the billing code does not leak into views.

**Quotas are enforced in the database and refunded on failure.**
`QuotaService` counts usage per user, metric and period with a row-locked `UsageCounter`, reads plan limits through a cache, and supports per-user overrides. AI generations are consumed before the call to Claude and refunded if the stream fails. A DRF user-rate throttle (`ai_message`) sits on top as a burst limit.

**AI answers are grounded in the user's data.**
[`ContextService`](website/apps/ai/services/context_service.py) builds the system prompt from the user's career events and most recent achievements (type, status, tags, dates, descriptions), so drafts refer to real work. Chat history is a message tree: editing or retrying a message creates a sibling branch, and a recursive CTE loads a branch and its siblings in one query.

**Async where it matters.**
The app runs under ASGI. Chat and report-status endpoints stream with Server-Sent Events, and the AI service uses the async Anthropic client.

**Settings split by component and environment.**
`django-split-settings` loads components (database, cache, auth, Stripe, AI, Celery, ...) and then one environment file (`development`, `test`, `production`) chosen by `DJANGO_ENV`. Every secret comes from environment variables via django-environ.

**CI/CD.**
[`ci.yml`](.github/workflows/ci.yml) builds the development image and runs the pytest suite with coverage against real PostgreSQL and Redis containers. When CI passes on `master`, [`deploy.yml`](.github/workflows/deploy.yml) builds the production image (including the Vite frontend build) and pushes it to GHCR. It then runs migrations on the VPS and swaps the backend with `docker rollout` for a zero-downtime deploy.

## Tech stack

- **Backend:** Python 3.11, Django 5.2, Django REST Framework, adrf (async views), drf-spectacular, drf-nested-routers, django-filter
- **Auth:** drf-auth-kit (JWT), django-allauth (Google)
- **Data:** PostgreSQL 17, Redis 8 (cache via django-redis and django-cachalot, Celery broker, Pub/Sub)
- **Background jobs:** Celery worker and Celery beat (django-celery-beat)
- **AI:** Anthropic Python SDK (model set by `ANTHROPIC_MODEL`)
- **Payments:** Stripe, django-money
- **Frontend:** Vue 3, Vue Router, Pinia, Tailwind CSS 4, shadcn-vue, Vite (via django-vite)
- **CMS:** Wagtail
- **Other:** WeasyPrint (PDF), django-storages (S3), django-anymail (Postmark), Sentry, PostHog
- **Tooling:** uv, ruff (pre-commit), pytest, pytest-django, factory_boy, coverage
- **Infra:** Docker multi-stage builds, Docker Compose, Traefik, GitHub Actions, GHCR

## Run locally

Requirements: Docker with Compose, and Node.js 22 for the frontend dev server.

```bash
cp example.env .env          # fill in values; Stripe and Anthropic keys are only needed for those features
docker compose -f docker-compose.debug.yml up --build
```

This starts PostgreSQL, Redis, the Django dev server (source mounted for hot reload), a Celery worker, Celery beat and Traefik. The app is served at `http://localhost`. A superuser is created on first start from the `DJANGO_SUPERUSER_*` variables.

In a second terminal, run the Vite dev server so templates can load the frontend with hot module reload:

```bash
cd frontend
npm install
npm run dev
```

Useful URLs in development:

| URL | What |
| --- | --- |
| `/app/` | Vue SPA |
| `/api/docs/` | Swagger UI (only when `DEBUG` is on) |
| `/cms/` | Wagtail admin |
| `/secure-admin-panel/` | Django admin |

## Run tests

The suite has 58 pytest test files, concentrated on payments (Stripe sync, webhooks, quotas), authentication and core. Tests run in Docker against real PostgreSQL and Redis:

```bash
# Build the test image (only needed when dependencies change)
docker build --target development -t backend:test .

# Full suite with coverage (what CI runs)
docker compose -f docker-compose.test.yml run --rm test

# A single file
docker compose -f docker-compose.test.yml run --rm test pytest apps/payments/tests/test_something.py
```

Lint and format with `pre-commit run --all-files` (ruff).

## Deploy

Deploys are automatic: every push to `master` that passes CI is built, pushed to `ghcr.io/h0pers/hirebmb:latest` and rolled out to the VPS by [`deploy.yml`](.github/workflows/deploy.yml). The production stack is [`docker-compose.yml`](docker-compose.yml): PostgreSQL, Redis, backend, Celery worker and Celery beat behind an external Traefik network. To smoke-test the production image locally, run `docker compose up` (it pulls from GHCR and does not build).

<details>
<summary>VPS first-time setup (one-time, manual)</summary>

Register a systemd service so the stack starts on boot. The deploy workflow does not do this.

```bash
REPO_NAME="hirebmb-backend"
DEPLOY_USER="your-deploy-username"   # the user set in VPS_USER GitHub secret
APP_DIR="/home/$DEPLOY_USER/$REPO_NAME"

sudo tee /etc/systemd/system/$REPO_NAME.service <<SERVICE
[Unit]
Description=$REPO_NAME
After=docker.service network-online.target
Requires=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=$APP_DIR
ExecStart=/usr/bin/docker compose up -d
ExecStop=/usr/bin/docker compose down
TimeoutStartSec=300

[Install]
WantedBy=multi-user.target
SERVICE

sudo systemctl daemon-reload
sudo systemctl enable $REPO_NAME.service
```

</details>

<details>
<summary>Per-server runtime configuration</summary>

`GUNICORN_WORKERS` and `GUNICORN_TIMEOUT` depend on the server's CPU and memory, so CI does not deploy them. Set them once in a `docker-compose.override.yml` on the server. Docker Compose merges it automatically and CI never overwrites it.

```yaml
services:
  backend:
    environment:
      - "GUNICORN_WORKERS=4"
      - "GUNICORN_TIMEOUT=60"
```

Use `(2 * CPU cores) + 1` workers as a starting point. Without the file, the defaults are 2 workers and a 60 s timeout.

</details>

## Project structure

```
website/                    Django project (manage.py lives here)
├── website/
│   ├── settings/
│   │   ├── components/     base, database, cache, auth, stripe, ai, celery, ...
│   │   └── environments/   development.py, test.py, production.py
│   ├── urls.py
│   └── api.py              mounts each app's API under /api/
├── apps/
│   ├── core/               base models, health check, SSE helpers, storage
│   ├── authentication/     custom user model, auth adapters
│   ├── tracker/            achievements, career events, analytics, reports, CV import
│   ├── ai/                 Claude client, chat models, context and chat services
│   ├── payments/           plans, quotas, Stripe services and webhook handler
│   └── cms/                Wagtail page models
└── templates/
frontend/                   Vue 3 app: src/app (SPA), src/landing (landing enhancements)
.github/workflows/          ci.yml, deploy.yml
Dockerfile                  multi-stage: development, frontend build, production
docker-compose*.yml         production, debug (local) and test stacks
```

## Author

Built by [Dmytro Hryshchenko](https://github.com/h0pers).
