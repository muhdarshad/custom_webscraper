"""Workday platform scraper."""

import re
import time
import uuid
import requests
from typing import Any

from ..config import HEADERS, PAGE_SIZE, REQUEST_DELAY, COLUMNS
from ..utils import first_item


class WorkdayPlatform:
    """Scraper for Workday-based career sites."""

    def fetch_jobs(self, site_config: dict[str, Any], max_results: int | None = None) -> list[dict[str, Any]]:
        """Paginate through all job postings for one Workday site config."""
        tenant = site_config["tenant"]
        cluster = site_config["cluster"]
        site = site_config["site"]
        company = site_config["company"]
        search_term = site_config.get("search_term", "")
        location_country = site_config.get("location_country")
        posted_within_days = site_config.get("posted_within_days")

        base_url = f"https://{tenant}.{cluster}.myworkdayjobs.com/wday/cxs/{tenant}/{site}/jobs"
        job_base = f"https://{tenant}.{cluster}.myworkdayjobs.com/{site}"

        results = []
        offset = 0

        while True:
            payload = {
                "appliedFacets": {},
                "limit": PAGE_SIZE,
                "offset": offset,
                "searchText": search_term,
            }

            if location_country:
                payload["appliedFacets"]["locationCountry"] = [location_country]

            if posted_within_days == 7:
                payload["appliedFacets"]["startDate"] = ["29d7affdc34a10001f8fca3a631900f8"]

            resp = requests.post(base_url, headers=HEADERS, json=payload, timeout=15)
            resp.raise_for_status()
            data = resp.json()

            postings = data.get("jobPostings", [])
            if not postings:
                break

            for job in postings:
                results.append(self.normalize_job(job, site_config))

            total = data.get("total", 0)
            offset += PAGE_SIZE
            print(f"  [{company}] fetched {min(offset, total)} / {total}"
                  + (f" (capped at {max_results})" if max_results else ""))

            if max_results and len(results) >= max_results:
                results = results[:max_results]
                break

            if offset >= total:
                break
            time.sleep(REQUEST_DELAY)

        return results

    def normalize_job(self, job: dict[str, Any], site_config: dict[str, Any]) -> dict[str, Any]:
        """Map a raw Workday job posting to the canonical COLUMNS schema."""
        company = site_config["company"]
        site = site_config["site"]
        external_path = job.get("externalPath", "")
        job_base = f"https://{site_config['tenant']}.{site_config['cluster']}.myworkdayjobs.com/{site}"

        return {
            "id": str(uuid.uuid4()),
            "job_url": f"{job_base}{external_path}",
            "title": job.get("title"),
            "company": company,
            "location": job.get("locationsText"),
            "date_posted": job.get("postedOn"),
            "job_type": job.get("timeType"),
            "job_level": None,
            "job_function": None,
            "description": None,
            "company_industry": site_config.get("company_industry"),
            "skills": None,
            "search_term": site_config.get("search_term", ""),
        }

    def _extract_field_from_html(self, html: str, field_label: str) -> str | None:
        """Extract a field value from HTML following a specific label pattern."""
        if not html:
            return None
        pattern = rf"<b>\s*{re.escape(field_label)}\s*:</b></p>\s*([^<]+)"
        match = re.search(pattern, html, re.IGNORECASE)
        if match:
            return match.group(1).strip()
        return None

    def fetch_job_detail(self, job_url: str, tenant: str, cluster: str, site: str) -> dict[str, Any]:
        """Fetch full job description and type from Workday detail API."""
        marker = f"/{site}/job/"
        idx = job_url.find(marker)
        if idx == -1:
            return {"description": None, "job_type": None, "job_level": None, "job_function": None}

        path_tail = job_url[idx + len(marker):]
        detail_url = f"https://{tenant}.{cluster}.myworkdayjobs.com/wday/cxs/{tenant}/{site}/job/{path_tail}"

        try:
            resp = requests.get(detail_url, headers=HEADERS, timeout=15)
            resp.raise_for_status()
            data = resp.json()
        except Exception as e:
            print(f"    ! Workday detail fetch failed for {job_url}: {e}")
            return {"description": None, "job_type": None, "job_level": None, "job_function": None}

        info = data.get("jobPostingInfo", {})
        raw_html = info.get("jobDescription")
        from ..utils import strip_html

        job_level = self._extract_field_from_html(raw_html, "Employment Type")
        job_function = self._extract_field_from_html(raw_html, "Job Family")

        return {
            "description": strip_html(raw_html),
            "job_type": info.get("timeType"),
            "job_level": job_level,
            "job_function": job_function,
        }