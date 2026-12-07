"""Extract LinkedIn job URLs from a locally saved jobs listing page."""

import argparse
import csv
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.parse import urljoin, urlparse


JOB_PATH = re.compile(r"^/jobs/view/(?:[^/]*-)?(\d+)/?$")


class LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "a":
            href = dict(attrs).get("href")
            if href:
                self.hrefs.append(href)


def extract_job_links(html):
    """Return unique, canonical LinkedIn job URLs in page order."""
    parser = LinkParser()
    parser.feed(html)
    links = []
    seen = set()
    for href in parser.hrefs:
        url = urlparse(urljoin("https://www.linkedin.com", href))
        if url.scheme != "https" or url.hostname not in {"linkedin.com", "www.linkedin.com"}:
            continue
        match = JOB_PATH.fullmatch(url.path)
        if not match:
            continue
        job_id = match.group(1)
        if job_id not in seen:
            links.append(f"https://www.linkedin.com/jobs/view/{job_id}/")
            seen.add(job_id)
    return links


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("html_file", type=Path, help="LinkedIn Jobs page saved as HTML")
    cli.add_argument("--output", type=Path, default=Path("job_links.csv"))
    args = cli.parse_args()

    html = args.html_file.read_text(encoding="utf-8")
    links = extract_job_links(html)
    with args.output.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["job_url"])
        writer.writerows((link,) for link in links)
    print(f"Saved {len(links)} unique job links to {args.output}")


if __name__ == "__main__":
    main()
