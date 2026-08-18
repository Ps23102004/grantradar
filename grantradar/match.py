"""Grant-opportunity matching through llm-ladder's shared lens engine."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from llm_ladder.config import ChainConfig, load_chains
from llm_ladder.digest import (
    LensResult,
    LensTake,
    ProgressFn,
    _answered_takes,
    _run_lens_core,
)
from llm_ladder.ledger import Ledger
from grantradar.models import Opportunity

MATCH_CHAIN_TAG = "match"
CHAINS_PATH = Path(__file__).parent.parent / "chains.yaml"


class MatchError(ValueError):
    """Raised when the configured matching chain cannot be used."""


def match_lens_prompt(material: str) -> str:
    """Build the prompt given independently to every matching model."""
    return (
        "Evaluate the grant opportunities below against the stated research "
        "area. Give YOUR OWN ranked list, scoring each opportunity from 0 to "
        "100 for relevance. For every score, briefly explain the topical fit, "
        "the agency fit, and any eligibility or status caveat visible in the "
        "provided data. Rank strongest matches first, use opportunity IDs so "
        "the results are unambiguous, and do not invent missing details.\n\n"
        f"{material}"
    )


def match_judge_prompt(takes: list[LensTake]) -> str:
    """Build the reconciliation prompt for the models' independent rankings."""
    answered = _answered_takes(takes)
    labeled = "\n\n".join(f"[{take.model}]: {take.take}" for take in answered)
    return (
        f"Here are {len(answered)} models' independent grant rankings and "
        "relevance scores for the same research area. Compare them.\n\n"
        f"{labeled}\n\n"
        "Start with exactly one line: 'VERDICT: X of N models agree that "
        "<opportunity ID and title> is the strongest match'. Then a "
        "'CONSENSUS:' heading with '-' bullets for the ranking, relevance "
        "scores, and reasons the models broadly agree on. Then a "
        "'DISAGREEMENTS:' heading with '-' bullets naming which models are on "
        "each side of a substantive disagreement about ranking, score, fit, "
        "or caveats. Ignore mere wording differences."
    )


def _match_material(
    research_area: str,
    opportunities: list[Opportunity],
) -> str:
    serialized = [asdict(opportunity) for opportunity in opportunities]
    return (
        f"RESEARCH AREA:\n{research_area}\n\n"
        "GRANT OPPORTUNITIES:\n"
        f"{json.dumps(serialized, indent=2, ensure_ascii=False)}"
    )


def run_match(
    research_area: str,
    opportunities: list[Opportunity],
    models: list[str] | None = None,
    chain: str = "match",
    report_progress: ProgressFn = lambda p: None,
) -> LensResult:
    """Rank grant opportunities for ``research_area`` using the lens engine."""
    try:
        chains = load_chains(str(CHAINS_PATH))
    except ValueError as exc:
        raise MatchError(f"chains.yaml is invalid: {exc}") from exc
    try:
        chain_config: ChainConfig = chains[chain]
    except KeyError:
        raise MatchError(f"chain '{chain}' not found")

    return _run_lens_core(
        models,
        match_lens_prompt(_match_material(research_area, opportunities)),
        match_judge_prompt,
        MATCH_CHAIN_TAG,
        chain_config,
        Ledger(),
        report_progress,
    )
