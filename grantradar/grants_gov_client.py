"""Thin client for the public Grants.gov search API — no auth required."""

from __future__ import annotations

import requests

GRANTS_GOV_URL = "https://api.grants.gov/v1/api/search2"
_TIMEOUT = 10


class GrantsGovError(Exception):
    pass


def search_opportunities(keyword: str, statuses: str = "forecasted|posted", rows: int = 25) -> list[dict]:
    """Return normalized opportunity records matching *keyword*."""
    try:
        resp = requests.post(
            GRANTS_GOV_URL,
            json={"keyword": keyword, "oppStatuses": statuses, "rows": rows},
            timeout=_TIMEOUT,
        )
    except requests.RequestException as exc:
        raise GrantsGovError(f"could not reach Grants.gov at {GRANTS_GOV_URL}: {exc}") from exc
    if resp.status_code != 200:
        raise GrantsGovError(f"Grants.gov search2 returned {resp.status_code}: {resp.text[:500]}")
    return [
        {
            "id": hit["id"],
            "title": hit["title"],
            "agency": hit["agencyCode"],
            "open_date": hit["openDate"],
            "close_date": hit["closeDate"],
            "status": hit["oppStatus"],
            "source": "grants.gov",
        }
        for hit in resp.json().get("data", {}).get("oppHits", [])
    ]
