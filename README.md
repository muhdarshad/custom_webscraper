<<<<<<< HEAD
# custom_webscraper
=======
# Career Web Scraper

A modular Python scraper for collecting job postings from career sites. Currently supports Workday-based sites and Mercedes-Benz (SuccessFactors), with a pluggable architecture for adding new platforms.

## Features

- **Multi-platform support**: Workday, SuccessFactors (Mercedes-Benz), extensible for Greenhouse, Lever, etc.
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
| `id` | Unique UUID |
| `job_url` | Direct link to job posting |
| `title` | Job title |
| `company` | Company name |
| `location` | Job location |
| `date_posted` | Posting date (relative text from source) |
| `job_type` | Full time, Contract, etc. |
| `job_level` | Entry, Senior, Director, etc. |
| `job_function` | Engineering, Sales, etc. |
| `description` | Full job description (HTML stripped) |
| `company_industry` | Industry category |
| `skills` | Comma-separated matched keywords |
| `search_term` | Filter used for this query |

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
- Respects `robots.txt` and uses polite delays; adjust `REQUEST_DELAY` in config if needed

## License

MIT
>>>>>>> 4efb61c (Initial project upload)
