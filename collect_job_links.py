"""Collect current job links from Jobicy's public RSS feed."""

import argparse
import csv
from pathlib import Path
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET


FEED_URL = "https://jobicy.com/jobs/feed"


def parse_jobs(xml_bytes, keyword=""):
    """Return unique (title, link) pairs from an RSS feed."""
    root = ET.fromstring(xml_bytes)
    jobs = []
    seen = set()
    for item in root.findall("./channel/item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        if not link.startswith("https://jobicy.com/jobs/"):
            continue
        if keyword and keyword.casefold() not in title.casefold():
            continue
        if link not in seen:
            jobs.append((title, link))
            seen.add(link)
    return jobs


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--keyword", default="", help="Optional title filter, e.g. python")
    cli.add_argument("--output", type=Path, default=Path("job_links.csv"))
    args = cli.parse_args()

    request = Request(FEED_URL, headers={"User-Agent": "JobHunterScrap/0.1", "Accept": "application/rss+xml"})
    with urlopen(request, timeout=20) as response:
        jobs = parse_jobs(response.read(), args.keyword)

    with args.output.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["title", "job_url", "source"])
        writer.writerows((title, link, "Jobicy") for title, link in jobs)
    print(f"Saved {len(jobs)} job links to {args.output}")


if __name__ == "__main__":
    main()
