from __future__ import annotations

import json
from unittest.mock import patch

from typer.testing import CliRunner

from grantradar.cli import app
from llm_ladder.digest import LensResult


runner = CliRunner()


def _opportunity() -> dict:
    return {"id": "GRANT-1", "title": "Cancer Research", "agency": "NIH", "open_date": "2026-01-01", "close_date": "2026-06-01", "status": "posted", "source": "grants.gov"}


def _award(source: str) -> dict:
    return {"award_id": "AWARD-1", "agency": "NIH", "fiscal_year": 2025, "amount": 10.0, "pi_name": "Ada", "org_name": "Example U", "title": "Cancer Research", "source": source}


def test_search_json_calls_client_and_lens():
    lens = LensResult(consensus=["Strong fit"], lens_verdict="Best match")
    with patch("grantradar.cli.search_opportunities", return_value=[_opportunity()]) as client, patch("grantradar.cli.run_match", return_value=lens) as match:
        result = runner.invoke(app, ["search", "cancer", "--json"])

    assert result.exit_code == 0
    assert client.call_args.args == ("cancer",)
    assert match.call_args.args[0] == "cancer"
    assert match.call_args.args[1][0].id == "GRANT-1"
    assert json.loads(result.stdout)["match_result"]["lens_verdict"] == "Best match"


def test_history_calls_both_clients_and_lens():
    lens = LensResult(consensus=["NIH funds this"], lens_verdict="NIH is the strongest pattern")
    with patch("grantradar.cli.search_nih_awards", return_value=[_award("NIH RePORTER")]) as nih, patch("grantradar.cli.search_nsf_awards", return_value=[_award("NSF Awards")]) as nsf, patch("grantradar.cli.run_funder_history", return_value=lens) as history:
        result = runner.invoke(app, ["history", "cancer"])

    assert result.exit_code == 0
    assert nih.call_args.args == ("cancer",)
    assert nsf.call_args.args == ("cancer",)
    assert len(history.call_args.args[1]) == 2
    assert "NIH is the strongest pattern" in result.stdout
