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
