"""Thin client for the public NSF Awards API — no auth required."""

from __future__ import annotations

import requests

NSF_AWARDS_URL = "https://api.nsf.gov/services/v1/awards.json"
_TIMEOUT = 10
_PRINT_FIELDS = "id,title,fundsObligatedAmt,startDate,fundProgramName,piFirstName,piLastName,awardeeName"


class NSFAwardsError(Exception):
    pass


def search_awards(keyword: str, rpp: int = 25) -> list[dict]:
    """Return normalized NSF award records matching *keyword*."""
    try:
        resp = requests.get(
            NSF_AWARDS_URL,
            params={"keyword": keyword, "rpp": min(rpp, 25), "printFields": _PRINT_FIELDS},
            timeout=_TIMEOUT,
        )
    except requests.RequestException as exc:
        raise NSFAwardsError(f"could not reach NSF Awards at {NSF_AWARDS_URL}: {exc}") from exc
    if resp.status_code != 200:
        raise NSFAwardsError(f"NSF Awards search returned {resp.status_code}: {resp.text[:500]}")
    return [
        {
            "award_id": award["id"],
            "agency": award["agency"],
            "fiscal_year": int(award["fundsObligated"][0].split("FY ")[1].split(" ")[0]),
            "amount": float(award["fundsObligatedAmt"]),
            "pi_name": f"{award['piFirstName']} {award['piLastName']}",
            "org_name": award["awardeeName"],
            "title": award["title"],
            "source": "NSF Awards",
        }
        for award in resp.json().get("response", {}).get("award", [])
    ]
