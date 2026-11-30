"""Local database setup.

    python setup_db.py                 # one-time, needs MYSQL_ROOT_PASSWORD
    python setup_db.py --sample-data   # load demo data, uses the app account only

Without flags it reads MYSQL_ROOT_PASSWORD and the DB_* values from backend/.env, then:
  1. applies ../database/schema.sql (creates the database and tables if missing),
  2. creates or updates the least-privilege app account DB_USER / DB_PASSWORD,
  3. creates a scratch <DB_NAME>_test database for the MySQL test run.
It never drops anything. Remove MYSQL_ROOT_PASSWORD from .env afterwards.

With --sample-data it runs ../database/sample_data.sql as DB_USER. That script is
idempotent, so it is safe to run again.
"""
import os
import pathlib
import sys

import pymysql
from dotenv import load_dotenv

HERE = pathlib.Path(__file__).resolve().parent
SCHEMA = HERE.parent / "database" / "schema.sql"
SAMPLE_DATA = HERE.parent / "database" / "sample_data.sql"


def statements(sql_text):
    """Split a SQL script into statements (our scripts use no DELIMITER blocks)."""
    lines = [ln for ln in sql_text.splitlines() if not ln.strip().startswith("--")]
    return [s.strip() for s in "\n".join(lines).split(";") if s.strip()]


def load_sample_data():
    load_dotenv(HERE / ".env")
    conn = pymysql.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "eventhive_app"),
        password=os.getenv("DB_PASSWORD"),
        autocommit=True,
    )
    try:
        with conn.cursor() as cur:
            for stmt in statements(SAMPLE_DATA.read_text(encoding="utf-8")):
                cur.execute(stmt)
            users, clubs, events = cur.fetchone()
        print(f"Sample data loaded: {users} users, {clubs} clubs, {events} events. Demo password: Password123!")
    finally:
        conn.close()


def main():
    if "--sample-data" in sys.argv[1:]:
        load_sample_data()
        return
    load_dotenv(HERE / ".env")
    root_pw = os.getenv("MYSQL_ROOT_PASSWORD")
    if not root_pw:
        sys.exit("Set MYSQL_ROOT_PASSWORD in backend/.env first.")
    host = os.getenv("DB_HOST", "localhost")
    port = int(os.getenv("DB_PORT", "3306"))
    name = os.getenv("DB_NAME", "eventhive")
    app_user = os.getenv("DB_USER", "eventhive_app")
    app_pw = os.getenv("DB_PASSWORD")
    if not app_pw or app_pw == "change-me":
        sys.exit("Set a real DB_PASSWORD in backend/.env first.")
    if name != "eventhive":
        sys.exit("schema.sql creates the 'eventhive' database; set DB_NAME=eventhive.")

    conn = pymysql.connect(host=host, port=port, user="root", password=root_pw, autocommit=True)
    try:
        with conn.cursor() as cur:
            for stmt in statements(SCHEMA.read_text(encoding="utf-8")):
                cur.execute(stmt)
            print(f"Applied {SCHEMA.name}")

            account = "%s@'localhost'"
            cur.execute(f"CREATE USER IF NOT EXISTS {account} IDENTIFIED BY %s", (app_user, app_pw))
            cur.execute(f"ALTER USER {account} IDENTIFIED BY %s", (app_user, app_pw))
            cur.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON `{name}`.* TO {account}", (app_user,))
            print(f"App account '{app_user}'@'localhost' ready (SELECT/INSERT/UPDATE/DELETE on {name})")

            # Scratch database for running pytest against MySQL; tests create and drop its tables.
            cur.execute(f"CREATE DATABASE IF NOT EXISTS `{name}_test` CHARACTER SET utf8mb4")
            cur.execute(f"GRANT ALL PRIVILEGES ON `{name}_test`.* TO {account}", (app_user,))
            print(f"Test database '{name}_test' ready")

            cur.execute(
                "SELECT table_name FROM information_schema.tables WHERE table_schema = %s ORDER BY 1", (name,)
            )
            print("Tables:", ", ".join(r[0] for r in cur.fetchall()))
    finally:
        conn.close()


if __name__ == "__main__":
    main()
