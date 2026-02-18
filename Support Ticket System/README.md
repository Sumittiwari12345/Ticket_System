# Support Ticket System

Tech Intern Assessment: full-stack support ticket system with LLM-powered category/priority suggestions, Django REST backend, React frontend, and Docker Compose.

## Setup

Prerequisites: Docker and Docker Compose.

1. Clone or unzip the project.
2. (Optional) Create a `.env` file in the project root with your LLM API key:
   env
   LLM_API_KEY=sk-your-openai-key
   
   If omitted, the app still runs; classification uses a rule-based fallback instead of the LLM.
3. Run the entire stack:
   bash
   docker-compose up --build
   
4. Open **http://localhost:3000** for the React app. The API is at **http://localhost:8000/api/**.

No manual DB setup or migrations are required; the backend runs migrations on startup.

## LLM Choice and Configuration

- **Provider:** OpenAI (GPT-4o-mini by default).
- **Why:** Good balance of speed, cost, and reliability; simple API; easy to swap model via `OPENAI_MODEL`.
- **Configuration (environment variables in `docker-compose.yml`):**
  - `LLM_API_KEY` — Your OpenAI API key (required for LLM suggestions).
  - `LLM_PROVIDER` — Set to `openai` (default).
  - `OPENAI_MODEL` — Model name (default: `gpt-4o-mini`).

The classify prompt and fallback logic live in `backend/tickets/classify.py`. If the LLM is unreachable or returns invalid data, the system falls back to a rule-based classifier so ticket submission always works.

## Design Decisions

- **Backend:** Django + DRF + PostgreSQL. Ticket model uses `CheckConstraint` in the DB for category, priority, and status. Stats use DB aggregation only (`Count`, `Min`, `values().annotate()`).
- **Classify flow:** Frontend calls `POST /api/tickets/classify/` (e.g. on debounced description change). Backend calls OpenAI with a strict JSON prompt; on failure or missing key, uses the rule-based fallback.
- **Frontend:** React (Vite). Single App with hooks for tickets, stats, and filters. Form pre-fills category/priority from classify; user can override before submit. List supports search and filters; clicking a ticket opens a modal to change status.
- **Docker:** Postgres has a healthcheck; backend waits for DB and runs migrations then `runserver`; frontend dev server proxies `/api` to the backend. LLM key is passed via env only (not hardcoded).

## API Summary

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST   | `/api/tickets/` | Create ticket (201) |
| GET    | `/api/tickets/` | List tickets; `?category=`, `?priority=`, `?status=`, `?search=` |
| PATCH  | `/api/tickets/<id>/` | Update ticket |
| GET    | `/api/tickets/stats/` | Aggregated stats (total, open, avg/day, breakdowns) |
| POST   | `/api/tickets/classify/` | Body: `{"description": "..."}` → `{"suggested_category": "...", "suggested_priority": "..."}` |

## Project Structure

backend/          # Django + DRF
  config/         # settings, urls
  tickets/        # model, views, serializers, classify (LLM + fallback)
frontend/         # React (Vite)
  src/
    App.jsx       # Form, list, stats, modal
docker-compose.yml

