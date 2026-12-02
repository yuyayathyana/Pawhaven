
import os
import sqlite3
from datetime import datetime, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

import psycopg
from psycopg import sql

SQLITE_FILE = "pawhaven.db"

TABLES = [
    "AspNetRoles",
    "AspNetUsers",
    "AspNetRoleClaims",
    "AspNetUserClaims",
    "AspNetUserLogins",
    "AspNetUserTokens",
    "AspNetUserRoles",
    "GroomingServices",
    "Pets",
    "Bookings"
]

IDENTITY_COLUMNS = {
    "GroomingServices": "ServiceId",
    "Pets": "PetId",
    "Bookings": "BookingId"
}


def convert_value(value, pg_type, table, column):
    if value is None:
        return None

    if pg_type == "boolean":
        return bool(value)

    if pg_type in ("numeric", "decimal"):
        return Decimal(str(value))

    if pg_type in (
        "timestamp without time zone",
        "timestamp with time zone"
    ):
        parsed = datetime.fromisoformat(
            str(value).replace("Z", "+00:00")
        )

        if pg_type == "timestamp without time zone":
            if parsed.tzinfo is not None:
                parsed = parsed.astimezone(
                    ZoneInfo("Asia/Manila")
                ).replace(tzinfo=None)

        else:
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)

        return parsed

    return value


def main():
    connection_url = os.environ.get(
        "PAWHAVEN_POSTGRES_CONNECTION"
    )

    if not connection_url:
        raise RuntimeError(
            "PostgreSQL connection variable is missing."
        )

    if not os.path.exists(SQLITE_FILE):
        raise RuntimeError(
            "pawhaven.db was not found."
        )

    sqlite_conn = sqlite3.connect(
        f"file:{SQLITE_FILE}?mode=ro",
        uri=True
    )

    sqlite_conn.row_factory = sqlite3.Row

    source_counts = {}

    try:
        print("Reading existing SQLite records...")

        with psycopg.connect(connection_url) as pg_conn:
            with pg_conn.cursor() as pg_cursor:

                # Confirm that all destination tables are empty.
                for table in TABLES:
                    pg_cursor.execute(
                        sql.SQL(
                            'SELECT COUNT(*) FROM {}'
                        ).format(sql.Identifier(table))
                    )

                    count = pg_cursor.fetchone()[0]

                    if count != 0:
                        raise RuntimeError(
                            f"{table} is not empty. "
                            "Transfer cancelled."
                        )

                print("Destination tables are empty.")
                print("Starting data transfer...\n")

                for table in TABLES:
                    source_cursor = sqlite_conn.execute(
                        f'SELECT * FROM "{table}"'
                    )

                    rows = source_cursor.fetchall()

                    source_counts[table] = len(rows)

                    if not rows:
                        print(f"{table}: 0 records")
                        continue

                    source_columns = [
                        description[0]
                        for description in source_cursor.description
                    ]

                    pg_cursor.execute(
                        """
                        SELECT column_name, data_type
                        FROM information_schema.columns
                        WHERE table_schema = current_schema()
                        AND table_name = %s
                        ORDER BY ordinal_position
                        """,
                        (table,)
                    )

                    target_columns = {
                        name: data_type
                        for name, data_type in pg_cursor.fetchall()
                    }

                    missing = [
                        column for column in source_columns
                        if column not in target_columns
                    ]

                    if missing:
                        raise RuntimeError(
                            f"Missing PostgreSQL columns "
                            f"in {table}: {missing}"
                        )

                    placeholders = sql.SQL(", ").join(
                        sql.Placeholder()
                        for _ in source_columns
                    )

                    insert_query = sql.SQL(
                        "INSERT INTO {} ({}) VALUES ({})"
                    ).format(
                        sql.Identifier(table),
                        sql.SQL(", ").join(
                            sql.Identifier(column)
                            for column in source_columns
                        ),
                        placeholders
                    )

                    values = []

                    for row in rows:
                        converted = []

                        for column in source_columns:
                            converted.append(
                                convert_value(
                                    row[column],
                                    target_columns[column],
                                    table,
                                    column
                                )
                            )

                        values.append(tuple(converted))

                    pg_cursor.executemany(
                        insert_query,
                        values
                    )

                    print(
                        f"{table}: {len(rows)} records copied"
                    )

                print("\nUpdating generated ID sequences...")

                for table, column in IDENTITY_COLUMNS.items():
                    pg_cursor.execute(
                        sql.SQL("""
                            SELECT setval(
                                pg_get_serial_sequence(%s, %s),
                                COALESCE(MAX({}), 1),
                                MAX({}) IS NOT NULL
                            )
                            FROM {}
                        """).format(
                            sql.Identifier(column),
                            sql.Identifier(column),
                            sql.Identifier(table)
                        ),
                        (f'"{table}"', column)
                    )

                print("ID sequences updated.")

                print("\nVerifying transferred records...")

                for table in TABLES:
                    pg_cursor.execute(
                        sql.SQL(
                            'SELECT COUNT(*) FROM {}'
                        ).format(sql.Identifier(table))
                    )

                    destination_count = pg_cursor.fetchone()[0]
                    original_count = source_counts[table]

                    print(
                        f"{table}: "
                        f"{destination_count}/{original_count}"
                    )

                    if destination_count != original_count:
                        raise RuntimeError(
                            f"Record count mismatch in {table}."
                        )

        print("\nSUCCESS!")
        print("All records transferred and verified.")
        print("Original SQLite database was not modified.")

    finally:
        sqlite_conn.close()


if __name__ == "__main__":
    main()
