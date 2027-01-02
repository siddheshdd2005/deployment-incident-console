import argparse
from collections import Counter, defaultdict
from datetime import datetime
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from pydantic import AwareDatetime, BaseModel
from sqlalchemy import Engine
from typing_extensions import NotRequired

from backend.db import create_db_engine
from backend.evidence import DeploymentEvent, LatencyMetric, query_timeline_evidence
from backend.incidents import Incident, find_incident


class TimelineEntry(BaseModel):
    observed_at: AwareDatetime
    record: DeploymentEvent | LatencyMetric


class LatencyChange(BaseModel):
    endpoint: str
    window_start: AwareDatetime
    window_end: AwareDatetime
    previous_metric_id: str
    metric_id: str
    delta_p95_ms: int


class TimelineResult(BaseModel):
    entries: list[TimelineEntry]
    latency_changes: list[LatencyChange]


class TimelineState(TypedDict):
    incident_id: int
    incident: NotRequired[Incident]
    timeline: NotRequired[TimelineResult]


class TimelineContext(TypedDict):
    engine: Engine


def find_latency_changes(metrics: list[LatencyMetric]) -> list[LatencyChange]:
    starts = Counter((metric.endpoint, metric.window_start) for metric in metrics)
    ending_at: dict[tuple[str, datetime], list[LatencyMetric]] = defaultdict(list)
    for metric in metrics:
        ending_at[metric.endpoint, metric.window_end].append(metric)

    changes = []
    for metric in metrics:
        boundary = (metric.endpoint, metric.window_start)
        previous_metrics = ending_at.get(boundary, ())
        if starts[boundary] != 1 or len(previous_metrics) != 1:
            continue

        previous = previous_metrics[0]
        delta = metric.p95_ms - previous.p95_ms
        if delta:
            changes.append(LatencyChange(
                endpoint=metric.endpoint,
                window_start=metric.window_start,
                window_end=metric.window_end,
                previous_metric_id=previous.id,
                metric_id=metric.id,
                delta_p95_ms=delta,
            ))
    return changes


def timeline_node(state: TimelineState, runtime: Runtime[TimelineContext]) -> dict[str, Incident | TimelineResult]:
    incident_id = state["incident_id"]
    with runtime.context["engine"].connect() as connection:
        connection.execution_options(isolation_level="REPEATABLE READ")
        incident = find_incident(connection, incident_id)
        if incident is None:
            raise LookupError(f"Incident {incident_id} not found")

        evidence = query_timeline_evidence(
            connection,
            service=incident.service,
            window_start=incident.window_start,
            window_end=incident.window_end,
        )

    entries = [TimelineEntry(observed_at=row.deployed_at, record=row) for row in evidence.deployment_events]
    entries.extend(TimelineEntry(observed_at=row.window_end, record=row) for row in evidence.latency_metrics)
    entries.sort(key=lambda entry: (entry.observed_at, entry.record.id))
    return {
        "incident": incident,
        "timeline": TimelineResult(
            entries=entries, latency_changes=find_latency_changes(evidence.latency_metrics)
        )
    }


timeline_graph = (
    StateGraph(TimelineState, context_schema=TimelineContext)
    .add_node("build_timeline", timeline_node)
    .add_edge(START, "build_timeline")
    .add_edge("build_timeline", END)
    .compile()
)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build the timeline for a saved incident.")
    parser.add_argument("incident_id", type=int)
    args = parser.parse_args()
    engine = create_db_engine()
    try:
        result = timeline_graph.invoke({"incident_id": args.incident_id}, context={"engine": engine})
        print(result["timeline"].model_dump_json(indent=2))
    except LookupError as error:
        parser.error(str(error))
    finally:
        engine.dispose()
