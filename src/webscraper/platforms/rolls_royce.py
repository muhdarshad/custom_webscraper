"""Rolls-Royce careers API scraper."""

import re
import time
import unicodedata
from datetime import date, timedelta
from typing import Any

import requests

from ..config import HEADERS, REQUEST_DELAY
from ..utils import strip_html


class RollsRoycePlatform:
    """Scraper for Rolls-Royce's public careers application."""

    def fetch_jobs(self, site_config: dict[str, Any], max_results: int | None = None) -> list[dict[str, Any]]:
        session = requests.Session()
        session.headers.update(HEADERS)
        token = self._get_token(session, site_config)
        api_headers = {"Authorization": f"Bearer {token}", "Origin": site_config["origin"], "Content-Type": "application/json"}
        cutoff = date.today() - timedelta(days=site_config["posted_within_days"]) if site_config.get("posted_within_days") else None
        results, page = [], 1

        while True:
            response = session.post(site_config["api_url"], params={"page": page, "perPage": site_config.get("page_size", 50)}, headers=api_headers, json={}, timeout=20)
            response.raise_for_status()
            data = response.json()
            jobs = data.get("jobs", [])
            if not jobs:
                break

            page_dates = []
            for raw in jobs:
                posted = self._parse_date(raw.get("postingDate"))
                if posted:
                    page_dates.append(posted)
                if site_config.get("country_filter") and (raw.get("primaryCountry") or "").casefold() != site_config["country_filter"].casefold():
                    continue
                if cutoff and (not posted or posted < cutoff):
                    continue
                results.append(self.normalize_job(raw, site_config))
                if max_results and len(results) >= max_results:
                    return results[:max_results]

            meta = data.get("meta", {})
            print(f"  [{site_config['company']}] fetched page {page} / {meta.get('totalPages', '?')}")
            if page >= meta.get("totalPages", page) or (cutoff and page_dates and max(page_dates) < cutoff):
                break
            page += 1
            time.sleep(REQUEST_DELAY)

        return results

    @staticmethod
    def _get_token(session: requests.Session, site_config: dict[str, Any]) -> str:
        response = session.get(site_config["token_url"], timeout=20)
        response.raise_for_status()
        token = session.cookies.get("jwtKey")
        if not token:
            raise RuntimeError("Rolls-Royce careers site did not issue an API token")
        return token

    def normalize_job(self, raw_job: dict[str, Any], site_config: dict[str, Any]) -> dict[str, Any]:
        city, country = raw_job.get("primaryCity"), raw_job.get("primaryCountry")
        requisition = raw_job.get("jobRequisitionId")
        slug = self._slug(raw_job.get("jobTitle") or "job")
        return {
            "id": requisition or str(raw_job.get("id")),
            "job_url": f"{site_config['detail_base_url'].rstrip('/')}/{slug}/{requisition}",
            "title": raw_job.get("jobTitle"),
            "company": site_config["company"],
            "location": ", ".join(filter(None, (city, country))),
            "date_posted": (raw_job.get("postingDate") or "")[:10] or None,
            "job_type": raw_job.get("employmentTypeDesc") or raw_job.get("jobTypeDesc"),
            "job_level": raw_job.get("seniorityDesc"),
            "job_function": raw_job.get("departmentDesc") or raw_job.get("department"),
            "description": strip_html(raw_job.get("jobDescription")),
            "company_industry": site_config.get("company_industry"),
            "skills": None,
            "search_term": site_config.get("search_term", ""),
        }

    @staticmethod
    def _parse_date(value: str | None) -> date | None:
        try:
            return date.fromisoformat((value or "")[:10])
        except ValueError:
            return None

    @staticmethod
    def _slug(value: str) -> str:
        value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode().lower()
        return re.sub(r"[^a-z0-9]+", "-", value).strip("-")

