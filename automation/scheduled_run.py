#!/usr/bin/env python
"""Cloud-scheduled scraper run with daily de-duplication and Telegram delivery."""

from __future__ import annotations

import argparse
import html
import os
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit
from zoneinfo import ZoneInfo

import pandas as pd
import requests

from job_ranker_v2 import INTERESTED_REGEX, export_excel, rank_dataframe
from src.webscraper.config import COLUMNS
from src.webscraper.pipeline import run_pipeline


LOCAL_TZ = ZoneInfo("Europe/Berlin")
STATE_RETENTION_DAYS = 30
STATE_COLUMNS = COLUMNS + ["source", "source_site"]
TELEGRAM_MESSAGE_LIMIT = 3900


def _clean(value) -> str:
    if value is None or pd.isna(value):
        return ""
    return str(value).strip()


def job_key(row: pd.Series) -> str:
    """Stable per-posting key for same-day automation de-duplication."""
    source_site = _clean(row.get("source_site")).casefold()
    job_id = _clean(row.get("id"))
    if job_id:
        return f"id:{source_site}:{job_id}"

    url = _clean(row.get("job_url"))
    if url:
        parsed = urlsplit(url)
        canonical = urlunsplit((parsed.scheme.casefold(), parsed.netloc.casefold(), parsed.path.rstrip("/"), "", ""))
        return f"url:{canonical}"

    fallback = "|".join(
        _clean(row.get(field)).casefold()
        for field in ("title", "company", "location", "date_posted")
    )
    return f"fallback:{fallback}"


def only_local_day(df: pd.DataFrame, local_day: date) -> pd.DataFrame:
    """Keep only jobs whose known publication date is the requested Berlin-local day."""
    if df.empty:
        return df.copy()

    date_match = pd.Series(False, index=df.index)
    if "date_posted" in df:
        dates = pd.to_datetime(df["date_posted"], errors="coerce")
        date_match |= dates.dt.date.eq(local_day)

    timestamp_match = pd.Series(False, index=df.index)
    if "posted_at" in df:
        timestamps = pd.to_datetime(df["posted_at"], errors="coerce", utc=True)
        timestamp_match |= timestamps.dt.tz_convert(LOCAL_TZ).dt.date.eq(local_day)

    return df.loc[date_match | timestamp_match].copy().reset_index(drop=True)


def normalize_state_frame(df: pd.DataFrame) -> pd.DataFrame:
    normalized = df.copy()
    for column in STATE_COLUMNS:
        if column not in normalized:
            normalized[column] = None
    return normalized.reindex(columns=STATE_COLUMNS)


def load_state(state_file: Path) -> pd.DataFrame:
    if not state_file.exists():
        return pd.DataFrame(columns=STATE_COLUMNS)
    return normalize_state_frame(pd.read_csv(state_file))


