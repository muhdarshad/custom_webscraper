#!/usr/bin/env python
"""Main entry point for the career web scraper."""

import argparse
import os
from datetime import datetime

from src.webscraper.pipeline import run_pipeline
from src.webscraper.config import OUTPUT_DIR
from job_ranker_v2 import rank_jobs


def main():
    parser = argparse.ArgumentParser(description="Scrape career sites for job postings")
    parser.add_argument(
        "--max-results",
        type=int,
        default=None,
        help="Maximum jobs to fetch per site (overrides site config)",
    )
    parser.add_argument(
        "--no-enrich",
        action="store_true",
        help="Skip description enrichment (faster, but less data)",
    )
    parser.add_argument(
        "--no-skills",
        action="store_true",
        help="Skip skills extraction",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Output CSV file path (default: output/jobs_<timestamp>.csv)",
    )
    parser.add_argument(
        "--config",
        type=str,
        default=None,
        help="Path to sites config YAML file",
    )

    args = parser.parse_args()

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    if args.output is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        args.output = os.path.join(OUTPUT_DIR, f"jobs_{timestamp}.csv")

    df = run_pipeline(
        max_results_per_site=args.max_results,
        enrich=not args.no_enrich,
        extract_skills=not args.no_skills,
        output_path=args.output,
    )

    print(f"\nDone! Collected {len(df)} jobs.")
    print(f"Output saved to: {args.output}")

    ranked_output = rank_jobs(args.output)
    if ranked_output:
        print(f"Ranked output saved to: {ranked_output}")


if __name__ == "__main__":
    main()