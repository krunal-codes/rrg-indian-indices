"""Evidence-boundary checks: reject wrong issuers and preserve unavailable states."""
import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from dvmg_pilot import amount_in_crore, filing_rows, normalize_record, parse_exchange_time, valid_artifact_url


def test_exchange_clocks_preserve_india_offset_and_unknowns():
    assert parse_exchange_time("24-Jul-2026 18:33:13") == "2026-07-24T18:33:13+05:30"
    assert parse_exchange_time(None) is None
    with pytest.raises(ValueError):
        parse_exchange_time("2026-07-24")


def test_metadata_does_not_accept_wrong_company_or_claim_financial_validation():
    row = {"symbol": "APARINDS", "broadcast_Date": "24-Jul-2026 18:33:13",
           "creation_Date": "24-Jul-2026 18:34:26", "pdf_attach": "https://nsearchives.nseindia.in/corporate/null"}
    result = normalize_record(row, "APARINDS")
    assert result["pdf_url"] is None
    assert result["financial_values_validated"] is False
    assert result["broadcast_at"] != result["disseminated_at"]
    with pytest.raises(ValueError):
        normalize_record(row, "KEI")


def test_malformed_results_and_placeholder_links_do_not_become_evidence():
    with pytest.raises(ValueError):
        filing_rows({"data": "unavailable"})
    assert filing_rows({"data": []}) == []
    assert valid_artifact_url("https://nsearchives.nseindia.com/corporate/xbrl/-") is None
    assert valid_artifact_url("https://unrelated.example/filing.xml") is None


def test_units_missingness_sign_and_invalid_denominators_are_not_silently_changed():
    assert amount_in_crore("37,764.18", "INR million") == "3776.418"
    assert amount_in_crore("6,59,106.00", "INR lakh") == "6591.0600"
    assert amount_in_crore("(322.13)", "INR million") == "-32.213"
    assert amount_in_crore("—", "INR crore") is None
    assert amount_in_crore("0", "INR crore") == "0"
    with pytest.raises(ValueError):
        amount_in_crore("116.37", "EPS")
    with pytest.raises(ValueError):
        amount_in_crore("NaN", "INR crore")


def test_legacy_disclosure_clock_gap_is_retained_and_not_backdated():
    result = normalize_record({"symbol": "DHFL", "broadCastDate": "07-Jun-2021 00:06:49",
                               "exchdisstime": "16-Jun-2021 17:33:41"}, "DHFL", legacy=True)
    assert result["clock_gap_seconds"] == 840412
    assert result["conservative_metadata_available_at"] == "2021-06-16T17:33:41+05:30"


def test_access_refusal_stops_same_host_without_blocking_independent_issuer(monkeypatch, tmp_path):
    import json
    import urllib.error
    import dvmg_pilot
    catalog = tmp_path / "catalog.json"
    catalog.write_text(json.dumps({"artifacts": [
        {"id": "blocked", "url": "https://blocked.example/one.pdf"},
        {"id": "same-host", "url": "https://blocked.example/two.pdf"},
        {"id": "other", "url": "https://issuer.example/source.pdf"}]}))
    calls = []
    class FixtureResponse:
        status = 200
        url = "https://issuer.example/source.pdf"
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def read(self, size): return b"%PDF-1.7\ntransport-test-fixture-only"
    def fetch(url, **kwargs):
        calls.append(url)
        if "blocked.example" in url:
            raise urllib.error.HTTPError(url, 403, "Forbidden", {}, None)
        return FixtureResponse()
    monkeypatch.setattr(dvmg_pilot, "ROOT", tmp_path)
    monkeypatch.setattr(dvmg_pilot, "RAW", tmp_path / "raw")
    monkeypatch.setattr(dvmg_pilot, "REPORTS", tmp_path / "reports")
    monkeypatch.setattr(dvmg_pilot.urllib.request, "urlopen", fetch)
    monkeypatch.setattr(dvmg_pilot.time, "sleep", lambda _: None)
    report = dvmg_pilot.collect_artifacts(catalog)
    assert len(calls) == 2
    assert [r["status"] for r in report["artifacts"]] == ["unavailable", "not_attempted_access_stop", "original_pdf_preserved"]
