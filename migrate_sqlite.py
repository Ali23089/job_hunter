"""One-time import of the old SQLite jobs into MySQL/MariaDB."""

import argparse
from contextlib import closing
from pathlib import Path
import sqlite3

from mysql_store import count_jobs, open_db, save_jobs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path(__file__).with_name("jobs.sqlite3"))
    args = parser.parse_args()
    if not args.source.is_file():
        parser.error(f"SQLite backup not found: {args.source}")
    with closing(sqlite3.connect(args.source)) as old:
        old.row_factory = sqlite3.Row
        jobs = [dict(row) for row in old.execute("SELECT * FROM jobs")]
    with closing(open_db()) as connection:
        new_jobs = save_jobs(connection, jobs)
        print(f"Imported {len(new_jobs)} new jobs; MySQL now has {count_jobs(connection)} jobs.")


if __name__ == "__main__":
    main()
