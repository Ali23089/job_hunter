"""Fetch current Jobicy jobs and save them directly as JSON."""

import argparse
import json
from pathlib import Path

from feed import fetch_feed, parse_feed


def save_json(output):
    jobs = parse_feed(fetch_feed())
    if not jobs:
        raise ValueError("The feed contained no valid jobs; JSON was not changed")
    output.write_text(json.dumps(jobs, ensure_ascii=False, indent=2), encoding="utf-8")
    return len(jobs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("jobs.json"))
    args = parser.parse_args()
    count = save_json(args.output)
    print(f"Saved {count} jobs to {args.output}")


if __name__ == "__main__":
    main()
