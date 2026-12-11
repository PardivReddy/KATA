# Project rules
Event Ticket Booking System: FastAPI + PostgreSQL backend (backend/), React + Vite + Tailwind frontend (frontend/).

## Workflow (strict TDD)
- Work on ONE behaviour at a time.
- When asked for RED: write only failing tests, run them, report the failure, and STOP. Do not write implementation.
- When asked for GREEN: write the minimum code to pass the tests. No extra features.
- When asked for REFACTOR: improve structure without changing behaviour; tests must stay green.
- Never run git commit. I commit manually.

## Architecture
- Layers: routers (HTTP only) -> services (business rules) -> repositories (DB access).
- Business rules live in services and are unit-testable without HTTP.
- Follow SOLID, use clear names, add short docstrings explaining why, not what.
- Tests use real PostgreSQL via DATABASE_URL, never in-memory fakes for the DB.