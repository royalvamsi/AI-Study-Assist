"""Exercise a disposable PostgreSQL cluster database pair on localhost."""

import os
import secrets
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import quote

import psycopg
from psycopg import sql

ROOT = Path(__file__).resolve().parents[1]


def main():
    password = os.environ["PGPASSWORD"]
    port = int(os.getenv("PGPORT", "5432"))
    env = dict(
        os.environ,
        PGHOST="127.0.0.1",
        PGPORT=str(port),
        PGUSER="postgres",
        GROQ_API_KEY="",
        MANAGED_SCHEMA="1",
        REDIS_URL="",
        UPLOAD_BUCKET="",
    )
    names = ["study_probe_" + secrets.token_hex(8) for _ in range(2)]
    created = []

    def command(*args):
        subprocess.run(args, env=env, cwd=ROOT, check=True, timeout=180)

    with psycopg.connect(
        host="127.0.0.1",
        port=port,
        user="postgres",
        dbname="postgres",
        password=password,
        autocommit=True,
    ) as admin:
        try:
            for name in names:
                admin.execute(
                    sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name))
                )
                created.append(name)
            env["DATABASE_URL"] = (
                f"postgresql+psycopg://postgres:{quote(password, safe='')}@127.0.0.1:{port}/{names[0]}"
            )
            for step in [
                ("upgrade", "head"),
                ("downgrade", "001"),
                ("upgrade", "head"),
                ("check",),
            ]:
                command(sys.executable, "-m", "alembic", *step)
            env["STUDY_DISPOSABLE_DB"] = env["DATABASE_URL"]
            command(sys.executable, "frontend/run_browser.py")
            with psycopg.connect(
                host="127.0.0.1",
                port=port,
                user="postgres",
                dbname=names[0],
                password=password,
            ) as src:
                assert src.execute("SELECT count(*) FROM accounts").fetchone()[0] == 0
                src.execute(
                    "INSERT INTO records (id,kind,owner,data) VALUES ('probe','backup','synthetic','{}')"
                )
            with tempfile.TemporaryDirectory() as d:
                dump = Path(d) / "probe.dump"
                command("pg_dump", "-Fc", "-f", dump, names[0])
                command("pg_restore", "--exit-on-error", "-d", names[1], dump)
            with psycopg.connect(
                host="127.0.0.1",
                port=port,
                user="postgres",
                dbname=names[1],
                password=password,
            ) as restored:
                assert restored.execute(
                    "SELECT kind FROM records WHERE id='probe'"
                ).fetchone() == ("backup",)
                assert restored.execute(
                    "SELECT version_num FROM alembic_version"
                ).fetchone() == ("002",)
            print(
                "PostgreSQL migration, rollback, browser workflow and backup restore passed"
            )
        finally:
            for name in created:
                admin.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))


if __name__ == "__main__":
    main()
