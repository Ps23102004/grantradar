"""Check GrantRadar's three public upstream APIs with a small real query."""

from __future__ import annotations

import sys

import requests


def check(name: str, method: str, url: str, expected_path: tuple[str, ...], **kwargs: object) -> bool:
    try:
        response = requests.request(method, url, timeout=15, **kwargs)
        status = response.status_code
        if status != 200:
            raise ValueError(f"unexpected HTTP status {status}")
        data = response.json()
        for key in expected_path:
            data = data[key]
        if not isinstance(data, list):
            raise ValueError(f"expected {'.'.join(expected_path)} to be a list")
    except (requests.RequestException, ValueError, KeyError, TypeError) as exc:
        status = getattr(locals().get("response", None), "status_code", "no response")
        print(f"FAIL {name}: {status} ({exc})")
        return False
    print(f"PASS {name}: {status} ({len(data)} results)")
    return True


def main() -> int:
    results = [
        check(
            "Grants.gov", "POST", "https://api.grants.gov/v1/api/search2", ("data", "oppHits"),
            json={"keyword": "cancer", "oppStatuses": "forecasted|posted", "rows": 5},
        ),
        check(
            "NIH RePORTER", "POST", "https://api.reporter.nih.gov/v2/projects/search", ("results",),
            json={"criteria": {"advanced_text_search": {"search_field": "all", "search_text": "cancer"}}, "offset": 0, "limit": 5},
        ),
        check(
            "NSF Awards", "GET", "https://api.nsf.gov/services/v1/awards.json", ("response", "award"),
            params={"keyword": "cancer", "rpp": 5},
        ),
    ]
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
