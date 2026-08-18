from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
import requests

from grantradar.nih_reporter_client import NIHReporterError, search_awards

FIXTURE = Path(__file__).parent / "fixtures" / "nih_reporter_search_response.json"


def _fake_response(status_code: int, json_body: dict):
    resp = Mock()
    resp.status_code = status_code
    resp.json.return_value = json_body
    resp.text = str(json_body)
    return resp


@patch("grantradar.nih_reporter_client.requests.post")
def test_search_awards_parses_fixture(mock_post):
    mock_post.return_value = _fake_response(200, json.loads(FIXTURE.read_text()))

    result = search_awards("lung cancer", fiscal_years=[2026], limit=999)

    assert result[0] == {
        "award_id": "5P30CA015704-51", "agency": "NIH", "fiscal_year": 2026, "amount": 401412,
        "pi_name": "HOUGHTON, A MCGARRY", "org_name": "FRED HUTCHINSON CANCER CENTER", "title": "Lung Cancer", "source": "NIH RePORTER",
    }
    assert mock_post.call_args.kwargs == {"json": {"criteria": {"advanced_text_search": {"search_field": "all", "search_text": "lung cancer"}, "fiscal_years": [2026]}, "offset": 0, "limit": 500}, "timeout": 10}


@patch("grantradar.nih_reporter_client.requests.post")
def test_search_awards_raises_on_non_200(mock_post):
    mock_post.return_value = _fake_response(500, {})
    with pytest.raises(NIHReporterError):
        search_awards("cancer")


@patch("grantradar.nih_reporter_client.requests.post", side_effect=requests.RequestException("offline"))
def test_search_awards_raises_on_request_error(mock_post):
    with pytest.raises(NIHReporterError):
        search_awards("cancer")


@pytest.mark.network
def test_search_awards_live():
    assert isinstance(search_awards("cancer", limit=1), list)
