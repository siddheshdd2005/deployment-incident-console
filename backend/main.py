from fastapi import FastAPI

app = FastAPI(title="Deployment Incident Investigation Console")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
