# Sources

## Think first

Fill in each blank yourself, in plain words, before you look at the
request. Your agent leaves this section alone.

Section 2, the Census API. The request must name:

- the dataset and year: most recent 5 year acs dataset
- the fields: year
- the places: every county in california
- who is asking: me

Section 3, the USAFacts connector. You expect the request to name:

- the source: bls
- the places: Los Angeles County
- the years: 2024 or most recent data

## Template

Leave this template as it is. Each source note is a copy of it, added
under "Source notes".

1. Which method did the pull use?
2. What is the source, its URL, the date, and the exact request that
   would repeat the pull?
3. Why did this method fit this data?
4. Did the rows pass through your agent on the way to the file?
5. What did you compare to check the data, and what were the two
   values?

## Source notes

### Census API: California counties

1. Which method did the pull use?

   The Census Data API, called from a Python script
   (`workshop-03/pulls/census_counties.py`).

2. What is the source, its URL, the date, and the exact request that
   would repeat the pull?

   - Source: U.S. Census Bureau, American Community Survey 5-year
     estimates, 2024
   - URL: https://api.census.gov/data/2024/acs/acs5
   - Date pulled: 2026-12-22
   - Exact request (replace KEY with a Census API key):
     `https://api.census.gov/data/2024/acs/acs5?get=NAME,B01003_001E,B19013_001E&for=county:*&in=state:06&key=KEY`

3. Why did this method fit this data?
  A Python script can easily pull this data from the Census API while keeping the API key private. The script also
  checks for the most recent ACS 5-year dataset, so a rerun will use newer data once it's listed.


4. Did the rows pass through your agent on the way to the file?
   No. The script wrote all 58 rows straight from the API response to the CSV. Afterward, the agent printed the header
  and first three counties, and later the Los Angeles County row, to check the file
  
5. What did you compare to check the data, and what were the two
   values?
  I compared Los Angeles County's median household income in the data.census.gov table (ACS 5-year 2024, B19013) with
  the same county's row in census_counties.csv. The website showed 90,112 and the CSV showed 90112.

Key check, 2026-12-22: `workshop-03/pulls/check_key.py` searched every file Git would commit and the full Git history for the exact Census API key and did not find it.

### USAFacts connector: monthly unemployment, California and United States

1. Which method did the pull use?

   The USAFacts connector, `bls` source.

2. What is the source, its URL, the date, and the exact request that
   would repeat the pull?

   - Source: U.S. Bureau of Labor Statistics, monthly unemployment
     rate, not seasonally adjusted, December 2024 through November 2026
     (California `LAUST060000000000003`, United States `LNU04000000`)
   - URL: https://data.bls.gov/pdq/SurveyOutputServlet?series_id=LAUST060000000000003&series_id=LNU04000000&years_option=specific_years&from_year=2024&to_year=2026
   - Date pulled: 2026-12-22
   - Tool calls, both `call_source_tool` with `source_id` `bls`:
     - `searchSeries` (found the United States series ID):
       `{"query": "unemployment rate", "survey": "ln", "limit": 50}`
     - `getSeriesData` (returned the data):
       `{"seriesid": ["LAUST060000000000003", "LNU04000000"], "startyear": "2024", "endyear": "2026", "catalog": true}`

3. Why did this method fit this data?

   The connector gets both series from BLS in one call, with a
   citation and footnotes, and needs no key or script from me.

4. Did the rows pass through your agent on the way to the file?

   Yes. The connector returned the rows to the agent, which copied the
   values into the CSV.

5. What did you compare to check the data, and what were the two
   values?

   California, November 2026: 4.7 in the earlier connector pull and 4.7
   in the CSV from this pull. Both come from BLS through the connector,
   so this is not an independent check.

### Firecrawl scrape: largest US public companies by revenue

1. Which method did the pull use?

   Firecrawl, with its scrape tool (`firecrawl_scrape`).

2. What is the source, its URL, the date, and the exact request that
   would repeat the pull?

   - Source: Wikipedia, "List of largest companies in the United States
     by revenue", first table
   - URL: https://en.wikipedia.org/wiki/List_of_largest_companies_in_the_United_States_by_revenue
   - Date pulled: 2026-12-22
   - Exact request: `firecrawl_scrape` with
     `{"url": "https://en.wikipedia.org/wiki/List_of_largest_companies_in_the_United_States_by_revenue", "formats": ["rawHtml"], "maxAge": 0}`
   - Credits used: 1
   - Then `python3 -I workshop-03/pulls/largest_companies.py` turns the
     saved result (`workshop-03/data/largest_companies_scrape.json`)
     into `workshop-03/data/largest_companies.csv`

3. Why did this method fit this data?

   The data is a table on a public web page, and a scrape saves the
   whole page so a script can build the CSV without retyping rows.

4. Did the rows pass through your agent on the way to the file?

   No. The scrape result was saved to a file and a script wrote all 100
   rows. The agent printed a few rows to inspect and check them.

5. What did you compare to check the data, and what were the two
   values?

   Walmart's revenue (USD millions): 680,985 in the saved scrape and
   680,985 in the CSV. This checks the conversion, not whether
   Wikipedia is correct.


### A source I checked

1. What data do you want, and for what question?

   Current US data and analytics job postings from Cisco, with job
   title, location and required skills, to answer: Which skills is Cisco
   asking for most in these postings, and how does that differ by
   location?

2. Which place would you use: Cisco's careers site, Workday or People
   Data Labs?

   Workday (https://cisco.wd5.myworkdayjobs.com/en-US/Cisco_Careers).

3. What form does it come in?

   Public web pages, plus a JSON interface that searches postings and
   returns each one's full description.

4. Why that one, and what would it miss?

   It holds Cisco's own wording in a structured form, so no third party
   has inferred the skills. It would miss closed postings and anything
   not posted there. Skills still have to be pulled out of each
   description, and postings listing several locations need a rule for
   how to count them.

## Which method first

The data is Cisco's current US data and analytics job postings, with job
title, location and required skills. The source is Cisco's Workday careers
site (https://cisco.wd5.myworkdayjobs.com/en-US/Cisco_Careers). It comes
as public web pages, plus a JSON interface that searches postings and
returns each one's full description.

For this data, I would use the first method of an API called from a Python
script because Workday supports it. The JSON returns structured fields and 
full descriptions, the script can page through all results and write rows 
straight to a file, and a rerun repeats the same request so I can pull new 
data easily.