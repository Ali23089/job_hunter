import json
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from feed import parse_feed
from test_job_hunter import SAMPLE_FEED
from web_app import create_app


class DummyConnection:
    def close(self):
        pass


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def test_pages_filters_downloads_and_html_escaping(self):
        job = parse_feed(SAMPLE_FEED)[0]
        job["title"] = "<script>alert(1)</script>"
        job["first_seen"] = "2026-12-06T00:00:00+00:00"
        job["last_seen"] = "2026-12-06T00:00:00+00:00"
        summary = {"total": 1, "companies": 1, "locations": 1,
                   "last_sync": "2026-12-06T00:00:00+00:00",
                   "categories": [{"category": "Engineering", "total": 1}]}
        with patch("web_app.open_db", return_value=DummyConnection()), \
             patch("web_app.get_summary", return_value=summary), \
             patch("web_app.list_jobs", return_value=([job], 1)), \
             patch("web_app.get_categories", return_value=["Engineering"]), \
             patch("web_app.get_job", return_value=job):
            overview = self.client.get("/")
            self.assertEqual(overview.status_code, 200)
            self.assertIn(b"&lt;script&gt;", overview.data)
            self.assertNotIn(b"<script>", overview.data)
            self.assertEqual(self.client.get("/jobs?keyword=Python&category=Engineering").status_code, 200)
            self.assertEqual(self.client.get("/jobs/123").status_code, 200)
            self.assertEqual(self.client.get("/new-jobs").status_code, 200)
            csv_response = self.client.get("/download/csv")
            self.assertEqual(csv_response.status_code, 200)
            self.assertIn(b"job_id", csv_response.data)
            json_response = self.client.get("/download/json")
            self.assertEqual(json.loads(json_response.data)[0]["job_id"], 123)

    def test_refresh_requires_csrf_and_updates_local_reports(self):
        self.assertEqual(self.client.post("/collect").status_code, 403)
        with TemporaryDirectory() as folder:
            new_file = Path(folder) / "new_jobs.csv"
            json_file = Path(folder) / "jobs.json"
            with self.client.session_transaction() as session:
                session["csrf_token"] = "test-token"
            with patch("web_app.open_db", return_value=DummyConnection()), \
                 patch("web_app.fetch_feed", return_value=SAMPLE_FEED), \
                 patch("web_app.save_jobs", return_value=parse_feed(SAMPLE_FEED)), \
                 patch("web_app.NEW_JOBS_FILE", new_file), \
                 patch("web_app.JSON_FILE", json_file):
                response = self.client.post("/collect", data={"csrf_token": "test-token"})
            self.assertEqual(response.status_code, 302)
            self.assertTrue(new_file.is_file())
            self.assertEqual(json.loads(json_file.read_text(encoding="utf-8"))[0]["job_id"], 123)

    def test_saved_linkedin_page_upload_and_download(self):
        self.assertEqual(self.client.post("/linkedin").status_code, 403)
        with TemporaryDirectory() as folder:
            output = Path(folder) / "linkedin_links.csv"
            with self.client.session_transaction() as session:
                session["csrf_token"] = "test-token"
            with patch("web_app.LINKEDIN_FILE", output):
                response = self.client.post("/linkedin", data={
                    "csrf_token": "test-token",
                    "html_file": (BytesIO(b'<a href="/jobs/view/test-123456/">Job</a>'), "jobs.html"),
                })
                self.assertEqual(response.status_code, 302)
                self.assertEqual(self.client.get("/linkedin").status_code, 200)
                download = self.client.get("/linkedin/download")
                self.assertIn(b"linkedin.com/jobs/view/123456/", download.data)
                download.close()


if __name__ == "__main__":
    unittest.main()
