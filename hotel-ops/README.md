# HotelOps

Original multi-tenant hotel operations SaaS. Not affiliated with FCS1.

PR-01 ships the foundation scaffold: API health, web shell, domain stub, Compose services, and CI.

## Prerequisites

- Node 22+ and pnpm 9+
- Python 3.12+ with `python3-venv`
- Docker optional (Postgres, Redis, MinIO via `docker compose up -d`)

## API (no Docker)

```bash
cd apps/api
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
uvicorn hotelops_api.main:app --app-dir src --host 127.0.0.1 --port 8000
```

Health check: `curl -s http://127.0.0.1:8000/health`

Optional durability (PR-11): set `HOTELOPS_DATA_PATH=./hotelops.db` so the API writes an SQLite snapshot and reloads it on the next start. Unset or `memory` keeps an ephemeral in-memory store (pytest default).

Seed login (PR-02): `supervisor@example.com` / `password` (also `attendant@example.com` / `password`).
Authenticate: `POST /api/security/authenticate` with JSON `{ "email", "password" }`.

PR-03 masters (auth required):
- `GET /api/locations` / `GET /api/locations/tree` / `POST /api/locations`
- `GET /api/room-status` / `PATCH /api/room-status/{code}`
Harbour Tower seeds 220 rooms. Room status has the 9 codes (OC/OD/OI/VC/VD/VI/OO/OS/PU).

## Web (no Docker)

```bash
pnpm install
pnpm --filter @hotelops/web dev
```

Open the printed local URL. The root view shows `HotelOps`. Dev Vite talks to the API on `:8000`.

```bash
pnpm typecheck
pnpm build:web
```

PR-13 FM depth: MO listing (create/start/complete), inventory loan, assets, meter readings, and Courtesy Call screen (jobs with `courtesy_call`).

Later stacked slices (ops suite → parity closeout → GraphQL/FCM → enhancements): home dashboard widgets, duty/incidents (investigate/close), guest/posting/minibar/facility services, inspection checklist, extra report builders, PM calendar/complete, cleaning dashboard, staff directory (add staff) + property settings, CO escalate, mobile jobs board, job start/complete, concierge complete, lost-found claim/close, inventory loan/return, read-only GraphQL (`POST /api/graphql`), and FCM delivery when `FCM_SERVER_KEY` is set (otherwise inbox stub with `delivery_status`).

### Single-port (PR-12)

Build the web app, then run the API — it serves `apps/web/dist` on the same origin:

```bash
pnpm build:web
cd apps/api && source .venv/bin/activate
HOTELOPS_DATA_PATH=./hotelops.db uvicorn hotelops_api.main:app --app-dir src --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/`. Override the dist path with `HOTELOPS_WEB_DIST` if needed.

## Compose (when Docker is available)

```bash
docker compose up -d
```
