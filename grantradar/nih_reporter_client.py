"""Thin client for the public NIH RePORTER project API — no auth required."""

from __future__ import annotations

import requests

NIH_REPORTER_URL = "https://api.reporter.nih.gov/v2/projects/search"
_TIMEOUT = 10


class NIHReporterError(Exception):
    pass


def search_awards(term: str, fiscal_years: list[int] | None = None, limit: int = 500) -> list[dict]:
    """Return normalized NIH award records matching *term*."""
    criteria = {"advanced_text_search": {"search_field": "all", "search_text": term}}
    if fiscal_years:
        criteria["fiscal_years"] = fiscal_years
    try:
        resp = requests.post(
            NIH_REPORTER_URL,
            json={"criteria": criteria, "offset": 0, "limit": min(limit, 500)},
            timeout=_TIMEOUT,
        )
    except requests.RequestException as exc:
        raise NIHReporterError(f"could not reach NIH RePORTER at {NIH_REPORTER_URL}: {exc}") from exc
    if resp.status_code != 200:
        raise NIHReporterError(f"NIH RePORTER search returned {resp.status_code}: {resp.text[:500]}")
    return [
        {
            "award_id": result["project_num"],
            "agency": result["agency_code"],
            "fiscal_year": result["fiscal_year"],
            "amount": result["award_amount"],
            "pi_name": result.get("contact_pi_name")
            or ((result.get("principal_investigators") or [{}])[0].get("full_name", "")),
            "org_name": result["organization"]["org_name"],
            "title": result["project_title"],
            "source": "NIH RePORTER",
        }
        for result in resp.json().get("results", [])
    ]
