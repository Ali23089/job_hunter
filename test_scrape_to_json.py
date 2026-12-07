import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scrape_to_json import save_json
from test_job_hunter import SAMPLE_FEED


class JsonExportTests(unittest.TestCase):
    def test_saves_scraped_jobs_as_json(self):
        with TemporaryDirectory() as folder:
            output = Path(folder) / "jobs.json"
            with patch("scrape_to_json.fetch_feed", return_value=SAMPLE_FEED):
                self.assertEqual(save_json(output), 1)
            jobs = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(jobs[0]["title"], "Python Developer")
            self.assertEqual(jobs[0]["company"], "Example Co")


if __name__ == "__main__":
    unittest.main()
