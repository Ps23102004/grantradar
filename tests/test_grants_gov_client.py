from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
import requests

from grantradar.grants_gov_client import GRANTS_GOV_URL, GrantsGovError, search_opportunities

FIXTURE = Path(__file__).parent / "fixtures" / "grants_gov_search2_response.json"


def _fake_response(status_code: int, json_body: dict):
    resp = Mock()
    resp.status_code = status_code
    resp.json.return_value = json_body
    resp.text = str(json_body)
    return resp


@patch("grantradar.grants_gov_client.requests.post")
def test_search_opportunities_parses_fixture(mock_post):
    mock_post.return_value = _fake_response(200, json.loads(FIXTURE.read_text()))

    result = search_opportunities("cancer")

    assert result[0] == {
        "id": "359855", "title": "Advanced Development of Informatics Technologies for Cancer Research and Management (U24 Clinical Trial Optional)",
        "agency": "HHS-NIH11", "open_date": "05/21/2026", "close_date": "10/19/2026", "status": "posted", "source": "grants.gov",
    }
    assert mock_post.call_args.kwargs == {"json": {"keyword": "cancer", "oppStatuses": "forecasted|posted", "rows": 25}, "timeout": 10}


@patch("grantradar.grants_gov_client.requests.post")
def test_search_opportunities_raises_on_non_200(mock_post):
    mock_post.return_value = _fake_response(500, {})
    with pytest.raises(GrantsGovError):
        search_opportunities("cancer")


@patch("grantradar.grants_gov_client.requests.post", side_effect=requests.RequestException("offline"))
def test_search_opportunities_raises_on_request_error(mock_post):
    with pytest.raises(GrantsGovError):
        search_opportunities("cancer")


@pytest.mark.network
def test_search_opportunities_live():
    assert isinstance(search_opportunities("cancer", rows=1), list)
