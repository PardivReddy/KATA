# Event Ticket Booking System

A full-stack event ticket booking application built for the Incubyte Software Craftsperson Apprentice assessment. The project uses a FastAPI backend and PostgreSQL database. The backend is under active development; the React frontend and administration features are still to be completed.

## Technology

- Python 3.12 and FastAPI
- PostgreSQL 16
- SQLAlchemy with psycopg
- JWT bearer authentication
- pytest and pytest-cov
- GitHub Actions for backend CI
- React, Vite, and Tailwind CSS are planned for the frontend

## Current backend features

- User registration and login with JWT authentication
- Authenticated listing of upcoming events
- Authenticated event search by category, name, venue, date range, and ticket price range
- Authenticated ticket booking that stores a confirmed booking, calculates its total price, and decreases available seats in a database transaction
- Authenticated listing of the current user's bookings
- Cancellation of the current user's booking before the event starts, with seats restored
- Admin-only event creation
- Admin-only event detail updates
- Admin-only event deletion
- Admin-only addition of event seats
- A health endpoint at `GET /health`

New accounts receive the `user` role by default. To grant a local account admin access, register the account first, then run this from the repository root, replacing the email:

```powershell
docker compose exec postgres psql -U ticket -d ticket_booking -c "UPDATE users SET role = 'admin' WHERE email = 'you@example.com';"
```

The frontend is not implemented yet.

## Run locally (Windows PowerShell)

### 1. Start PostgreSQL

Install and start Docker Desktop, then from the repository root run:

```powershell
docker compose up -d postgres
docker compose ps
```

The Compose service creates a local database named `ticket_booking` with user `ticket` and password `ticket` on port `5432`.

### 2. Install backend dependencies

From the repository root:

```powershell
Set-Location .\backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If PowerShell blocks activation, allow it for the current terminal only:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
```

### 3. Configure and run the API

In the same `backend` terminal:

```powershell
$env:DATABASE_URL = "postgresql+psycopg://ticket:ticket@localhost:5432/ticket_booking"
$env:JWT_SECRET_KEY = "replace-this-with-a-long-random-secret"
$env:PYTHONPATH = "."
python -m uvicorn app.main:app --reload
```

The API is available at `http://127.0.0.1:8000`. FastAPI's interactive API documentation is at `http://127.0.0.1:8000/docs`.

## API endpoints implemented

Protected endpoints require `Authorization: Bearer <access_token>` from the login response.

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Health check |
| `POST` | `/api/auth/register` | Register a user |
| `POST` | `/api/auth/login` | Log in and receive a JWT |
| `GET` | `/api/events` | List upcoming events |
| `GET` | `/api/events/search` | Search upcoming events with optional filters |
| `POST` | `/api/events` | Create an event (admin only) |
| `PUT` | `/api/events/{event_id}` | Replace event details (admin only) |
| `DELETE` | `/api/events/{event_id}` | Delete an event (admin only) |
| `POST` | `/api/events/{event_id}/add-seats` | Increase available seats (admin only) |
| `POST` | `/api/events/{event_id}/book` | Book tickets for an event |
| `GET` | `/api/bookings/me` | List the authenticated user's bookings |
| `POST` | `/api/bookings/{booking_id}/cancel` | Cancel an eligible booking |

The event search accepts `category`, `name`, `venue`, `date_from`, `date_to`, `min_price`, and `max_price` query parameters.

## Run backend tests

Start PostgreSQL first. From `backend`:

```powershell
$env:DATABASE_URL = "postgresql+psycopg://ticket:ticket@localhost:5432/ticket_booking"
$env:JWT_SECRET_KEY = "test-jwt-secret-for-event-ticket-kata"
$env:PYTHONPATH = "."
python -m pytest -q
```

To view coverage:

```powershell
python -m pytest --cov=app --cov-report=term-missing
```

## Continuous integration

GitHub Actions runs the backend test suite with coverage on pushes and pull requests. The workflow starts a PostgreSQL 16 service and uses Python 3.12. See `.github/workflows/ci.yml`.

## Test report

Latest full backend run: **28 passed**, **95% coverage** (375 statements, 17 missed), using Python 3.12.10 and PostgreSQL. One non-failing Starlette deprecation warning was reported because its test client currently uses `httpx`.

Command used:

```powershell
python -m pytest --cov=app --cov-report=term-missing
```

## Screenshots

Add screenshots of the completed application here after the frontend is implemented.

## My AI Usage

I used OpenAI Codex during development to work through the assessment in small test-driven steps. I used it to diagnose local setup and test failures, add database-backed tests, implement backend behavior, and review the project workflow. I ran the tests locally and used their results to guide the next change.

Codex helped me move from failing tests to focused implementations and understand issues such as database connectivity, Python imports, and Git path handling. I reviewed the changes and ran the tests myself. I will add the complete, unedited AI chat history required by the assessment to the `prompts/` directory before submission; this README description is not a substitute for those conversation exports.

## Remaining assessment work

- Build the React, Vite, and Tailwind user interface
- Complete and run the full test suite, then record the final report
- Capture screenshots of the finished application
- Add complete AI chat history exports under `prompts/`
