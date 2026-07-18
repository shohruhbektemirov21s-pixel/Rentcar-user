# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

RentCar — car-rental marketplace monorepo for Uzbekistan: `backend/` (Django 5 + DRF + Channels + Celery, PostgreSQL 16 + PostGIS) and `mobile/` (Expo / React Native, TypeScript). Code comments, docstrings, commit messages, and all user-facing text are in **Uzbek**. Full product/architecture spec lives in `README.md`; milestone contracts in `docs/M4-M5-M6-CONTRACT.md` and `docs/M7-CONTRACT.md`.

**`mobile/CLAUDE.md` is the authoritative guide for all mobile/UI work** (design tokens, component conventions, Figma mapping) — read it before touching `mobile/`.

## Commands

```bash
# Infra (PostGIS + Redis + MinIO) — backend/mobile run on the host by default
docker compose up -d
# Full stack in containers (API + celery worker + celery beat):
docker compose --profile app up -d --build

# Backend (from backend/, venv with requirements-dev.txt)
python manage.py migrate
python manage.py runserver
# Periodic tasks (payment reconcile, 24h auto-cancel) run ONLY when both of
# these are up (with CELERY_TASK_ALWAYS_EAGER=0):
celery -A config worker -l info
celery -A config beat -l info
pytest                                   # all tests (pytest.ini sets config.settings.test)
pytest apps/bookings/tests.py -k test_name   # single test
ruff check .                             # lint (CI-enforced)
python manage.py makemigrations --check --dry-run   # CI fails on missing migrations

# Mobile (from mobile/)
npm run typecheck    # tsc --noEmit — must be 0 errors
npm run lint
npm test             # jest
npx expo start       # dev server (Expo Go)
```

CI (`.github/workflows/ci.yml`) runs ruff + migrations-check + pytest against a PostGIS service container; GeoDjango needs GDAL installed on the host to run tests locally.

Settings have no defaults for `SECRET_KEY`/`DATABASE_URL` — export them (see `backend/.env.example`) before running manage.py or pytest.

**Local pytest recipe (this machine):** host PostgreSQL occupies port 5432 and `DOCKER_HOST` points to a dead podman socket, so:

```bash
unset DOCKER_HOST
docker run -d --name rentcar-test-pg -e POSTGRES_DB=rentcar -e POSTGRES_USER=rentcar \
  -e POSTGRES_PASSWORD=rentcar -p 5433:5432 postgis/postgis:16-3.4   # once
SECRET_KEY=test-secret DATABASE_URL=postgres://rentcar:rentcar@localhost:5433/rentcar pytest
```

## Backend architecture

- **Settings split:** `config/settings/{base,dev,prod,test}.py`; `DJANGO_SETTINGS_MODULE=config.settings.test` for pytest. `config/celery.py` for background tasks, `config/asgi.py` routes WebSockets (Channels).
- **Service layer:** business logic lives in each app's `services.py` (e.g. `apps/bookings/services.py`, `apps/disputes/services.py`, `apps/kyc/services.py`), not in views/serializers. State transitions use `select_for_update` + `transaction.atomic` — follow that pattern for anything touching Booking/Payment state.
- **Provider pattern for external services:** SMS (`apps/notifications/sms/`), push (`apps/notifications/push/`), KYC/MyID (`apps/kyc/providers/`), payments (`apps/payments/providers/`) each have a `fake.py` implementation selected via settings. Real Payme/MyID contracts are still pending, so fakes are the only working providers. Root `conftest.py` auto-resets all fake outboxes/flags per test.
- **Domain flow (the heart of the project):** Booking state machine `pending → confirmed → active → returned → completed/cancelled`, with the deposit lifecycle on Payment: `held → released` (no damage) or `captured` (incident/fine), disputed captures go to `apps/disputes` for admin resolve. Payouts to owners carry a 15% platform commission. Money is `Decimal` end-to-end; DRF serializes it as strings.
- **Auth:** phone + SMS OTP → JWT (simplejwt). Chat WebSocket authenticates via JWT query param (`JWTAuthMiddleware` in `apps/chat`).
- **Apps:** `accounts`, `kyc`, `cars` (PostGIS geo-search), `bookings`, `payments`, `incidents`, `disputes`, `chat`, `reviews`, `notifications`, `common`.

## Mobile architecture (details in mobile/CLAUDE.md)

- Path alias `@/*` → `src/*` (tsconfig + babel + jest all mirror it).
- Layering: screens in `src/screens/<feature>/`, react-query hooks in `src/features/<feature>/queries.ts`, HTTP in `src/api/` (axios client with single-flight 401→refresh), client state in zustand (`src/store/authStore.ts`), tokens/i18n/formatting in `src/lib/`.
- Styling: `StyleSheet.create` + `src/lib/theme.ts` tokens only; dark theme only; no icon libs (emoji glyphs); all strings via `src/lib/i18n.ts`; money formatted with `formatSom()` — never `parseFloat`.

## Conventions

- Ruff: line length 100, py312, isort with first-party `apps`/`config`; migrations excluded.
- Tests colocate as `tests.py` per Django app; mobile tests in `src/lib/__tests__/`.
- Maps currently use `react-native-maps` (works in Expo Go); Yandex MapKit is deferred to a dev-client build. Push notifications need `expo-dev-client` + EAS projectId to actually receive tokens.
