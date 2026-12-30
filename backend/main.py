import os
from contextlib import asynccontextmanager

from fastapi import FastAPI

from backend.db import create_db_engine
from backend.incidents import router as incidents_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    engine = create_db_engine() if os.environ.get("POSTGRES_PASSWORD") else None
    app.state.db_engine = engine
    try:
        yield
    finally:
        if engine is not None:
            engine.dispose()


app = FastAPI(title="Deployment Incident Investigation Console", lifespan=lifespan)
app.include_router(incidents_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
