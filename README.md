# Ticketta — Event Ticket Booking System

Ticketta is a full-stack event ticket booking application built for the Incubyte Software Craftsperson Apprentice assessment. Users can discover upcoming events, reserve tickets, and manage their bookings. Administrators can maintain event listings and seat availability.

## Features

### Attendees

- Register with an email and password, sign in, and receive a JWT-backed session.
- Sign in with Google using a server-verified Google identity token.
- Browse upcoming events and search by name, venue, category, date range, and ticket price.
- Book one or more tickets, view personal bookings, and cancel eligible bookings before an event starts.

### Administrators

- Create, update, and delete events.
- Add seats to existing events.
- Use server-side role checks for every administrative API action.

### Booking integrity

- Store the ticket quantity, price total at the time of booking, booking time, and booking status.
- Validate ticket quantities and seat availability before accepting a booking.
- Update a booking and the event's available seats in the same database transaction.
- Restore seats when an eligible booking is cancelled.

## Technology

| Area | Technologies |
| --- | --- |
| Frontend | React, Vite, Tailwind CSS |
| API | Python 3.12, FastAPI |
| Data | PostgreSQL 16, SQLAlchemy Core, psycopg |
| Authentication | JWT bearer tokens, Google ID token verification |
| Quality | pytest, pytest-cov, Vitest, Oxlint |
| CI | GitHub Actions with PostgreSQL service |

## Architecture

The backend keeps the HTTP layer, application behavior, and persistence separate:

```text
React UI
  └── Vite development server and API proxy
        └── FastAPI routers
              └── Application services
                    └── SQLAlchemy repositories
                          └── PostgreSQL
```

- `backend/app/routers/` validates HTTP requests and maps domain failures to responses.
- `backend/app/services/` coordinates authentication, event, and booking use cases.
- `backend/app/repositories/` owns database queries and transaction boundaries.
- `backend/app/domain/errors.py` defines business errors independently from HTTP and database exceptions.
- `frontend/src/components/` contains the account, event, booking, and administration interfaces.

The booking and cancellation repositories keep inventory and booking status changes atomic. This prevents a partial update from leaving ticket counts inconsistent with booking records.

## Requirements

- Git
- Docker Desktop with Docker Compose
- Python 3.12
- Node.js and npm
- A Google OAuth Web client ID if you want to use Google sign-in

## Run locally (Windows PowerShell)

Run the database, API, and frontend in separate terminals.

### 1. Start PostgreSQL

From the repository root:

```powershell
docker compose up -d postgres
docker compose ps
```

The Compose service creates a local database named `ticket_booking`, with the development user `ticket` and password `ticket`, on port `5432`.

### 2. Set up and start the API

In a second terminal:

```powershell
Set-Location .\backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If PowerShell blocks virtual environment activation, allow scripts in the current terminal and activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
```

Configure the local API environment and start FastAPI:

```powershell
$env:DATABASE_URL = "postgresql+psycopg://ticket:ticket@localhost:5432/ticket_booking"
$env:JWT_SECRET_KEY = "replace-with-a-long-random-development-secret"
$env:PYTHONPATH = "."
# Optional: set this to your Google OAuth Web client ID to enable Google sign-in.
$env:GOOGLE_CLIENT_ID = "your-client-id.apps.googleusercontent.com"
python -m uvicorn app.main:app --reload
```

The API runs at `http://127.0.0.1:8000`. Interactive API documentation is available at `http://127.0.0.1:8000/docs`, and the health check is at `http://127.0.0.1:8000/health`.

### 3. Set up and start the frontend

In a third terminal:

```powershell
Set-Location .\frontend
npm install
Copy-Item .env.example .env.local
```

To enable Google sign-in, open `.env.local` and set `VITE_GOOGLE_CLIENT_ID` to the same Web client ID used by the API. Add both `http://localhost:5173` and `http://127.0.0.1:5173` as authorized JavaScript origins for that client in Google Cloud Console. If the OAuth consent screen is in testing mode, add your account as a test user.

Start Vite:

```powershell
npm run dev
```

