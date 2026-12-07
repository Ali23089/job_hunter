"""Read current jobs from Jobicy's public RSS feed."""

from email.utils import parsedate_to_datetime
from datetime import timezone
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET


FEED_URL = "https://jobicy.com/jobs/feed"
JOBICY_NS = "{https://jobicy.com}"


def parse_feed(xml_bytes):
    root = ET.fromstring(xml_bytes)
    jobs = []
    for item in root.findall("./channel/item"):
        job_id = (item.findtext("id") or "").strip()
        url = (item.findtext("link") or "").strip()
        if not job_id.isdecimal() or not url.startswith("https://jobicy.com/jobs/"):
            continue
        published = (item.findtext("pubDate") or "").strip()
        try:
            pub_date = parsedate_to_datetime(published).astimezone(timezone.utc).isoformat() if published else ""
        except (TypeError, ValueError):
            pub_date = ""
        jobs.append({
            "job_id": int(job_id),
            "source": "Jobicy",
            "title": (item.findtext("title") or "").strip(),
            "company": (item.findtext(JOBICY_NS + "company") or "").strip(),
            "location": (item.findtext(JOBICY_NS + "location") or "").strip(),
            "job_type": (item.findtext(JOBICY_NS + "job_type") or "").strip(),
            "category": (item.findtext(JOBICY_NS + "category") or "").strip(),
            "pub_date": pub_date,
            "description": (item.findtext("description") or "").strip(),
            "url": url,
        })
    return jobs


def fetch_feed():
    request = Request(FEED_URL, headers={"User-Agent": "JobHunterScrap/0.1", "Accept": "application/rss+xml"})
    with urlopen(request, timeout=20) as response:
        return response.read()
