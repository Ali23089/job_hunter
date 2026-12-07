"""Restore the project's MariaDB account from its private database.env file."""

import os

import pymysql

from mysql_store import load_config


def main():
    config = load_config()
    connection = pymysql.connect(
        host=config["DB_HOST"], port=int(config["DB_PORT"]), user="root",
        password=os.environ.get("MYSQL_ADMIN_PASSWORD", ""),
        charset="utf8mb4", autocommit=False, connect_timeout=5,
    )
    try:
        with connection.cursor() as cursor:
            for host in ("127.0.0.1", "localhost"):
                account = f"'job_hunter_app'@'{host}'"
                cursor.execute(f"CREATE USER IF NOT EXISTS {account} IDENTIFIED BY %s", (config["DB_PASSWORD"],))
                cursor.execute(f"ALTER USER {account} IDENTIFIED BY %s", (config["DB_PASSWORD"],))
                cursor.execute(f"GRANT SELECT, INSERT, UPDATE ON job_hunter.jobs TO {account}")
        connection.commit()
    finally:
        connection.close()
    print("Restored the job_hunter_app account and table privileges.")


if __name__ == "__main__":
    main()
