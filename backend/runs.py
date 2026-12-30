"""Leased request execution with durable results and artifact reuse."""

import json
import time

from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from storage import check_generation, db, digest, records


def key(owner, request_id):
    return digest(str(owner) + ":" + request_id)


def execute(owner, goal):
    from runtime import event, run

    rid = key(owner, goal.request_id)
    now = time.time()
    body = goal.model_dump()
    with db.begin() as con:
        check_generation(con, owner)
        existing = con.execute(
            select(records).where(records.c.id == rid, records.c.owner == owner)
        ).first()
        if existing:
            if existing.data["goal"] != body:
                raise HTTPException(409, "This request ID belongs to another task.")
            if existing.data["status"] == "complete":
                turn = con.execute(
                    select(records).where(
                        records.c.owner == owner,
                        records.c.id == existing.data["turn"],
                        records.c.kind == "turn",
                    )
                ).first()
                if not turn:
                    raise HTTPException(
                        410, "The saved answer was deleted. Start a new task."
                    )
                return iter([event("done", dict(turn.data, id=turn.id))])
            if existing.data["status"] == "running" and existing.created > now - 600:
                raise HTTPException(
                    409, "This task is still running. Retry after it finishes."
                )
            if not con.execute(
                update(records)
                .where(records.c.id == rid, records.c.created == existing.created)
                .values(created=now, data={"goal": body, "status": "running"})
            ).rowcount:
                raise HTTPException(409, "Task is already claimed.")
        else:
            try:
                con.execute(
                    records.insert().values(
                        id=rid,
                        owner=owner,
                        kind="run",
                        created=now,
                        data={"goal": body, "status": "running"},
                    )
                )
            except IntegrityError:
                raise HTTPException(409, "Task is already claimed.")

    def events():
        status = "interrupted"
        turn = None
        try:
            for item in run(owner, goal):
                if item.startswith("event: done"):
                    turn = json.loads(item.split("data: ", 1)[1])["id"]
                    status = "complete"
                elif item.startswith("event: error"):
                    status = "failed"
                yield item
        finally:
            with db.begin() as con:
                con.execute(
                    update(records)
                    .where(
                        records.c.id == rid,
                        records.c.owner == owner,
                        records.c.created == now,
                    )
                    .values(data={"goal": body, "status": status, "turn": turn})
                )

    return events()
