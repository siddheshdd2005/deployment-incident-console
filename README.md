# Deployment Incident Investigation Console

A dashboard in development for investigating slowdowns and error spikes around software deployments. It will help engineers compare deployment events, latency metrics, and request logs to see when a problem began and what the evidence supports.

The FastAPI backend starts locally and exposes a health endpoint. The PostgreSQL seed loads a synthetic checkout slowdown for local investigation.

## Run the API locally

From the repository root, create a virtual environment, install the dependencies, and start the API.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn backend.main:app
```

From another terminal, run `curl -i http://127.0.0.1:8000/health`. The response should be HTTP `200` with `{"status":"ok"}`.

## Run PostgreSQL locally

With Docker running and the Python dependencies installed, set a local database password and start PostgreSQL from the repository root.

```bash
export POSTGRES_PASSWORD='replace-with-a-local-password'
docker compose up -d --wait db
.venv/bin/python -m backend.db
```

The connection check should print `Connected to PostgreSQL database incidents`. The database listens on `127.0.0.1:55432` and stores data in a named Docker volume. Use the same password when reusing the volume.

## Load the checkout slowdown scenario

With PostgreSQL running, seed the database from the repository root.

```bash
docker compose exec -T db psql -X -v ON_ERROR_STOP=1 --single-transaction \
  -U incident -d incidents -f - < backend/seed.sql
```

The seed loads a deployment at `2026-01-15 12:00 UTC` for `checkout-api`, alongside latency windows and request logs from `11:50` to `12:10 UTC`. Checkout slows after the deployment, and `/cart` stays stable. Run the same command again to restore the demo records without creating duplicates.

## Create and list incidents

From the shell where `POSTGRES_PASSWORD` is set, initialize the incident table and start the API. You can rerun the initialization with an existing database.

```bash
.venv/bin/python -m backend.incidents
.venv/bin/python -m uvicorn backend.main:app
```

From another terminal, create an incident covering the checkout demo window and list the saved incidents.

```bash
curl -fsS http://127.0.0.1:8000/incidents \
  -H 'Content-Type: application/json' \
  -d '{"service":"checkout-api","window_start":"2026-01-15T11:50:00Z","window_end":"2026-01-15T12:10:00Z"}'
curl -fsS http://127.0.0.1:8000/incidents
```

The create request returns HTTP `201` and the saved incident ID. Both timestamps require a time zone, and the end must be later than the start.
