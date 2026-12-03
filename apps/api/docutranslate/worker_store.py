import time
from collections.abc import Callable
from dataclasses import dataclass

from sqlalchemy import Connection, Engine, Table, or_, select, update
from sqlalchemy.engine import RowMapping

from docutranslate.repository import new_id, now, write
from docutranslate.schema import TERMINAL, exports, jobs

LEASE_SECONDS = 180


class ClaimExpired(Exception):
    pass


@dataclass(frozen=True)
class Claim:
    table: Table
    id: str
    token: str


def acquire(engine: Engine, table: Table) -> Claim | None:
    with write(engine) as connection:
        instant = time.time()
        row = connection.execute(
            select(table.c.id, table.c.status)
            .where(
                table.c.status.not_in(TERMINAL),
                or_(table.c.lease_until.is_(None), table.c.lease_until <= instant),
            )
            .order_by(table.c.created_at, table.c.id)
            .limit(1)
        ).one_or_none()
        if row is None:
            return None
        token = new_id()
        values = {"claim_token": token, "lease_until": instant + LEASE_SECONDS}
        if row.status == "QUEUED":
            values.update(
                status="ANALYZING" if table is jobs else "RUNNING", updated_at=now()
            )
            if table is jobs:
                values["revision"] = jobs.c.revision + 1
        connection.execute(update(table).where(table.c.id == row.id).values(**values))
        return Claim(table, row.id, token)


def claimed(connection: Connection, claim: Claim) -> RowMapping:
    table = claim.table
    row = (
        connection.execute(
            select(table).where(
                table.c.id == claim.id,
                table.c.claim_token == claim.token,
                table.c.lease_until > time.time(),
            )
        )
        .mappings()
        .one_or_none()
    )
    if row is None:
        raise ClaimExpired
    return row


def checkpoint(
    engine: Engine,
    claim: Claim,
    apply: Callable[[Connection], None] | None = None,
    **values,
) -> None:
    with write(engine) as connection:
        claimed(connection, claim)
        if apply is not None:
            apply(connection)
        table = claim.table
        if values.get("status") in TERMINAL:
            values.update(claim_token=None, lease_until=None)
        else:
            values["lease_until"] = time.time() + LEASE_SECONDS
        if table is jobs:
            values["revision"] = jobs.c.revision + 1
        connection.execute(
            update(table)
            .where(table.c.id == claim.id)
            .values(
                updated_at=now(),
                **values,
            )
        )


def acquire_next(engine: Engine) -> Claim | None:
    # Give completed documents an opportunity to export during upload backlogs.
    return acquire(engine, exports) or acquire(engine, jobs)