Open the local URL printed by Vite, usually `http://localhost:5173`. The Vite development server proxies `/api` and `/health` requests to the local API on port `8000`.

### Optional: add demo events

With PostgreSQL running, use another backend terminal to seed sample events:

```powershell
Set-Location .\backend
$env:DATABASE_URL = "postgresql+psycopg://ticket:ticket@localhost:5432/ticket_booking"
.\.venv\Scripts\python.exe .\scripts\seed_demo_events.py
```

The seeder can be rerun safely: it skips demo event codes that already exist. New accounts receive the `user` role. To grant a local account admin access, register it first and then run this from the repository root, replacing the email address:

```powershell
docker compose exec postgres psql -U ticket -d ticket_booking -c "UPDATE users SET role = 'admin' WHERE email = 'you@example.com';"
```

## API reference

Protected endpoints require `Authorization: Bearer <access_token>` using the token returned at sign-in.

| Method | Endpoint | Purpose | Access |
| --- | --- | --- | --- |
| `GET` | `/health` | API health check | Public |
| `POST` | `/api/auth/register` | Create an account | Public |
| `POST` | `/api/auth/login` | Sign in with email and password | Public |
| `POST` | `/api/auth/google` | Verify a Google credential and sign in | Public |
| `GET` | `/api/auth/me` | Read the current user's profile and role | Authenticated |
| `GET` | `/api/events` | List upcoming events | Authenticated |
| `GET` | `/api/events/search` | Search upcoming events | Authenticated |
| `POST` | `/api/events` | Create an event | Admin |
| `PUT` | `/api/events/{event_id}` | Update an event | Admin |
| `DELETE` | `/api/events/{event_id}` | Delete an event | Admin |
| `POST` | `/api/events/{event_id}/add-seats` | Add event seats | Admin |
| `POST` | `/api/events/{event_id}/book` | Book tickets | Authenticated |
| `GET` | `/api/bookings/me` | List the current user's bookings | Authenticated |
| `POST` | `/api/bookings/{booking_id}/cancel` | Cancel an eligible booking | Booking owner |

The event search endpoint accepts optional `category`, `name`, `venue`, `date_from`, `date_to`, `min_price`, and `max_price` query parameters.

## Tests and quality checks

### Backend

Start PostgreSQL, then run these commands from `backend`:

```powershell
$env:DATABASE_URL = "postgresql+psycopg://ticket:ticket@localhost:5432/ticket_booking"
$env:JWT_SECRET_KEY = "test-jwt-secret-for-event-ticket-kata"
$env:PYTHONPATH = "."
python -m pytest --cov=app --cov-report=term-missing
```

### Frontend

Run from `frontend`:

```powershell
npm test
npm run lint
npm run build
```

GitHub Actions runs the backend suite on pushes and pull requests, using PostgreSQL 16 and Python 3.12. The workflow is defined in `.github/workflows/ci.yml`.

### Latest local verification

- Frontend: 7 tests passed; build and lint passed.
- Backend: the latest attempt reported 12 passed and 37 failed because `DATABASE_URL` was missing. Docker Compose could not connect to Docker Desktop in that environment, so the full PostgreSQL-backed suite remains to be rerun with Docker available.

## Screenshots

Application screenshots belong in `screenshots/`. Add current screenshots of the main event, booking, and account flows before the final submission.

## My AI Usage

### AI tools used

I used OpenAI Codex in the Codex desktop app during this assessment. The `prompts/` directory contains the recorded project sessions. Email addresses, credentials, and local paths were redacted where allowed by the assessment instructions.

### How I used them

I used Codex to help interpret the requirements, scaffold the project, plan and implement API and frontend behavior, write focused tests, investigate failures, and review changes to authentication, event search, booking, and administration. I ran the available tests and frontend checks and used their results to guide the work.

### Reflection

Codex helped me explore implementation options and diagnose issues more quickly. I reviewed its suggestions against the repository structure and test results, and corrected instructions that did not fit the local setup. I remain responsible for understanding and explaining the design decisions, code, and AI contributions during review or interview.

