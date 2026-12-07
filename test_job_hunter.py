import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from feed import parse_feed
from job_hunter import matches_job, write_csv


SAMPLE_FEED = b"""<rss xmlns:jobicy="https://jobicy.com"><channel>
<item><id>123</id><title>Python Developer</title>
<link>https://jobicy.com/jobs/123-python</link>
<pubDate>Sat, 05 Dec 2026 12:47:09 +0000</pubDate>
<description>Remote Python role</description>
<jobicy:company>Example Co</jobicy:company>
<jobicy:location>Worldwide</jobicy:location>
<jobicy:job_type>Full Time</jobicy:job_type>
<jobicy:category>Engineering</jobicy:category></item>
</channel></rss>"""


class JobHunterTests(unittest.TestCase):
    def test_feed_fields_filter_and_csv(self):
        jobs = parse_feed(SAMPLE_FEED)
        self.assertEqual(jobs[0]["company"], "Example Co")
        self.assertEqual(jobs[0]["pub_date"], "2026-12-05T12:47:09+00:00")
        self.assertTrue(matches_job(jobs[0], "PYTHON", "WORLD"))
        self.assertFalse(matches_job(jobs[0], "python", "USA"))
        with TemporaryDirectory() as folder:
            output = Path(folder) / "jobs.csv"
            write_csv(output, jobs)
            with output.open(encoding="utf-8-sig", newline="") as file:
                rows = list(csv.DictReader(file))
            self.assertEqual(rows[0]["title"], "Python Developer")


if __name__ == "__main__":
    unittest.main()
