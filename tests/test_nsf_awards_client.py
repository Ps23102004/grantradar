from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
import requests

from grantradar.nsf_awards_client import NSFAwardsError, search_awards

FIXTURE = Path(__file__).parent / "fixtures" / "nsf_awards_response.json"


def _fake_response(status_code: int, json_body: dict):
    resp = Mock()
    resp.status_code = status_code
    resp.json.return_value = json_body
    resp.text = str(json_body)
    return resp


@patch("grantradar.nsf_awards_client.requests.get")
def test_search_awards_parses_fixture(mock_get):
    mock_get.return_value = _fake_response(200, json.loads(FIXTURE.read_text()))

    result = search_awards("digital twins", rpp=99)

    assert result[0] == {
        "award_id": "2625744", "agency": "NSF", "fiscal_year": 2026, "amount": 247931.0,
        "pi_name": "Zirui Zhang", "org_name": "Worcester Polytechnic Institute", "title": "Collaborative Research: FDT-BioTech: Mathematical Foundations of Adaptable Digital Twins for Glioblastoma", "source": "NSF Awards",
    }
    assert mock_get.call_args.kwargs == {"params": {"keyword": "digital twins", "rpp": 25, "printFields": "id,title,fundsObligatedAmt,startDate,fundProgramName,piFirstName,piLastName,awardeeName"}, "timeout": 10}


@patch("grantradar.nsf_awards_client.requests.get")
def test_search_awards_raises_on_non_200(mock_get):
    mock_get.return_value = _fake_response(500, {})
    with pytest.raises(NSFAwardsError):
        search_awards("cancer")


@patch("grantradar.nsf_awards_client.requests.get", side_effect=requests.RequestException("offline"))
def test_search_awards_raises_on_request_error(mock_get):
    with pytest.raises(NSFAwardsError):
        search_awards("cancer")


@pytest.mark.network
def test_search_awards_live():
    assert isinstance(search_awards("cancer", rpp=1), list)
