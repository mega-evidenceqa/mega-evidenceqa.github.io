"""Publish only the lifetime totals from the project's read-only Flag Counter report."""
import re
from datetime import date, datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen


REPORT = "https://s05.flagcounter.com/more30/gaYU/"
INDEX = Path(__file__).resolve().parents[2] / "index.html"
NUMBER = r"(?:0|[1-9][0-9]{0,2}(?:,[0-9]{3})+|[1-9][0-9]*)"


class ReportText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text = []
        self.ignored = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.ignored += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.ignored = max(0, self.ignored - 1)

    def handle_data(self, data):
        if not self.ignored:
            self.text.append(data)


def totals(html):
    parser = ReportText()
    parser.feed(html)
    parser.close()
    matches = re.findall(
        rf"\bThis\s+counter\s+has\s+been\s+viewed\s+({NUMBER})\s+times?\s+by\s+({NUMBER})\s+visitors?\b",
        " ".join(parser.text), re.IGNORECASE | re.ASCII,
    )
    if len(matches) != 1:
        raise ValueError("Missing or ambiguous lifetime totals; keeping the previous snapshot.")
    views, visitors = (int(value.replace(",", "")) for value in matches[0])
    if visitors > views:
        raise ValueError("More visitors than views; keeping the previous snapshot.")
    return {"views": views, "visitors": visitors}


def render(page, counts, day):
    for key in ("views", "visitors"):
        pattern = rf'(<dd data-visit-count="{key}">)({NUMBER})(</dd>)'
        previous = re.findall(pattern, page)
        if len(previous) != 2 or previous[0][1] != previous[1][1]:
            raise ValueError(f"Expected matching {key} in the sidebar and footer.")
        if counts[key] < int(previous[0][1].replace(",", "")):
            raise ValueError(f"{key} decreased; review the provider before replacing published data.")
        page = re.sub(pattern, lambda match: f"{match[1]}{counts[key]:,}{match[3]}", page)

    pattern = r'<time data-traffic-date datetime="([0-9-]+)">[^<]+</time>'
    previous_dates = re.findall(pattern, page)
    if len(previous_dates) != 2 or len(set(previous_dates)) != 1 or day < date.fromisoformat(previous_dates[0]):
        raise ValueError("Missing, inconsistent or newer snapshot date.")
    return re.sub(pattern, f'<time data-traffic-date datetime="{day.isoformat()}">{day.day} {day:%b %Y}</time>', page)


def main():
    # Reading the history page does not load the tracking image or count a visit.
    request = Request(REPORT, headers={"Accept": "text/html", "User-Agent": "MEGA project traffic snapshot (+https://mega-evidenceqa.github.io/)"})
    limit = 2 * 1024 * 1024
    with urlopen(request, timeout=20) as response:
        if response.geturl() != REPORT or response.headers.get_content_type() != "text/html":
            raise ValueError("Unexpected Flag Counter response.")
        data = response.read(limit + 1)
        if len(data) > limit:
            raise ValueError("Unexpectedly large report.")
        counts = totals(data.decode(response.headers.get_content_charset() or "utf-8", errors="replace"))
    day = datetime.now(timezone.utc).date()
    old = INDEX.read_text(encoding="utf-8")
    new = render(old, counts, day)
    if new != old:
        INDEX.write_text(new, encoding="utf-8")
    print(f"Verified {counts['views']} page views and {counts['visitors']} visitors on {day} UTC.")


if __name__ == "__main__":
    main()