def merge_discovered(existing: pd.DataFrame, current: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (all jobs discovered today, jobs never observed by an earlier scheduled run)."""
    existing = normalize_state_frame(existing)
    current = normalize_state_frame(current)

    existing_keys = set(existing.apply(job_key, axis=1)) if not existing.empty else set()
    current_keys = current.apply(job_key, axis=1) if not current.empty else pd.Series(dtype=str)
    new = current.loc[~current_keys.isin(existing_keys)].copy().reset_index(drop=True)

    combined = pd.concat([existing, current], ignore_index=True)
    if not combined.empty:
        combined["_automation_key"] = combined.apply(job_key, axis=1)
        combined = combined.drop_duplicates("_automation_key", keep="last").drop(columns="_automation_key")
    return combined.reset_index(drop=True), new


def prune_old_state(state_dir: Path, local_day: date) -> None:
    cutoff = local_day - timedelta(days=STATE_RETENTION_DAYS)
    for path in state_dir.glob("????-??-??.csv"):
        try:
            file_day = date.fromisoformat(path.stem)
        except ValueError:
            continue
        if file_day < cutoff:
            path.unlink()


def _telegram_request(method: str, token: str, **kwargs):
    response = requests.post(f"https://api.telegram.org/bot{token}/{method}", timeout=60, **kwargs)
    response.raise_for_status()
    payload = response.json()
    if not payload.get("ok"):
        raise RuntimeError(f"Telegram {method} failed: {payload}")
    return payload


def send_document(token: str, chat_id: str, path: Path, caption: str) -> None:
    with path.open("rb") as handle:
        _telegram_request(
            "sendDocument",
            token,
            data={"chat_id": chat_id, "caption": caption},
            files={"document": (path.name, handle, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        )


def _interested_blocks(ranked: pd.DataFrame) -> list[str]:
    blocks = []
    for index, row in ranked.iterrows():
        title = _clean(row.get("title"))
        if not INTERESTED_REGEX.search(title):
            continue
        company = _clean(row.get("company"))
        location = _clean(row.get("location"))
        posted = _clean(row.get("posted_at")) or _clean(row.get("date_posted"))
        score = row.get("total_score")
        score_text = f"{float(score):.1f}/80" if score is not None and not pd.isna(score) else ""
        url = _clean(row.get("job_url"))
        details = " · ".join(filter(None, (html.escape(company), html.escape(location))))
        meta = " · ".join(filter(None, (f"Score {score_text}" if score_text else "", f"Posted {html.escape(posted)}" if posted else "")))
        link = f'<a href="{html.escape(url, quote=True)}">Open job</a>' if url else ""
        blocks.append(
            f"<b>{index + 1}. {html.escape(title)}</b>\n"
            + (f"{details}\n" if details else "")
            + (f"{meta}\n" if meta else "")
            + link
        )
    return blocks


def _chunk_blocks(header: str, blocks: list[str]) -> list[str]:
    if not blocks:
        return [header + "\n\nNo likely interested jobs in this run."]
    chunks, current = [], header
    for block in blocks:
        candidate = current + "\n\n" + block
        if len(candidate) > TELEGRAM_MESSAGE_LIMIT and current != header:
            chunks.append(current)
            current = header + "\n\n" + block
        else:
            current = candidate
    chunks.append(current)
    return chunks


def send_interested_message(token: str, chat_id: str, ranked: pd.DataFrame, mode: str, local_day: date) -> None:
    label = "Full-day digest" if mode == "daily" else "New jobs"
    header = f"<b>{label} — likely interested — {local_day.isoformat()}</b>"
    for chunk in _chunk_blocks(header, _interested_blocks(ranked)):
        _telegram_request(
            "sendMessage",
            token,
            data={"chat_id": chat_id, "text": chunk, "parse_mode": "HTML", "disable_web_page_preview": "true"},
        )


def rank_frame(df: pd.DataFrame, run_dir: Path) -> pd.DataFrame:
    input_csv = run_dir / "rank_input.csv"
    normalize_state_frame(df).to_csv(input_csv, index=False)
    # Empty directory prevents the manual ranker's previous-workbook de-duplication from affecting automation.
    history_dir = run_dir / "isolated_rank_history"
    history_dir.mkdir(parents=True, exist_ok=True)
    return rank_dataframe(input_csv, history_dir)


def run(mode: str, state_dir: Path, run_dir: Path, token: str, chat_id: str) -> None:
    now = datetime.now(LOCAL_TZ)
    local_day = now.date()
    state_dir.mkdir(parents=True, exist_ok=True)
    run_dir.mkdir(parents=True, exist_ok=True)
    state_file = state_dir / f"{local_day.isoformat()}.csv"

    raw_csv = run_dir / "scraped.csv"
    scraped = run_pipeline(
        enrich=True,
        extract_skills=True,
        output_path=raw_csv,
        workers=4,
        include_ls=True,
        progress=False,
    )
    today = only_local_day(scraped, local_day)
    existing = load_state(state_file)
    discovered, new_jobs = merge_discovered(existing, today)
    to_rank = discovered if mode == "daily" else new_jobs
    ranked = rank_frame(to_rank, run_dir)

    label = "full-day" if mode == "daily" else "incremental"
    if ranked.empty:
        _telegram_request(
            "sendMessage",
            token,
            data={
                "chat_id": chat_id,
                "text": f"{local_day.isoformat()} {label}: no ranked jobs to send.",
            },
        )
    else:
        workbook = run_dir / f"ranked_jobs_{local_day.isoformat()}_{now:%H%M}_{label}.xlsx"
        export_excel(ranked, workbook)
        caption = f"{local_day.isoformat()} {label} ranked jobs — {len(ranked)} jobs"
        send_document(token, chat_id, workbook, caption)
        send_interested_message(token, chat_id, ranked, mode, local_day)

    # Persist state only after Telegram delivery succeeds. A failed delivery is retried next run.
    normalize_state_frame(discovered).to_csv(state_file, index=False)
    prune_old_state(state_dir, local_day)


def main() -> None:
    parser = argparse.ArgumentParser(description="Scheduled job scraper with Telegram delivery")
    parser.add_argument("--mode", choices=("incremental", "daily"), required=True)
    parser.add_argument("--state-dir", required=True)
    parser.add_argument("--run-dir", default="automation_run")
    args = parser.parse_args()

    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        raise RuntimeError("TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID must be configured as GitHub Actions secrets")

    run(args.mode, Path(args.state_dir), Path(args.run_dir), token, chat_id)


if __name__ == "__main__":
    main()
