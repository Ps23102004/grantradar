from __future__ import annotations

from unittest.mock import patch

import pytest

from grantradar.match import MATCH_CHAIN_TAG, MatchError, run_match
from grantradar.models import Opportunity
from llm_ladder.digest import LensResult


def _opportunity() -> Opportunity:
    return Opportunity(
        id="GRANT-123",
        title="Neural Interfaces Initiative",
        agency="NIH",
        open_date="2026-01-01",
        close_date="2026-06-01",
        status="posted",
        source="grants.gov",
    )


def test_run_match_builds_prompt_and_delegates_to_lens_core():
    expected = LensResult(note="mocked")
    with patch("grantradar.match._run_lens_core", return_value=expected) as core:
        result = run_match(
            "adaptive brain-computer interfaces",
            [_opportunity()],
            models=["model-a", "model-b"],
        )

    assert result is expected
    args = core.call_args.args
    assert args[0] == ["model-a", "model-b"]
    assert "adaptive brain-computer interfaces" in args[1]
    assert "GRANT-123" in args[1]
    assert args[3] == MATCH_CHAIN_TAG


def test_run_match_unknown_chain_raises_match_error():
    with pytest.raises(MatchError, match="chain 'missing' not found"):
        run_match("adaptive brain-computer interfaces", [_opportunity()], chain="missing")
