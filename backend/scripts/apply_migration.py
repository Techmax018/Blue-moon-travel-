import os
import sys
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg.conninfo import conninfo_to_dict, make_conninfo

BACKEND_DIR = Path(__file__).resolve().parents[1]
MIGRATION_PATH = BACKEND_DIR / "supabase" / "migrations" / "0001_bluemoon.sql"


def main() -> int:
    load_dotenv(BACKEND_DIR / ".env")
    database_url = os.getenv("SUPABASE_DB_URL")
    if not database_url:
        print("SUPABASE_DB_URL is missing from backend/.env.", file=sys.stderr)
        return 2

    connection_options = conninfo_to_dict(database_url)
    connection_options["connect_timeout"] = "10"
    connection_string = make_conninfo(**connection_options)
    migration_sql = MIGRATION_PATH.read_text(encoding="utf-8")

    try:
        with psycopg.connect(connection_string) as connection:
            with connection.cursor() as cursor:
                cursor.execute(migration_sql, prepare=False)
                cursor.execute(
                    """
                    select count(*)
                    from information_schema.tables
                    where table_schema = 'public'
                      and table_name = any(%s)
                    """,
                    (
                        [
                            "profiles",
                            "destinations",
                            "packages",
                            "bookings",
                            "booking_travelers",
                            "payments",
                            "contact_messages",
                            "gallery",
                            "testimonials",
                        ],
                    ),
                )
                table_count = cursor.fetchone()[0]
                if table_count != 9:
                    raise RuntimeError("Post-migration table verification failed.")
    except (psycopg.Error, RuntimeError) as error:
        code = getattr(error, "sqlstate", None)
        message = getattr(getattr(error, "diag", None), "message_primary", None)
        if code:
            print(f"Migration failed ({code}): {message or 'database error'}", file=sys.stderr)
        elif isinstance(error, RuntimeError):
            print(str(error), file=sys.stderr)
        else:
            print(f"Migration failed ({type(error).__name__}). Check the database URL and migration.", file=sys.stderr)
        return 1

    print(f"Migration applied and verified ({table_count} required tables).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
