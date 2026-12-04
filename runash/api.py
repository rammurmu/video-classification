"""Minimal JSON HTTP API for the RunAsh prototype.

Run with ``python -m runash.api``. This is a local demo server, not a
production deployment configuration.
"""

import json
import os
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict
from urllib.parse import urlsplit

from .service import RunAshError, RunAshService


class RunAshHandler(BaseHTTPRequestHandler):
    service = RunAshService()
    _session_pattern = re.compile(r"^/sessions/([^/]+)$")
    _events_pattern = re.compile(r"^/sessions/([^/]+)/events$")
    _synthesis_pattern = re.compile(r"^/sessions/([^/]+)/synthesis$")
    _approve_pattern = re.compile(r"^/sessions/([^/]+)/actions/([^/]+)/approve$")

    def do_GET(self) -> None:
        path = urlsplit(self.path).path
        if path == "/health":
            self._send_json(200, {"status": "ok", "service": "runash-demo"})
            return
        match = self._session_pattern.fullmatch(path)
        if match:
            self._run(lambda: self.service.get_session(match.group(1)))
            return
        self._send_json(404, {"error": "route not found"})

    def do_POST(self) -> None:
        path = urlsplit(self.path).path
        if path == "/sessions":
            self._run(lambda: self.service.create_session(self._read_json()), status=201)
            return
        match = self._events_pattern.fullmatch(path)
        if match:
            self._run(lambda: self.service.add_event(match.group(1), self._read_json()))
            return
        match = self._synthesis_pattern.fullmatch(path)
        if match:
            self._run(lambda: self.service.synthesize(match.group(1)))
            return
        match = self._approve_pattern.fullmatch(path)
        if match:
            self._run(lambda: self.service.approve_action(match.group(1), match.group(2)))
            return
        self._send_json(404, {"error": "route not found"})

    def log_message(self, format: str, *args: Any) -> None:
        """Keep the demo quiet; production should use structured logging."""

    def _read_json(self) -> Dict[str, Any]:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError as exc:
            raise ValueError("invalid Content-Length") from exc
        if length <= 0 or length > 64 * 1024:
            raise ValueError("request body must be between 1 byte and 64 KiB")
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError("request body must contain valid JSON") from exc
        if not isinstance(payload, dict):
            raise ValueError("JSON body must be an object")
        return payload

    def _run(self, callback: Any, status: int = 200) -> None:
        try:
            self._send_json(status, callback())
        except RunAshError as exc:
            self._send_json(exc.status_code, {"error": str(exc)})
        except ValueError as exc:
            self._send_json(400, {"error": str(exc)})
        except Exception:
            self._send_json(500, {"error": "internal server error"})

    def _send_json(self, status: int, payload: Dict[str, Any]) -> None:
        encoded = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(encoded)


def main() -> None:
    host = os.environ.get("RUNASH_HOST", "127.0.0.1")
    try:
        port = int(os.environ.get("RUNASH_PORT", "8000"))
    except ValueError as exc:
        raise SystemExit("RUNASH_PORT must be an integer") from exc
    server = ThreadingHTTPServer((host, port), RunAshHandler)
    print(f"RunAsh demo API listening on http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
