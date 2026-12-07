import unittest

from collect_job_links import parse_jobs


class ParseJobsTests(unittest.TestCase):
    def test_filters_and_deduplicates_feed_items(self):
        xml = b"""<rss><channel>
        <item><title>Python Engineer</title><link>https://jobicy.com/jobs/123-python</link></item>
        <item><title>Python Engineer</title><link>https://jobicy.com/jobs/123-python</link></item>
        <item><title>Designer</title><link>https://jobicy.com/jobs/456-design</link></item>
        <item><title>Python Engineer</title><link>https://other.example/jobs/999</link></item>
        </channel></rss>"""
        self.assertEqual(
            parse_jobs(xml, "python"),
            [("Python Engineer", "https://jobicy.com/jobs/123-python")],
        )


if __name__ == "__main__":
    unittest.main()
