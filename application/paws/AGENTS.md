# SecondBowl (formerly Paws)
# AGENTS.md
Product: dog-shelter food rescue platform (Kerala pilot). See docs/ for PRD and ADRs.
Rules
- Modular monolith: Django + DRF + PostgreSQL; Next.js + TypeScript frontend.
- Enforce permissions on the backend. Never store card data.
- Orders change state only through api/orders/state_machine.py; every change appends an event.
- Food reaches orders only when suitability is APPROVED by a human reviewer. No LLM approval.
- Delivered, shelter-received and feeding-reported are three separate facts.
- Never present mock providers as real. No invented integrations or metrics.
- Before finishing a slice: run tests, check logs, update docs.
