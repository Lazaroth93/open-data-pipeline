import json
from datetime import date
from pathlib import Path

import pytest

from open_data_pipeline.boe import (
    BoeClient,
    BoeNotFoundError,
    BoeResponseError,
    BoeUpstreamError,
    parse_daily_summary,
)

FIXTURE = Path(__file__).parent / "fixtures" / "boe-sumario-20261202.json"
PUBLICATION_DATE = date(2026, 12, 2)


def load_fixture() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_parses_real_world_fixture_and_preserves_provenance() -> None:
    summary = parse_daily_summary(load_fixture(), PUBLICATION_DATE)

    assert summary.publication == "BOE"
    assert summary.publication_date == PUBLICATION_DATE
    assert len(summary.records) == 1
    record = summary.records[0]
    assert record.identifier.startswith("BOE-A-")
    assert record.title
    assert record.source_url.startswith("https://www.boe.es/")
    assert record.section_code == "2A"
    assert record.department_name
    assert record.heading == "Nombramientos"


def test_accepts_single_object_for_repeated_boe_item() -> None:
    payload = load_fixture()
    heading = payload["data"]["sumario"]["diario"][0]["seccion"][0]["departamento"][0][
        "epigrafe"
    ][0]
    heading["item"] = heading["item"][0]

    summary = parse_daily_summary(payload, PUBLICATION_DATE)
    assert len(summary.records) == 1


def test_rejects_mismatched_requested_date() -> None:
    with pytest.raises(BoeResponseError, match="for requested date"):
        parse_daily_summary(load_fixture(), date(2026, 12, 1))


def test_rejects_invalid_upstream_shape() -> None:
    with pytest.raises(BoeResponseError, match="data.sumario metadata"):
        parse_daily_summary({"status": {"code": "200"}}, PUBLICATION_DATE)


def test_raises_for_upstream_not_found_status() -> None:
    with pytest.raises(BoeNotFoundError):
        parse_daily_summary({"status": {"code": "404"}}, PUBLICATION_DATE)


def test_raises_for_other_upstream_status() -> None:
    with pytest.raises(BoeUpstreamError, match="503"):
        parse_daily_summary({"status": {"code": "503"}}, PUBLICATION_DATE)


def test_client_constructs_date_url_and_parses_response(monkeypatch) -> None:
    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return None

        def read(self):
            return FIXTURE.read_bytes()

    observed = {}

    def fake_urlopen(request, timeout):
        observed["url"] = request.full_url
        observed["accept"] = request.get_header("Accept")
        observed["timeout"] = timeout
        return FakeResponse()

    monkeypatch.setattr("open_data_pipeline.boe.urlopen", fake_urlopen)
    result = BoeClient(timeout_seconds=4).get_daily_summary(PUBLICATION_DATE)

    assert observed == {
        "url": "https://www.boe.es/datosabiertos/api/boe/sumario/20261202",
        "accept": "application/json",
        "timeout": 4,
    }
    assert len(result.records) == 1


def test_client_converts_http_errors(monkeypatch) -> None:
    from urllib.error import HTTPError

    def fake_urlopen(*_, **__):
        raise HTTPError("https://www.boe.es/", 404, "Not found", {}, None)

    monkeypatch.setattr("open_data_pipeline.boe.urlopen", fake_urlopen)
    with pytest.raises(BoeNotFoundError):
        BoeClient().get_daily_summary(PUBLICATION_DATE)


def test_client_rejects_non_positive_timeout() -> None:
    with pytest.raises(ValueError, match="greater than zero"):
        BoeClient(timeout_seconds=0)
