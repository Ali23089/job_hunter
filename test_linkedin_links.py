import csv
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from linkedin_links import extract_job_links, main


class ExtractJobLinksTests(unittest.TestCase):
    def test_extracts_only_unique_linkedin_job_links(self):
        html = """
        <a href="/jobs/view/python-developer-123456/?trackingId=abc">One</a>
        <a href="https://www.linkedin.com/jobs/view/123456/">Duplicate</a>
        <a href="https://linkedin.com/jobs/view/data-engineer-789012">Two</a>
        <a href="https://other.example/jobs/view/333333/">Other site</a>
        <a href="/jobs/search/?keywords=python">Search</a>
        """
        self.assertEqual(
            extract_job_links(html),
            [
                "https://www.linkedin.com/jobs/view/123456/",
                "https://www.linkedin.com/jobs/view/789012/",
            ],
        )

    def test_cli_writes_saved_page_links_to_csv(self):
        with TemporaryDirectory() as folder:
            page = Path(folder) / "page.html"
            output = Path(folder) / "links.csv"
            page.write_text('<a href="/jobs/view/example-123456/">Job</a>', encoding="utf-8")
            with patch("sys.argv", ["linkedin_links.py", str(page), "--output", str(output)]):
                with redirect_stdout(StringIO()):
                    main()
            with output.open(encoding="utf-8-sig", newline="") as file:
                self.assertEqual(
                    list(csv.DictReader(file)),
                    [{"job_url": "https://www.linkedin.com/jobs/view/123456/"}],
                )


if __name__ == "__main__":
    unittest.main()
