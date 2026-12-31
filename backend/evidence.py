from datetime import datetime

from pydantic import AwareDatetime, BaseModel
from sqlalchemy import Connection, text


class DeploymentEvent(BaseModel):
    id: str
    service: str
    version: str
    deployed_at: AwareDatetime


class LatencyMetric(BaseModel):
    id: str
    service: str
    endpoint: str
    version: str
    window_start: AwareDatetime
    window_end: AwareDatetime
    p95_ms: int


class RequestLog(BaseModel):
    id: str
    service: str
    endpoint: str
    version: str
    occurred_at: AwareDatetime
    duration_ms: int
    message: str


class IncidentEvidence(BaseModel):
    deployment_events: list[DeploymentEvent]
    latency_metrics: list[LatencyMetric]
    request_logs: list[RequestLog]


def query_evidence(
    connection: Connection, *, service: str, window_start: datetime, window_end: datetime
) -> IncidentEvidence:
    scope = {"service": service, "window_start": window_start, "window_end": window_end}

    deployments = connection.execute(text("""
        SELECT id, service, version, deployed_at
        FROM deployment_events
        WHERE service = :service AND deployed_at >= :window_start AND deployed_at < :window_end
        ORDER BY deployed_at, id
    """), scope).mappings().all()

    metrics = connection.execute(text("""
        SELECT id, service, endpoint, version, window_start, window_end, p95_ms
        FROM latency_metrics
        WHERE service = :service AND window_start >= :window_start AND window_end <= :window_end
        ORDER BY window_start, id
    """), scope).mappings().all()

    logs = connection.execute(text("""
        SELECT id, service, endpoint, version, occurred_at, duration_ms, message
        FROM request_logs
        WHERE service = :service AND occurred_at >= :window_start AND occurred_at < :window_end
        ORDER BY occurred_at, id
    """), scope).mappings().all()

    return IncidentEvidence.model_validate({
        "deployment_events": deployments,
        "latency_metrics": metrics,
        "request_logs": logs,
    })
