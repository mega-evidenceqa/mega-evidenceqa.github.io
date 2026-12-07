import unittest
from datetime import date, timedelta

from refresh_traffic import INDEX, render, totals


class SnapshotTests(unittest.TestCase):
    def test_lifetime_totals_only(self):
        report = ("<p>Yesterday: 4</p><!--This counter has been viewed 8 times by 3 visitors-->"
                  "<script>This counter has been viewed 9 times by 8 visitors</script>"
                  "<b>This counter has been viewed <em>1,234</em>\n times by 101 visitors!</b>")
        self.assertEqual(totals(report), {"views": 1234, "visitors": 101})

    def test_missing_or_impossible_totals_are_rejected(self):
        for invalid in ("Access denied", "Yesterday: 4 views, 2 visitors", "This counter has been viewed 5 times by 8 visitors"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                totals(invalid)

    def test_both_panels_and_dates_update_together(self):
        source = INDEX.read_text(encoding="utf-8")
        day = date(2099, 1, 1)
        # Establish an isolated future test snapshot, then exercise reset/time regression.
        first = render(source, {"views": 8_000_000_000, "visitors": 7_000_000_000}, day)
        self.assertEqual(first.count('data-visit-count="views">8,000,000,000</dd>'), 2)
        self.assertEqual(first.count('data-visit-count="visitors">7,000,000,000</dd>'), 2)
        self.assertEqual(first.count('datetime="2099-01-01">1 Jan 2099</time>'), 2)
        for counts, stamp in (({"views": 0, "visitors": 0}, day),
                              ({"views": 8_000_000_000, "visitors": 7_000_000_000}, day - timedelta(days=1))):
            with self.subTest(counts=counts, stamp=stamp), self.assertRaises(ValueError):
                render(first, counts, stamp)
