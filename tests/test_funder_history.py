from __future__ import annotations

from unittest.mock import patch

import pytest

from grantradar.funder_history import FUNDER_CHAIN_TAG, FunderHistoryError, run_funder_history
from grantradar.models import AwardRecord
from llm_ladder.digest import LensResult


def _award() -> AwardRecord:
    return AwardRecord(
        award_id="R01-123",
        agency="NIH",
        fiscal_year=2025,
        amount=750_000.0,
        pi_name="Ada Lovelace",
        org_name="Example University",
        title="Adaptive Neural Interfaces",
        source="NIH RePORTER",
    )


def test_run_funder_history_builds_prompt_and_delegates_to_lens_core():
    expected = LensResult(note="mocked")
    with patch("grantradar.funder_history._run_lens_core", return_value=expected) as core:
        result = run_funder_history(
            "adaptive brain-computer interfaces",
            [_award()],
            models=["model-a", "model-b"],
        )

    assert result is expected
    args = core.call_args.args
    assert args[0] == ["model-a", "model-b"]
    assert "adaptive brain-computer interfaces" in args[1]
    assert "R01-123" in args[1]
    assert args[3] == FUNDER_CHAIN_TAG


def test_run_funder_history_unknown_chain_raises_domain_error():
    with pytest.raises(FunderHistoryError, match="chain 'missing' not found"):
        run_funder_history("adaptive brain-computer interfaces", [_award()], chain="missing")
