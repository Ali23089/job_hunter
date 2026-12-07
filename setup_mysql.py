"""Create a project database and a dedicated local MariaDB account."""

import argparse
import os
from pathlib import Path
import secrets

import pymysql


CONFIG_FILE = Path(__file__).with_name("database.env")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=3307)
    args = parser.parse_args()
    if CONFIG_FILE.exists():
        parser.error(f"{CONFIG_FILE} already exists; setup was not repeated")

    password = secrets.token_hex(24)
    connection = pymysql.connect(
        host=args.host, port=args.port, user="root",
        password=os.environ.get("MYSQL_ADMIN_PASSWORD", ""),
        charset="utf8mb4", connect_timeout=5, autocommit=False,
    )
    try:
        with connection.cursor() as cursor:
            cursor.execute("CREATE DATABASE IF NOT EXISTS job_hunter CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS job_hunter.jobs (
                    job_id BIGINT PRIMARY KEY,
                    source VARCHAR(50) NOT NULL,
                    title VARCHAR(500) NOT NULL,
                    company VARCHAR(255) NOT NULL,
                    location VARCHAR(255) NOT NULL,
                    job_type VARCHAR(100) NOT NULL,
                    category VARCHAR(255) NOT NULL,
                    pub_date VARCHAR(40) NOT NULL,
                    description TEXT NOT NULL,
                    url VARCHAR(512) NOT NULL UNIQUE,
                    first_seen VARCHAR(40) NOT NULL,
                    last_seen VARCHAR(40) NOT NULL
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """)
            for host in ("127.0.0.1", "localhost"):
                account = f"'job_hunter_app'@'{host}'"
                cursor.execute(f"CREATE USER IF NOT EXISTS {account} IDENTIFIED BY %s", (password,))
                cursor.execute(f"ALTER USER {account} IDENTIFIED BY %s", (password,))
                cursor.execute(f"GRANT SELECT, INSERT, UPDATE ON job_hunter.jobs TO {account}")
        connection.commit()
    finally:
        connection.close()

    CONFIG_FILE.write_text(
        f"DB_HOST={args.host}\nDB_PORT={args.port}\nDB_USER=job_hunter_app\n"
        f"DB_PASSWORD={password}\nDB_NAME=job_hunter\n", encoding="utf-8",
    )
    print("Created job_hunter database, jobs table, and project account.")
    print(f"Connection saved in {CONFIG_FILE.name} (keep this file private).")


if __name__ == "__main__":
    main()
