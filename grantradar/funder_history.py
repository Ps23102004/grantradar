"""Historical funder analysis through llm-ladder's shared lens engine."""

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
from grantradar.models import AwardRecord

FUNDER_CHAIN_TAG = "funder_history"
CHAINS_PATH = Path(__file__).parent.parent / "chains.yaml"


class FunderHistoryError(ValueError):
    """Raised when the configured funder-history chain cannot be used."""


def funder_history_lens_prompt(material: str) -> str:
    """Build the prompt given independently to every history-analysis model."""
    return (
        "Analyze the NIH and NSF award history below for the stated research "
        "area. Give YOUR OWN evidence-based narrative about which agencies, "
        "programs, institutions, and funding patterns have historically "
        "supported similar work. Cite specific award IDs, years, amounts, "
        "investigators, organizations, and titles where useful. Distinguish "
        "strong patterns from tentative signals, and do not invent program "
        "names or facts absent from the records.\n\n"
        f"{material}"
    )


def funder_history_judge_prompt(takes: list[LensTake]) -> str:
    """Build the reconciliation prompt for the independent history narratives."""
    answered = _answered_takes(takes)
    labeled = "\n\n".join(f"[{take.model}]: {take.take}" for take in answered)
    return (
        f"Here are {len(answered)} models' independent narratives about which "
        "funders have historically supported work similar to the same research "
        "area. Compare them.\n\n"
        f"{labeled}\n\n"
        "Start with exactly one line: 'VERDICT: X of N models agree that "
        "<claim about the strongest historical funding pattern>'. Then a "
        "'CONSENSUS:' heading with '-' bullets for agencies, programs, and "
        "historical patterns they agree on. Then a 'DISAGREEMENTS:' heading "
        "with '-' bullets naming which models are on each side of a substantive "
        "disagreement about the evidence or its interpretation. Ignore mere "
        "wording differences."
    )


def _funder_history_material(
    research_area: str,
    awards: list[AwardRecord],
) -> str:
    serialized = [asdict(award) for award in awards]
    return (
        f"RESEARCH AREA:\n{research_area}\n\n"
        "NIH AND NSF AWARD HISTORY:\n"
        f"{json.dumps(serialized, indent=2, ensure_ascii=False)}"
    )


def run_funder_history(
    research_area: str,
    awards: list[AwardRecord],
    models: list[str] | None = None,
    chain: str = "funder_history",
    report_progress: ProgressFn = lambda p: None,
) -> LensResult:
    """Narrate historical funding for ``research_area`` using the lens engine."""
    try:
        chains = load_chains(str(CHAINS_PATH))
    except ValueError as exc:
        raise FunderHistoryError(f"chains.yaml is invalid: {exc}") from exc
    try:
        chain_config: ChainConfig = chains[chain]
    except KeyError:
        raise FunderHistoryError(f"chain '{chain}' not found")

    return _run_lens_core(
        models,
        funder_history_lens_prompt(_funder_history_material(research_area, awards)),
        funder_history_judge_prompt,
        FUNDER_CHAIN_TAG,
        chain_config,
        Ledger(),
        report_progress,
    )
