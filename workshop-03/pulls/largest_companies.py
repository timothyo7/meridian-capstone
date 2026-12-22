"""Turn the saved Firecrawl scrape into a CSV of the page's first wikitable.

Cell text is kept as the page shows it. The "Revenue growth" column shows
direction only as an arrow icon, so the icon's alt text goes in an extra column.
"""

import csv
import json
from html.parser import HTMLParser
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
SOURCE = DATA / "largest_companies_scrape.json"
OUTPUT = DATA / "largest_companies.csv"
GROWTH = "Revenue growth"
DIRECTION = "Revenue growth arrow"


class FirstWikitable(HTMLParser):
    """Collect (text, icon alt) for every cell of the first wikitable."""

    def __init__(self):
        super().__init__()
        self.rows = []
        self.inside = False
        self.done = False
        self.cell = None
        self.hidden = 0  # depth inside display:none spans (sort keys)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if self.done:
            return
        if tag == "table" and "wikitable" in (attrs.get("class") or ""):
            self.inside = True
        if not self.inside:
            return
        if tag == "tr":
            self.rows.append([])
        elif tag in ("td", "th"):
            if "rowspan" in attrs or "colspan" in attrs:
                raise SystemExit("Table has merged cells; this script does not handle them.")
            self.cell = {"text": [], "alt": []}
        elif tag == "span" and (self.hidden or "display:none" in (attrs.get("style") or "")):
            self.hidden += 1
        elif tag == "img" and self.cell is not None:
            self.cell["alt"].append(attrs.get("alt") or "")
        elif tag == "br" and self.cell is not None:
            self.cell["text"].append(" ")

    def handle_endtag(self, tag):
        if not self.inside:
            return
        if tag == "span" and self.hidden:
            self.hidden -= 1
        elif tag in ("td", "th"):
            text = " ".join("".join(self.cell["text"]).split())
            self.rows[-1].append((text, " ".join(self.cell["alt"])))
            self.cell = None
        elif tag == "table":
            self.inside = False
            self.done = True

    def handle_data(self, data):
        if self.cell is not None and not self.hidden:
            self.cell["text"].append(data)


def main():
    parser = FirstWikitable()
    parser.feed(json.loads(SOURCE.read_text(encoding="utf-8"))["rawHtml"])
    header_row, *body = parser.rows
    header = [text for text, _ in header_row]
    growth = header.index(GROWTH)

    records = []
    for row in body:
        if len(row) != len(header):
            raise SystemExit(f"Row has {len(row)} cells, expected {len(header)}.")
        values = [text for text, _ in row]
        values.insert(growth + 1, row[growth][1])
        records.append(values)
    header.insert(growth + 1, DIRECTION)

    with OUTPUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(records)

    column = header.index(DIRECTION)
    arrows = sorted({record[column] for record in records})
    blank = sum(1 for record in records for value in record if not value)
    print(f"{len(records)} rows, arrow labels {arrows}, {blank} empty cells")


if __name__ == "__main__":
    main()
