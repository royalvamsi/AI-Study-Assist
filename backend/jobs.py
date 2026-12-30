"""Transactional upload queue. A worker can reclaim expired leases after a crash."""

import logging
import os
import secrets
import time
from functools import lru_cache
from threading import Event

from fastapi import HTTPException
from sqlalchemy import delete, select, update

from ingest import ingest
from storage import check_generation, db, jobs, records, shared

wake = Event()


@lru_cache
def objects():
    import boto3

    return boto3.client("s3", endpoint_url=os.getenv("S3_ENDPOINT") or None)


def enqueue(owner, data, raw, ext):
    key = secrets.token_hex(16)
    bucket = os.getenv("UPLOAD_BUCKET") or None
    if bucket:
        objects().put_object(Bucket=bucket, Key="pending/" + key, Body=raw)
    with db.begin() as con:
        check_generation(con, owner)
        con.execute(
            records.insert().values(
                id=key, kind="document", owner=owner, created=time.time(), data=data
            )
        )
        con.execute(
            jobs.insert().values(
                id=key,
                owner=owner,
                payload=None if bucket else raw,
                bucket=bucket,
                extension=ext,
                lease=0,
                attempts=0,
            )
        )
    return key


def process(key=None):
    now = time.time()
    with db.begin() as con:
        query = select(jobs.c.id).where(jobs.c.lease <= now)
        if key:
            query = query.where(jobs.c.id == key)
        key = con.scalar(query.order_by(jobs.c.lease).limit(1))
        if key is None:
            return False
        lease = now + 1800
        if not con.execute(
            update(jobs)
            .where(jobs.c.id == key, jobs.c.lease <= now)
            .values(lease=lease, attempts=jobs.c.attempts + 1)
        ).rowcount:
            return False
        job = con.execute(select(jobs).where(jobs.c.id == key)).one()
        data = con.scalar(
            select(records.c.data).where(
                records.c.id == key, records.c.owner == job.owner
            )
        )
    try:
        if data and data["status"] != "Ready":
            raw = job.payload
            if job.bucket:
                raw = (
                    objects()
                    .get_object(Bucket=job.bucket, Key="pending/" + key)["Body"]
                    .read(10000001)
                )
                if len(raw) > 10000000:
                    raise ValueError("Oversized object")
            ingest(job.owner, key, data, raw, job.extension)
        if job.bucket:
            objects().delete_object(Bucket=job.bucket, Key="pending/" + key)
    except Exception as exc:
        logging.getLogger(__name__).warning(
            "queue job=%s failure=%s", key, type(exc).__name__
        )
        with db.begin() as con:
            if job.attempts < 4:
                con.execute(
                    update(jobs)
                    .where(jobs.c.id == key, jobs.c.lease == lease)
                    .values(lease=time.time() + 10 * job.attempts)
                )
                return True
            if data and data["status"] != "Ready":
                current = con.scalar(select(records.c.data).where(records.c.id == key))
                if current and current["status"] != "Ready":
                    con.execute(
                        update(records)
                        .where(records.c.id == key)
                        .values(data={**data, "status": "Failed • re-upload required"})
                    )
    with db.begin() as con:
        con.execute(delete(jobs).where(jobs.c.id == key, jobs.c.lease == lease))
    return True


def check_format(raw, ext):
    signatures = {
        "pdf": b"%PDF-",
        "docx": b"PK",
        "pptx": b"PK",
        "png": bytes.fromhex("89504e470d0a1a0a"),
        "jpg": b"\xff\xd8",
        "jpeg": b"\xff\xd8",
    }
    if (ext in signatures and not raw.startswith(signatures[ext])) or (
        ext in ("md", "txt") and b"\0" in raw
    ):
        raise HTTPException(415, "File contents do not match the selected format.")


if __name__ == "__main__":
    while True:
        if shared is not None:
            shared.set("study:worker", "alive", ex=180)
        if not process():
            time.sleep(1)
