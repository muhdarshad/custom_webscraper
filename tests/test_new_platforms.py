from unittest.mock import Mock

from bs4 import BeautifulSoup

from src.webscraper.platforms import get_platform
from src.webscraper.platforms.bmw import BMWPlatform
from src.webscraper.platforms.bosch import BoschPlatform
from src.webscraper.platforms.rolls_royce import RollsRoycePlatform


def test_platforms_are_registered():
    assert all(get_platform(name) for name in ("bmw", "rolls_royce", "bosch"))


def test_bmw_listing_and_detail_parsing():
    wrapper = BeautifulSoup('''
      <div class="grp-jobfinder__wrapper" data-job-id="196059">
        <a class="grp-jobfinder__link-jobdescription" href="/en/jobfinder/job-description-copy.196059.html"></a>
        <div class="grp-jobfinder-cell-refno" data-job-title="Analyst" data-job-location="Munich"
          data-job-field="Finance" data-posting-date="20260907" data-job-type="Full-time">196059</div>
      </div>''', "html.parser").div
    raw = BMWPlatform._parse_listing(wrapper)
    assert raw["id"] == "196059"
    assert raw["job_url"].endswith("196059.html")

    response = Mock(text='''
      <h1><span class="cmp-title__text-title1">Analyst</span></h1>
      <div itemprop="addressLocality">Munich</div><div itemprop="addressRegion">Germany</div>
      <div itemprop="datePosted">20260907</div><div itemprop="description"><p>Build reports.</p></div>
      <div class="grp-jobdescription__jobid">196059</div><div class="grp-jobdescription__jobField">Finance</div>
      <div class="grp-jobdescription__jobType">Full-time</div><div itemprop="industry">Automotive</div>''')
    response.raise_for_status = Mock()
    session = Mock()
    session.headers = {}
    session.get.return_value = response
    detail = BMWPlatform().fetch_job_detail(raw["job_url"], session)
    assert detail["_country"] == "Germany"
    assert detail["description"] == "Build reports."
    assert session.get.call_args.args[0].endswith("196059.content.html")


def test_rolls_royce_normalization_and_token_bootstrap():
    config = {"company": "Rolls-Royce", "detail_base_url": "https://careers.rolls-royce.com/de/stellenangebote", "company_industry": "Aerospace"}
    raw = {
        "jobRequisitionId": "JR1", "jobTitle": "Prüf Ingenieur (m/w/d)", "primaryCity": "Berlin",
        "primaryCountry": "Germany", "postingDate": "2026-09-07T00:00:00Z", "jobDescription": "<p>Test engines.</p>",
        "employmentTypeDesc": "Full time", "departmentDesc": "Engineering", "seniorityDesc": "Professional",
    }
    job = RollsRoycePlatform().normalize_job(raw, config)
    assert job["description"] == "Test engines."
    assert job["job_url"].endswith("/pruf-ingenieur-m-w-d/JR1")

    session = Mock()
    session.cookies.get.return_value = "fresh-token"
    session.get.return_value.raise_for_status = Mock()
    assert RollsRoycePlatform._get_token(session, {"token_url": "https://example.test/bootstrap"}) == "fresh-token"


def test_bosch_normalization_and_detail(monkeypatch):
    config = {
        "company": "Bosch", "detail_base_url": "https://jobs.bosch.com/en/job", "detail_api_url": "https://api.test/jobs",
        "api_token": "public-client-token", "company_industry": "Engineering", "language": "en",
    }
    raw = {
        "refNumber": "REF1", "jobUrl": "REF1-data-analyst", "name": "Data Analyst", "releasedDate": "2026-09-07T10:00:00Z",
        "location": {"country": "de", "city": "Stuttgart"}, "function": {"label": "Analytics"},
        "positionType": {"valueLabel": "Professional"}, "working_hours": {"valueLabel": "Full-time"},
    }
    job = BoschPlatform().normalize_job(raw, config)
    assert job["id"] == "REF1"
    assert job["location"] == "Stuttgart, Germany"

    response = Mock()
    response.raise_for_status = Mock()
    response.json.return_value = [{
        "defaultJobAd": True, "refNumber": "REF1", "name": "Data Analyst", "releasedDate": "2026-09-07T10:00:00Z",
        "location": {"fullLocation": "Stuttgart, Germany"}, "typeOfEmployment": {"label": "Full-time"},
        "experienceLevel": {"label": "Professional"}, "function": {"label": "Analytics"}, "industry": {"label": "Automotive"},
        "jobAd": {"sections": {"jobDescription": {"text": "<p>Build dashboards.</p>"}, "qualifications": {"text": "<p>Know SQL.</p>"}}},
    }]
    monkeypatch.setattr("src.webscraper.platforms.bosch.requests.get", Mock(return_value=response))
    detail = BoschPlatform().fetch_job_detail(job["job_url"], config)
    assert detail["description"] == "Build dashboards. Know SQL."
    assert detail["location"] == "Stuttgart, Germany"
