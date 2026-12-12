# SecondBowl — A fuller bowl. A kinder world.

SecondBowl is a Kerala-first animal-shelter food-support platform. Supporters choose verified shelters and purchase suitable food from verified kitchens. Kitchens fulfil orders; shelters confirm receipt; supporters can see the recorded impact.

**This repository is under active development and is not production-ready.** Read `STATUS.md`, `AGENTS.md`, `docs/deployment.md` and `docs/production-readiness.md` before changing or deploying it.

Internal package and database identifiers may still use `paws` for migration and compatibility reasons. The public product name is SecondBowl.

## Architecture

- Frontend: Next.js, React and TypeScript (`web/`).
- Backend: Python, Django and Django REST Framework (`api/`).
- Database: PostgreSQL in deployment; SQLite is supported for local development.
- Media: local development storage or an S3-compatible production bucket with separate public/private prefixes.
- Background jobs: Django management command/worker.

The backend is a modular monolith. Do not introduce microservices or infrastructure without a concrete requirement.

## Local development

With Docker:

```sh
cp .env.example .env
docker compose up --build
docker compose exec api python manage.py seed_demo
```

Without Docker:

```sh
cd api
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

In another terminal:

```sh
cd web
npm install
npm run dev
```

Demo users and sample listings are development data, not real shelters, providers, veterinary approvals or live payment transactions. Demo orders are disabled in production.

## Engineering rules

- Modular monolith: Django + DRF and Next.js + TypeScript.
- Enforce authorization and business rules in the backend.
- Never store card details.
- Only human-reviewed food approved under currently signed-off criteria can be ordered as real food.
- Demo records must never become real approved listings.
- Orders change state through the order state machine.
- Delivery, shelter receipt and feeding report remain separate facts.
- Never invent provider integrations, partners or operational metrics.

## Useful documents

- `AGENTS.md` — coding and product constraints.
- `STATUS.md` — current snapshot status.
- `docs/deployment.md` — services, production configuration and backup/restore.
- `docs/production-readiness.md` — outstanding release requirements.
- `docs/runbook.md` — operational guidance.
- `docs/security-and-privacy.md` — privacy/security notes.
- `docs/characters.md` — approved brand character assets.
