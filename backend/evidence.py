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


class TimelineEvidence(BaseModel):
    deployment_events: list[DeploymentEvent]
    latency_metrics: list[LatencyMetric]


class IncidentEvidence(TimelineEvidence):
    request_logs: list[RequestLog]


def query_timeline_evidence(
    connection: Connection, *, service: str, window_start: datetime, window_end: datetime
) -> TimelineEvidence:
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

    return TimelineEvidence.model_validate({
        "deployment_events": deployments,
        "latency_metrics": metrics,
    })


def query_evidence(
    connection: Connection, *, service: str, window_start: datetime, window_end: datetime
) -> IncidentEvidence:
    timeline_evidence = query_timeline_evidence(
        connection, service=service, window_start=window_start, window_end=window_end
    )
    return IncidentEvidence(
        deployment_events=timeline_evidence.deployment_events,
        latency_metrics=timeline_evidence.latency_metrics,
        request_logs=query_request_logs(
            connection, service=service, window_start=window_start, window_end=window_end
        ),
    )


def query_request_logs(
    connection: Connection,
    *,
    service: str,
    window_start: datetime,
    window_end: datetime,
    endpoint: str | None = None,
    version: str | None = None,
    limit: int | None = None,
) -> list[RequestLog]:
    logs = connection.execute(text("""
        SELECT id, service, endpoint, version, occurred_at, duration_ms, message
        FROM request_logs
        WHERE service = :service AND occurred_at >= :window_start AND occurred_at < :window_end
          AND endpoint = COALESCE(:endpoint, endpoint)
          AND version = COALESCE(:version, version)
        ORDER BY occurred_at, id
        LIMIT :limit
    """), {
        "service": service,
        "window_start": window_start,
        "window_end": window_end,
        "endpoint": endpoint,
        "version": version,
        "limit": limit,
    }).mappings().all()
    return [RequestLog.model_validate(row) for row in logs]
