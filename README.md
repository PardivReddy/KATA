# Event Ticket Booking System

A full-stack event ticket booking application built for the Incubyte Software Craftsperson Apprentice assessment. The backend uses FastAPI and PostgreSQL; the React frontend supports account access, event discovery, search, booking, booking history, and cancellation.

## Technology

- Python 3.12 and FastAPI
- PostgreSQL 16
- SQLAlchemy with psycopg
- JWT bearer authentication
- pytest and pytest-cov
- GitHub Actions for backend CI
- React, Vite, and Tailwind CSS for the frontend

## Current backend features

- User registration and login with JWT authentication
- Google sign-in with server-verified Google ID tokens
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

The frontend is in `frontend/`. It uses the Vite development server, which proxies API calls to the local FastAPI server.
Accounts with the `admin` role see a **Manage events** page for creating, editing, and deleting upcoming events and adding seats. The backend checks the role again for every admin API action.

To add a few future demo events to a local database, run this from a second PowerShell terminal:

```powershell
Set-Location D:\kata\backend
$env:DATABASE_URL = "postgresql+psycopg://ticket:ticket@localhost:5432/ticket_booking"
.\.venv\Scripts\python.exe .\scripts\seed_demo_events.py
```

The seeder is safe to rerun: it skips demo event codes that already exist and leaves other events unchanged. New accounts have the `user` role; the seeder creates event data but does not grant admin permissions.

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

### 4. Run the frontend

In a separate PowerShell terminal:

```powershell
Set-Location D:\kata\frontend
npm install
npm run dev
```

Open the URL printed by Vite, usually `http://127.0.0.1:5173`.

### 5. Configure Google sign-in

Create a Web application OAuth client in Google Cloud Console. Add these authorized JavaScript origins:

- `http://127.0.0.1:5173`
- `http://localhost:5173`

Use the same client ID in both terminals. In `frontend`, create a `.env` file with:

```text
VITE_GOOGLE_CLIENT_ID=your-client-id.apps.googleusercontent.com
```

In the backend terminal, set:

```powershell
$env:GOOGLE_CLIENT_ID = "your-client-id.apps.googleusercontent.com"
```

Restart Vite and FastAPI after setting the values. The client ID is public configuration; the backend verifies each Google credential before issuing the app's JWT. No client secret is used by this flow. For a Google OAuth consent screen in testing mode, add your Google account as a test user.

## API endpoints implemented

Protected endpoints require `Authorization: Bearer <access_token>` from the login response.

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Health check |
| `POST` | `/api/auth/register` | Register a user |
| `POST` | `/api/auth/login` | Log in and receive a JWT |
| `POST` | `/api/auth/google` | Verify a Google identity token and receive an app JWT |
| `GET` | `/api/auth/me` | Return the authenticated user's role for admin navigation |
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

Latest full backend run: **30 passed**, **88% coverage** (446 statements, 52 missed), using Python 3.12.10 and PostgreSQL. One non-failing Starlette deprecation warning was reported: `starlette.testclient` currently uses `httpx`, and Starlette recommends `httpx2`.

Command used:

```powershell
python -m pytest --cov=app --cov-report=term-missing
```

Frontend verification: **2 Vitest tests passed**; `npm run build` and `npm run lint` also passed.

## Screenshots

Add screenshots of the completed application here before submission.

## My AI Usage

I used OpenAI Codex during development to work through the assessment in small test-driven steps. I used it to diagnose local setup and test failures, add database-backed tests, implement backend behavior, and review the project workflow. I ran the tests locally and used their results to guide the next change.

Codex helped me move from failing tests to focused implementations and understand issues such as database connectivity, Python imports, and Git path handling. I reviewed the changes and ran the tests myself. Original Codex JSONL session logs for the event ticket booking implementation, scaffolding, and its review are included in `prompts/`. Email, credentials, and local paths were redacted as permitted by the assessment instructions.

## Remaining assessment work

- Add backend tests for Google sign-in, admin role access, and uncovered error paths
- Capture screenshots of the finished application
