# SecondBowl — Complete Project Bundle

**Product:** SecondBowl — *A fuller bowl. A kinder world.*

This bundle brings together the latest available application source snapshot and the completed UI/brand prototype materials.

## Start here

1. Read `PROJECT_STATUS_AND_REMAINING_WORK.md` for what is in the bundle, what is implemented in source, what has not been verified, and what remains.
2. Read `application/paws/README.md` and `application/paws/STATUS.md` before running or changing the application.
3. Read `application/paws/AGENTS.md` for product and engineering constraints.
4. Open `design-and-prototype/prototype/index.html` to view the 10-screen standalone UI prototype.
5. The implemented design system is documented in `design-and-prototype/docs/DESIGN_SYSTEM_IMPLEMENTED.md`.

## Bundle structure

```text
SecondBowl-Complete-Project/
├── application/
│   └── paws/                    # Latest recovered app source snapshot
│       ├── api/                 # Django + Django REST Framework backend
│       ├── web/                 # Next.js + React + TypeScript frontend
│       ├── docker-compose.yml
│       ├── .env.example
│       ├── AGENTS.md
│       ├── STATUS.md
│       └── docs/
├── design-and-prototype/
│   ├── prototype/               # 10 linked standalone HTML screens
│   ├── original-ui-export/      # Preserved original UI export
│   ├── brand/                   # Brand and app-icon reference boards
│   └── docs/                    # Design notes, implemented design system and UI package docs
├── project-docs/
│   └── SOURCE_PROVENANCE.md
├── PROJECT_STATUS_AND_REMAINING_WORK.md
└── README.md
```

## Run the application locally

The actual application source lives under `application/paws/`:

```bash
cd application/paws
cp .env.example .env
# Review and set local development values in .env.
docker compose up --build
```

The repository README describes seeding development data:

```bash
docker compose exec api python manage.py seed_demo
```

This starts a development setup only. Demo shelters, users, kitchens, listings and test-payment flows are not real operational entities or transactions. Do not use demo values in production.

## View the standalone UI prototype

```bash
cd design-and-prototype
python3 -m http.server 8000
```

Open `http://localhost:8000/prototype/`.

The standalone prototype is a design reference, not an integrated production frontend. The real Next.js frontend is in `application/paws/web/`.

## Important status

**Not production-ready.** The code snapshot's own `STATUS.md` explicitly records that tests, builds, type checks, browser journeys, Docker startup and restore drills were not run for that source-correction pass. This bundle does not claim those checks passed. External production gates also remain, including qualified food-suitability approval, live payment-provider integration, real email delivery, production infrastructure/security configuration, legal review and backup restoration validation.
