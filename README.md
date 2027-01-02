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

## Read incident evidence

Load the checkout slowdown scenario, then use the ID returned when you create the incident. Replace `1` with your incident ID.

```bash
curl -fsS http://127.0.0.1:8000/incidents/1/events
```

The response groups source records into `deployment_events`, `latency_metrics`, and `request_logs`, with each group ordered by time and record ID. All records match the saved incident's service. Deployments and logs include the start time and exclude the end time. A latency bucket is returned only when its entire window fits inside the incident window.

An unknown incident ID returns HTTP `404`. An existing incident with no matching evidence returns three empty lists.

## Build an incident timeline

After loading the seed and creating an incident, run the timeline from the shell where `POSTGRES_PASSWORD` is set. Replace `1` with the saved incident ID.

```bash
.venv/bin/python -m backend.timeline 1
```

The command prints a JSON timeline. Deployments are ordered by deployment time and metrics by the end of their measurement window. Each p95 change compares adjacent windows for the same endpoint and cites both metric IDs. In the checkout demo, it reports a 710 ms increase for `/checkout` during the `12:00` to `12:10 UTC` window.

## Rank incident hypotheses

Install the current requirements and set `GOOGLE_API_KEY` or `GEMINI_API_KEY` in the shell where `POSTGRES_PASSWORD` is set. Replace `1` with the saved incident ID.

```bash
.venv/bin/python -m backend.diagnosis 1
```

The command sends the saved incident, its timeline, and logs retrieved by the diagnosis tool to Gemini. It prints ranked hypotheses with evidence IDs from those records. Use the seeded incident to try the command with synthetic data.
