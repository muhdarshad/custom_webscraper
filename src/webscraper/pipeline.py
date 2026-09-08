"""Main scraping pipeline."""

import re

import pandas as pd

from .config import COLUMNS, WORKDAY_SITES, OTHER_SITES
from .platforms import get_platform
from .enrichment import enrich_descriptions, add_skills_column


EXCLUDED_TITLES = [
    r"electrical engineer", r"elektrotechniker", r"elektroingenieur", r"mechatroniker",
    r"mechatronic", r"electronics engineer", r"elektronik", r"software developer",
    r"software engineer", r"softwareentwickler", r"it technician", r"it support specialist",
    r"desktop support engineer", r"infrastructure technician", r"bauingenieur", r"electrician",
]

EXCLUDED_SENIORITY = [
    r"werkstudent", r"working student", r"v\.i\.e", r"\bvie program\b", r"\bvie\b",
    r"intern(?!ational)", r"internship", r"masterarbeit", r"master thesis", r"masterand",
    r"bachelor'?s thesis", r"praktikant", r"praktikum", r"\bsenior\b", r"\bsr\.\b",
    r"\blead\b", r"\bprincipal\b", r"head of", r"\bdirector\b", r"post.?doctoral",
    r"premaster", r"abschlussarbeit",
]

EXCLUDED_TITLE_PATTERN = re.compile("|".join(EXCLUDED_TITLES + EXCLUDED_SENIORITY), re.IGNORECASE)


def filter_titles_before_enrichment(df: pd.DataFrame) -> pd.DataFrame:
    """Remove jobs whose title matches an excluded role or seniority pattern."""
    if "title" not in df.columns:
        return df

    keep = ~df["title"].fillna("").astype(str).str.contains(EXCLUDED_TITLE_PATTERN, na=False)
    return df.loc[keep].reset_index(drop=True)


def run_pipeline(
    max_results_per_site: int | None = None,
    enrich: bool = True,
    extract_skills: bool = True,
    output_path: str | None = None,
) -> pd.DataFrame:
    """
    Run the complete scraping pipeline.
    
    Args:
        max_results_per_site: Maximum jobs to fetch per site (overrides site config)
        enrich: Whether to enrich descriptions
        extract_skills: Whether to extract skills from descriptions
        output_path: Optional path to save CSV output
    
    Returns:
        DataFrame with all scraped jobs
    """
    all_rows = []

    def fetch_site(site_cfg, platform_name, label):
        print(f"Fetching {site_cfg['company']} ({label})...")
        platform = get_platform(platform_name)
        if not platform:
            print(f"  ! [{site_cfg['company']}] unknown platform '{platform_name}'. Skipping.")
            return []
        try:
            max_results = max_results_per_site or site_cfg.get("max_results")
            return platform.fetch_jobs(site_cfg, max_results=max_results)
        except Exception as exc:
            print(f"  ! [{site_cfg['company']}] failed: {type(exc).__name__}: {exc}. Continuing.")
            return []

    # Fetch Workday sites
    for site_cfg in WORKDAY_SITES:
        all_rows.extend(fetch_site(site_cfg, "workday", "Workday"))

    # Fetch other sites
    for site_cfg in OTHER_SITES:
        platform_name = site_cfg.get("platform")
        all_rows.extend(fetch_site(site_cfg, platform_name, platform_name))

    df = pd.DataFrame(all_rows, columns=COLUMNS)
    print(f"\nTotal jobs collected: {len(df)}")

    # Filter excluded titles before expensive description enrichment
    before_filter = len(df)
    df = filter_titles_before_enrichment(df)
    print(f"Filtered {before_filter - len(df)} jobs by title; {len(df)} remain for enrichment.")

    # Enrich descriptions
    if enrich:
        df = enrich_descriptions(df)

    # Extract skills
    if extract_skills:
        df = add_skills_column(df)
        print(f"Rows with at least one matched skill: {df['skills'].notna().sum()} / {len(df)}")

    # Save output
    if output_path:
        df.to_csv(output_path, index=False)
        print(f"Saved to {output_path}")

    return df
