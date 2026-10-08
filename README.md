# Career Web Scraper

A modular Python scraper for collecting job postings from career sites. Supports Workday, Mercedes-Benz, Siemens Energy, Lufthansa, ALTEN, Bosch, BMW, N3, Honeywell, Boeing, Everllence, Siemens AG, and DHL.

## Features

- **Multi-platform support**: public career APIs, feeds, and HTML portals
- **Config-driven**: Add new Workday sites via YAML config — no code changes needed
- **Canonical schema**: All sites normalized to a common 13-column format
- **Two-pass enrichment**: Fetches full descriptions and job types via per-job detail calls
- **Skills extraction**: Keyword-based skill tagging from descriptions
- **Respectful scraping**: Configurable delays, proper headers, pagination

## Project Structure

```
custom_webscraper/
├── config/
│   └── sites.yaml          # Site configurations (add new sites here)
├── src/
│   └── webscraper/
│       ├── __init__.py
│       ├── config.py       # Constants, headers, column schema
│       ├── pipeline.py     # Main orchestration logic
│       ├── platforms/      # Platform-specific scrapers
│       │   ├── __init__.py
│       │   ├── base.py     # Abstract base class
│       │   ├── workday.py  # Workday scraper
│       │   └── mercedes.py # Mercedes-Benz (SuccessFactors) scraper
│       ├── enrichment/     # Post-processing
│       │   ├── __init__.py
│       │   ├── description.py  # Full description fetching
│       │   └── skills.py       # Keyword-based skill extraction
│       └── utils/          # Helper functions
│           └── __init__.py
├── main.py                 # CLI entry point
├── requirements.txt
└── README.md
```

## Installation

```bash
pip install -r requirements.txt
```

## Quick Start

```bash
# Run with defaults (scrapes configured sites, enriches descriptions, extracts skills)
python main.py

# Limit results per site for testing
python main.py --max-results 10

# Skip enrichment for faster runs
python main.py --no-enrich

# Custom output path
python main.py --output data/my_jobs.csv
```

## Configuration

Edit `config/sites.yaml` to add or modify sites:

### Workday Sites
```yaml
workday_sites:
  - company: "Airbus"
    tenant: "ag"           # From URL: https://ag.wd3.myworkdayjobs.com/Airbus
    cluster: "wd3"
    site: "Airbus"
    company_industry: "Aerospace & Defense"
    search_term: ""        # Optional keyword filter
    max_results: 20        # Cap results (null = no limit)
```

### Other Platforms
```yaml
other_sites:
  - company: "Mercedes-Benz"
    platform: "mercedes_successfactors"
    api_url: "https://jobs.api.mercedes-benz.com/search"
    company_industry: "Automotive"
    search_term: ""
    max_results: 50
```

## Output Schema

All jobs normalized to these columns:

| Column | Description |
|--------|-------------|
| `id` | Source job identifier |
| `job_url` | Direct link to job posting |
| `title` | Job title |
| `company` | Company name |
| `location` | Job location |
| `date_posted` | Publication date; new sources use YYYY-MM-DD |
| `job_type` | Full time, Contract, etc. |
| `job_level` | Entry, Senior, Director, etc. |
| `job_function` | Engineering, Sales, etc. |
| `description` | Full job description (HTML stripped) |
| `company_industry` | Industry category |
| `skills` | Comma-separated matched keywords |
| `search_term` | Filter used for this query |

## Germany career sources

The following sources run automatically through `main.py`, including description enrichment and ranking. BMW already existed and now uses its Germany job finder endpoint. Siemens AG is separate from Siemens Energy.

| Company | Platform key | Extraction |
|---|---|---|
| BMW Group | `bmw` | Germany AEM listing endpoint and HTML details |
| N3 Engine Overhaul Services | `n3` | rexx Atom feed and JobPosting JSON-LD details |
| Honeywell | `honeywell` | Oracle Recruiting listing and detail APIs |
| Boeing | `boeing` | Germany TalentBrew listings and JobPosting JSON-LD details |
| Everllence | `everllence` | SuccessFactors listings and HTML detail metadata |
| Siemens AG | `siemens_ag` | Germany Avature listings and HTML details |
| DHL | `dhl` | Phenom country-filtered search API and JobPosting JSON-LD details |

All seven are configured for Germany with `max_results: 100` and the existing rolling `posted_within_days: 1` window. Set that value to `7` for the last seven days, or `null` to include all publication dates. Missing or invalid dates are excluded when a date window is active. A result cap applies after filtering, so a source may legitimately return zero jobs.

The new adapters and BMW reuse the pipeline's title exclusions before detail requests. BMW, Honeywell, Boeing, and DHL defer descriptions to enrichment. N3, Everllence, and Siemens AG fetch eligible details during collection because publication dates or country metadata are unavailable in their listings. Consequently, `--no-enrich` skips the later enrichment pass but does not eliminate those metadata requests. N3's feed update timestamp is not treated as an original publication date.

The adapters use the existing Python dependencies; no browser installation or Firecrawl account is required. Career-site API and HTML contracts can change. Fetch failures are reported, and the pipeline continues with the remaining sources.

Run the offline regression checks with `python -m pytest -q` after installing pytest. Tests cover title and country filtering, publication dates, pagination, enrichment dispatch, and caps after filtering. Live discovery was checked against all seven portals; the tests do not make network requests.

## Adding New Platforms

1. Create `src/webscraper/platforms/newplatform.py` implementing `BasePlatform`
2. Register in `src/webscraper/platforms/__init__.py`
3. Add site config to `config/sites.yaml` with `platform: "newplatform"`

## CLI Options

| Option | Description |
|--------|-------------|
| `--max-results N` | Limit jobs per site |
| `--no-enrich` | Skip description fetching (faster) |
| `--no-skills` | Skip skill extraction |
| `--output PATH` | Custom output CSV path |
| `--config PATH` | Custom sites YAML path |

## Example Output

```csv
id,job_url,title,company,location,date_posted,job_type,job_level,job_function,description,company_industry,skills,search_term
abc123,https://.../job/123,Design Engineer,Airbus,Wichita KS,Posted Today,Full time,,,"Airbus is committed...",Aerospace & Defense,"SQL, Python",""
```

## Notes

- Workday detail fetching uses the public `/wday/cxs/{tenant}/{site}/job/{path}` endpoint (no auth required)
- Mercedes-Benz detail pages are HTML-scraped; CSS selectors may need adjustment if the site changes
- Skills extraction is simple keyword matching — not NLP
- Uses request delays; adjust `REQUEST_DELAY` in config if needed

## License

MIT

