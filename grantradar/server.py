"""Local stdlib HTTP server for the GrantRadar web app."""

from __future__ import annotations

import json
import mimetypes
import sys
import traceback
from dataclasses import asdict
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from grantradar.funder_history import run_funder_history
from grantradar.grants_gov_client import search_opportunities
from grantradar.match import run_match
from grantradar.models import AwardRecord, Opportunity
from grantradar.nih_reporter_client import search_awards as search_nih_awards
from grantradar.nsf_awards_client import search_awards as search_nsf_awards

DEFAULT_PORT = 8420
WEB_DIR = (Path(__file__).resolve().parent.parent / "web").resolve()
_STATIC_ROUTES = {"/": "app.html", "/app.html": "app.html"}


class _BadRequestError(ValueError):
    """A request validation failure that maps to HTTP 400."""


def _research_area(value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        raise _BadRequestError("'research_area' is required")
    return value.strip()


def _lens_payload(result: object) -> dict:
    return {
        "consensus": result.consensus,
        "disagreements": result.disagreements,
        "lens_verdict": result.lens_verdict,
        "note": result.note,
    }


def _search(research_area: str) -> dict:
    opportunities = [Opportunity(**record) for record in search_opportunities(research_area)]
    result = run_match(research_area, opportunities)
    return {"opportunities": [asdict(item) for item in opportunities], "match_result": _lens_payload(result)}


def _funders(research_area: str) -> dict:
    records = [*search_nih_awards(research_area), *search_nsf_awards(research_area)]
    awards = [AwardRecord(**record) for record in records]
    result = run_funder_history(research_area, awards)
    return {"funder_history": _lens_payload(result)}


class Handler(BaseHTTPRequestHandler):
    server_version = "grantradar/0.1"

    def _send_json(self, status: HTTPStatus, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self) -> dict:
        content_length = self.headers.get("Content-Length")
        if content_length is None:
            raise _BadRequestError("missing Content-Length header")
        try:
            length = int(content_length)
        except ValueError as exc:
            raise _BadRequestError("malformed Content-Length header") from exc
        if length < 0:
            raise _BadRequestError("negative Content-Length header")
        body = json.loads(self.rfile.read(length) or b"{}")
        if not isinstance(body, dict):
            raise _BadRequestError("request body must be a JSON object")
        return body

    def _serve_static(self, path: str) -> None:
        relative = _STATIC_ROUTES.get(path, unquote(path).lstrip("/"))
        target = (WEB_DIR / relative).resolve()
        if WEB_DIR not in target.parents or not target.is_file():
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "not found"})
            return
        body = target.read_bytes()
        content_type, _ = mimetypes.guess_type(str(target))
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type or "application/octet-stream")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _handle(self, route) -> None:
        try:
            route()
        except _BadRequestError as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
        except json.JSONDecodeError:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "malformed JSON body"})
        except Exception:
            traceback.print_exc(file=sys.stderr)
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": "internal server error"})

    def do_GET(self) -> None:  # noqa: N802
        self._handle(self._route_get)

    def do_POST(self) -> None:  # noqa: N802
        self._handle(self._route_post)

    def _route_get(self) -> None:
        parsed = urlsplit(self.path)
        if parsed.path == "/api/funders":
            query = parse_qs(parsed.query)
            research_area = _research_area(query.get("research_area", [None])[0])
            self._send_json(HTTPStatus.OK, _funders(research_area))
        elif parsed.path.startswith("/api/"):
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "not found"})
        else:
            self._serve_static(parsed.path)

    def _route_post(self) -> None:
        if urlsplit(self.path).path == "/api/search":
            self._send_json(HTTPStatus.OK, _search(_research_area(self._read_json_body().get("research_area"))))
        else:
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "not found"})

    def log_message(self, fmt: str, *args: object) -> None:
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))


def main(port: int = DEFAULT_PORT) -> None:
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Serving on http://127.0.0.1:{port}/")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
