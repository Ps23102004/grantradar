"""Command-line interface for GrantRadar."""

from __future__ import annotations

import json
from dataclasses import asdict
from typing import Any

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from grantradar.funder_history import FunderHistoryError, run_funder_history
from grantradar.grants_gov_client import GrantsGovError, search_opportunities
from grantradar.match import MatchError, run_match
from grantradar.models import AwardRecord, Opportunity
from grantradar.nih_reporter_client import NIHReporterError, search_awards as search_nih_awards
from grantradar.nsf_awards_client import NSFAwardsError, search_awards as search_nsf_awards

app = typer.Typer()
console = Console()
error_console = Console(stderr=True)


def _opportunities(records: list[dict[str, Any]]) -> list[Opportunity]:
    return [Opportunity(**record) for record in records]


def _awards(records: list[dict[str, Any]]) -> list[AwardRecord]:
    return [AwardRecord(**record) for record in records]


def _lens_payload(result: Any) -> dict[str, Any]:
    """Return the subset of a LensResult consumed by the web client."""
    return {
        "consensus": result.consensus,
        "disagreements": result.disagreements,
        "lens_verdict": result.lens_verdict,
        "note": result.note,
    }


def _progress(status: Any, label: str):
    def report(event: dict[str, Any]) -> None:
        if event.get("phase") == "lens":
            status.update(f"{label}: {event['model']} ({event['index']}/{event['total']})…")
        elif event.get("phase") == "judge":
            status.update(f"{label}: reconciling model takes…")

    return report


def _print_error(exc: Exception) -> None:
    error_console.print(f"[bold red]Error:[/bold red] {exc}")


@app.command()
def search(
    research_area: str = typer.Argument(..., help="Research area to match against open opportunities"),
    json_out: bool = typer.Option(False, "--json", help="Output machine-readable JSON"),
) -> None:
    """Find and rank Grants.gov opportunities for a research area."""
    try:
        records = search_opportunities(research_area)
        opportunities = _opportunities(records)
        with console.status("matching opportunities…") as status:
            result = run_match(research_area, opportunities, report_progress=_progress(status, "matching"))
    except (GrantsGovError, MatchError) as exc:
        _print_error(exc)
        raise typer.Exit(1)

    payload = {"opportunities": [asdict(item) for item in opportunities], "match_result": _lens_payload(result)}
    if json_out:
        console.print(json.dumps(payload, indent=2))
        return

    table = Table(title="Grant opportunities")
    table.add_column("ID", style="cyan")
    table.add_column("Opportunity", style="bold")
    table.add_column("Agency")
    table.add_column("Status")
    table.add_column("Closes")
    for opportunity in opportunities:
        table.add_row(
            opportunity.id,
            opportunity.title,
            opportunity.agency,
            opportunity.status,
            opportunity.close_date,
        )
    console.print(table)
    console.print(Panel(result.lens_verdict or result.note or "No lens verdict.", title="Match lens"))


@app.command()
def history(
    research_area: str = typer.Argument(..., help="Research area to analyze historical funding for"),
) -> None:
    """Analyze NIH and NSF funding history for a research area."""
    try:
        records = [*search_nih_awards(research_area), *search_nsf_awards(research_area)]
        awards = _awards(records)
        with console.status("analyzing historical funding…") as status:
            result = run_funder_history(research_area, awards, report_progress=_progress(status, "analyzing"))
    except (NIHReporterError, NSFAwardsError, FunderHistoryError) as exc:
        _print_error(exc)
        raise typer.Exit(1)

    console.print(Panel(result.lens_verdict or result.note or "No funding pattern found.", title="Who funds what"))
    if result.consensus:
        console.print("[bold]Consensus[/bold]")
        for item in result.consensus:
            console.print(f"• {item.lstrip('- ').strip()}")
    if result.disagreements:
        console.print("[bold]Uncertainties[/bold]")
        for item in result.disagreements:
            console.print(f"• {item.lstrip('- ').strip()}")


@app.command()
def serve(port: int = typer.Option(8420, "--port", min=1, max=65535, help="Local HTTP port")) -> None:
    """Serve the local GrantRadar web app."""
    from grantradar.server import main

    main(port)

