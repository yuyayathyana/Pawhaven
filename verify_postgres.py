
import sqlite3
import psycopg
import os

sqlite_path = "pawhaven.db"
postgres_url = os.environ.get("PAWHAVEN_POSTGRES_CONNECTION")

if not postgres_url:
    raise Exception("PAWHAVEN_POSTGRES_CONNECTION is not set.")

tables = [
    "AspNetRoles",
    "AspNetUsers",
    "AspNetUserRoles",
    "AspNetRoleClaims",
    "AspNetUserClaims",
    "AspNetUserLogins",
    "AspNetUserTokens",
    "Pets",
    "GroomingServices",
    "Bookings"
]

sqlite = sqlite3.connect(sqlite_path)
sqlite_cursor = sqlite.cursor()

postgres = psycopg.connect(postgres_url)
postgres_cursor = postgres.cursor()

print("\nPAWHAVEN DATA VERIFICATION")
print("-" * 55)

all_match = True

for table in tables:
    sqlite_cursor.execute(f'SELECT COUNT(*) FROM "{table}"')
    sqlite_count = sqlite_cursor.fetchone()[0]

    postgres_cursor.execute(
        f'SELECT COUNT(*) FROM "{table}"'
    )
    postgres_count = postgres_cursor.fetchone()[0]

    match = sqlite_count == postgres_count
    all_match = all_match and match

    status = "MATCH" if match else "MISMATCH"

    print(
        f"{table}: SQLite={sqlite_count}, "
        f"PostgreSQL={postgres_count} [{status}]"
    )

print("-" * 55)

if all_match:
    print("SUCCESS: All table record counts match!")
else:
    print("WARNING: Some table counts do not match.")

sqlite.close()
postgres.close()
