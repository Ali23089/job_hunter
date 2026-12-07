"""Collect, search, and export jobs using the project's MySQL database."""

import argparse
from contextlib import closing
import csv
from pathlib import Path

from feed import fetch_feed, parse_feed
from mysql_store import COLUMNS, count_jobs, find_jobs, open_db, save_jobs


def matches_job(job, keyword="", location=""):
    needle = keyword.casefold()
    return (
        (not needle or any(needle in job[field].casefold() for field in ("title", "company", "description")))
        and (not location or location.casefold() in job["location"].casefold())
    )


def write_csv(path, jobs):
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(COLUMNS)
        writer.writerows(tuple(job[column] for column in COLUMNS) for job in jobs)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    collect = commands.add_parser("collect", help="Download the feed and update MySQL")
    collect.add_argument("--new-output", type=Path, help="Write newly discovered jobs to this CSV")
    collect.add_argument("--keyword", default="", help="Filter the new-jobs CSV")
    collect.add_argument("--location", default="", help="Filter the new-jobs CSV")
    for name in ("search", "export"):
        parser = commands.add_parser(name, help="Search saved jobs" if name == "search" else "Export saved jobs to CSV")
        parser.add_argument("--keyword", default="")
        parser.add_argument("--location", default="")
        if name == "search":
            parser.add_argument("--limit", type=int, default=20)
        else:
            parser.add_argument("--output", type=Path, default=Path("jobs.csv"))
    args = cli.parse_args()

    with closing(open_db()) as connection:
        if args.command == "collect":
            jobs = parse_feed(fetch_feed())
            if not jobs:
                raise ValueError("The feed contained no valid jobs; database was not changed")
            new_jobs = save_jobs(connection, jobs)
            print(f"Collected {len(jobs)} jobs, {len(new_jobs)} new; MySQL has {count_jobs(connection)} unique jobs.")
            if args.new_output:
                matching = [job for job in new_jobs if matches_job(job, args.keyword, args.location)]
                write_csv(args.new_output, matching)
                print(f"Saved {len(matching)} matching new jobs to {args.new_output}")
        else:
            rows = find_jobs(connection, args.keyword, args.location,
                             args.limit if args.command == "search" else None)
            if args.command == "search":
                for row in rows:
                    print(f"{row['title']} | {row['company']} | {row['location']}\n  {row['url']}")
                print(f"Showing {len(rows)} jobs.")
            else:
                write_csv(args.output, rows)
                print(f"Exported {len(rows)} jobs to {args.output}")


if __name__ == "__main__":
    main()
