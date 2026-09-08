from unittest.mock import Mock

from src.webscraper import pipeline


def test_pipeline_continues_after_one_portal_fails(monkeypatch):
    failed = Mock()
    failed.fetch_jobs.side_effect = RuntimeError("temporary portal failure")
    working = Mock()
    working.fetch_jobs.return_value = [{"id": "ok", "title": "Analyst"}]

    monkeypatch.setattr(pipeline, "WORKDAY_SITES", [{"company": "Broken Portal"}])
    monkeypatch.setattr(
        pipeline,
        "OTHER_SITES",
        [{"company": "Working Portal", "platform": "working"}],
    )
    monkeypatch.setattr(
        pipeline,
        "get_platform",
        lambda name: failed if name == "workday" else working,
    )

    result = pipeline.run_pipeline(enrich=False, extract_skills=False)

    assert result["id"].tolist() == ["ok"]
    working.fetch_jobs.assert_called_once()
