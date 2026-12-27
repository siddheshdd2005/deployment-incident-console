# Deployment Incident Investigation Console

A dashboard in development for investigating slowdowns and error spikes around software deployments. It will help engineers compare deployment events, latency metrics, and request logs to see when a problem began and what the evidence supports.

The first milestone is underway. The FastAPI backend starts locally and exposes a health endpoint.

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
