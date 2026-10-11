from datetime import date

import pandas as pd

from automation.scheduled_run import job_key, merge_discovered, only_local_day


def _frame(rows):
    return pd.DataFrame(rows)


def test_job_key_prefers_source_and_id():
    row = pd.Series({"source_site": "LS / linkedin", "id": "123", "job_url": "https://example.test/job/123?tracking=x"})
    assert job_key(row) == "id:ls / linkedin:123"


def test_job_key_canonicalizes_url_when_id_missing():
    row = pd.Series({"source_site": "CS / Example", "id": None, "job_url": "https://Example.test/job/abc/?tracking=x#section"})
    assert job_key(row) == "url:https://example.test/job/abc"


def test_merge_discovered_returns_only_unseen_jobs():
    existing = _frame([
        {"id": "1", "source_site": "CS / Example", "title": "First"},
    ])
    current = _frame([
        {"id": "1", "source_site": "CS / Example", "title": "First updated"},
        {"id": "2", "source_site": "CS / Example", "title": "Second"},
    ])

    discovered, new = merge_discovered(existing, current)

    assert set(discovered["id"].dropna().astype(str)) == {"1", "2"}
    assert new["id"].astype(str).tolist() == ["2"]
    assert discovered.loc[discovered["id"].astype(str) == "1", "title"].iloc[0] == "First updated"


def test_only_local_day_uses_date_posted_and_exact_timestamp():
    jobs = _frame([
        {"id": "date", "date_posted": "2026-10-11", "posted_at": None},
        {"id": "utc-next", "date_posted": "2026-10-10", "posted_at": "2026-10-10T22:30:00Z"},
        {"id": "old", "date_posted": "2026-10-10", "posted_at": None},
        {"id": "unknown", "date_posted": None, "posted_at": None},
    ])

    filtered = only_local_day(jobs, date(2026, 10, 11))

    assert set(filtered["id"]) == {"date", "utc-next"}
