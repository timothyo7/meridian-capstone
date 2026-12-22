"""Total population and median household income for every California county.

Source: Census Data API, most recent ACS 5-year dataset.
Guide: https://www.census.gov/data/developers/guidance/api-user-guide.html
"""

import csv
import os
import sys
from pathlib import Path
from urllib.parse import unquote

import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "workshop-03" / "data" / "census_counties.csv"

VARIABLES = {
    "B01003_001E": "total_population",
    "B19013_001E": "median_household_income",
}
CALIFORNIA = "06"


def get_json(url, params=None):
    """GET a JSON document. Error messages never include the URL or the key."""
    try:
        response = requests.get(url, params=params, timeout=60)
    except requests.RequestException as error:
        sys.exit(f"Request failed: {type(error).__name__}")
    if response.status_code != 200:
        sys.exit(f"The API returned HTTP {response.status_code}. Nothing saved.")
    try:
        return response.json()
    except ValueError:
        sys.exit("The API did not return JSON (check the key). Nothing saved.")


def latest_acs5_year():
    """Newest ACS 5-year vintage listed in the API's own dataset catalog."""
    catalog = get_json("https://api.census.gov/data.json")
    years = [
        entry["c_vintage"]
        for entry in catalog["dataset"]
        if entry.get("c_dataset") == ["acs", "acs5"] and "c_vintage" in entry
    ]
    if not years:
        sys.exit("No ACS 5-year dataset found in the catalog. Nothing saved.")
    return max(years)


def main():
    load_dotenv(ROOT / ".env")
    key = os.getenv("CENSUS_API_KEY")
    if not key:
        sys.exit("CENSUS_API_KEY is not set in .env.")

    year = latest_acs5_year()
    base = f"https://api.census.gov/data/{year}/acs/acs5"

    for code in VARIABLES:
        label = get_json(f"{base}/variables/{code}.json")["label"]
        print(f"{code}: {label}")

    params = {
        "get": ",".join(["NAME", *VARIABLES]),
        "for": "county:*",
        "in": f"state:{CALIFORNIA}",
        "key": key,
    }
    shown = requests.Request("GET", base, params={**params, "key": "KEY"}).prepare().url
    print(f"Request: {unquote(shown)}")

    rows = get_json(base, params)
    if len(rows) < 2:
        sys.exit("The pull returned no rows. Nothing saved.")
    header, *records = rows

    counties = []
    for record in records:
        row = dict(zip(header, record))
        counties.append(
            {
                "year": year,
                "state_fips": row["state"],
                "county_fips": row["county"],
                "county_name": row["NAME"],
                **{name: row[code] for code, name in VARIABLES.items()},
            }
        )
    counties.sort(key=lambda county: county["county_fips"])

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(counties[0]))
        writer.writeheader()
        writer.writerows(counties)

    # The API marks unavailable estimates with nulls or negative codes.
    flagged = [
        county["county_name"]
        for county in counties
        if any(county[name] is None or county[name].startswith("-") for name in VARIABLES.values())
    ]
    print(f"Saved {len(counties)} rows for {year} to {OUTPUT.relative_to(ROOT)}")
    print(f"Counties with missing or coded values: {flagged or 'none'}")


if __name__ == "__main__":
    main()
