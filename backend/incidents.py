from collections.abc import Iterator
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from psycopg.errors import UndefinedTable
from pydantic import AwareDatetime, BaseModel, StringConstraints, model_validator
from sqlalchemy import (
    CheckConstraint,
    Column,
    Connection,
    DateTime,
    Identity,
    Integer,
    MetaData,
    Table,
    Text,
    select,
    text,
)
from sqlalchemy.exc import OperationalError, ProgrammingError

from backend.db import create_db_engine
from backend.evidence import IncidentEvidence, query_evidence

metadata = MetaData()
incidents = Table(
    "incidents",
    metadata,
    Column("id", Integer, Identity(), primary_key=True),
    Column("service", Text, nullable=False),
    Column("window_start", DateTime(timezone=True), nullable=False),
    Column("window_end", DateTime(timezone=True), nullable=False),
    CheckConstraint("window_end > window_start", name="incident_window_order"),
)

router = APIRouter(prefix="/incidents")


class IncidentCreate(BaseModel):
    service: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, pattern=r"^[^\x00]+$")
    ]
    window_start: AwareDatetime
    window_end: AwareDatetime

    @model_validator(mode="after")
    def validate_window(self) -> "IncidentCreate":
        if self.window_end <= self.window_start:
            raise ValueError("window_end must be after window_start")
        return self


class Incident(IncidentCreate):
    id: int


def incident_connection(request: Request) -> Iterator[Connection]:
    engine = request.app.state.db_engine
    if engine is None:
        raise HTTPException(status_code=503, detail="PostgreSQL is not configured")

    try:
        with engine.connect() as connection:
            yield connection
    except OperationalError as error:
        raise HTTPException(status_code=503, detail="PostgreSQL is unavailable") from error
    except ProgrammingError as error:
        if isinstance(error.orig, UndefinedTable):
            raise HTTPException(status_code=503, detail="Initialize the incident schema first") from error
        raise


IncidentConnection = Annotated[Connection, Depends(incident_connection, scope="function")]


@router.post("", status_code=201)
def create_incident(incident: IncidentCreate, connection: IncidentConnection) -> Incident:
    statement = incidents.insert().values(**incident.model_dump()).returning(incidents)
    with connection.begin():
        row = connection.execute(statement).mappings().one()
    return Incident.model_validate(row)


@router.get("")
def list_incidents(connection: IncidentConnection) -> list[Incident]:
    rows = connection.execute(select(incidents).order_by(incidents.c.id)).mappings()
    return [Incident.model_validate(row) for row in rows]


def find_incident(connection: Connection, incident_id: int) -> Incident | None:
    row = connection.execute(
        select(incidents).where(incidents.c.id == incident_id)
    ).mappings().one_or_none()
    return Incident.model_validate(row) if row is not None else None


@router.get("/{incident_id}/events")
def list_incident_events(incident_id: int, connection: IncidentConnection) -> IncidentEvidence:
    connection.execution_options(isolation_level="REPEATABLE READ")
    incident = find_incident(connection, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")

    try:
        return query_evidence(
            connection,
            service=incident.service,
            window_start=incident.window_start,
            window_end=incident.window_end,
        )
    except ProgrammingError as error:
        if isinstance(error.orig, UndefinedTable):
            raise HTTPException(status_code=503, detail="Initialize the evidence tables first") from error
        raise


if __name__ == "__main__":
    with create_db_engine().begin() as connection:
        connection.execute(
            text("SELECT pg_advisory_xact_lock(hashtext('deployment-incident-console:incidents'))")
        )
        metadata.create_all(connection)
