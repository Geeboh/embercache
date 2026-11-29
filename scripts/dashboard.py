#!/usr/bin/env python3
"""Serve a local dashboard and one-way status events without external services."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import sys

SCHEMA_VERSION = "1.0"


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


class DashboardState:
    def __init__(self, version: str, runs: list[dict]) -> None:
        self.version = version
        self._runs = list(runs)
        self._options = {"refresh_ms": 5000, "auto_refresh": True}

    def status(self) -> dict:
        return {"schema_version": SCHEMA_VERSION, "state": "ready", "version": self.version,
                "backend": "local", "transport": "sse", "updated_at": _now()}

    def runs(self) -> list[dict]:
        return list(self._runs)

    def options(self) -> dict:
        return dict(self._options)

    def set_options(self, values: dict) -> None:
        refresh_ms = values.get("refresh_ms", self._options["refresh_ms"])
        auto_refresh = values.get("auto_refresh", self._options["auto_refresh"])
        if not isinstance(refresh_ms, int) or not 1000 <= refresh_ms <= 60000:
            raise ValueError("refresh_ms must be between 1000 and 60000")
        if not isinstance(auto_refresh, bool):
            raise ValueError("auto_refresh must be boolean")
        self._options = {"refresh_ms": refresh_ms, "auto_refresh": auto_refresh}

    def event(self) -> str:
        return json.dumps({"type": "snapshot", "data": {"status": self.status(), "runs": self.runs(), "options": self.options()}}, separators=(",", ":"))


class DashboardHandler(BaseHTTPRequestHandler):
    state: DashboardState
    root: Path

    def _send(self, status: int, content_type: str, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path in ("/", "/index.html"):
            try:
                self._send(200, "text/html; charset=utf-8", (self.root / "index.html").read_bytes())
            except OSError:
                self._send(404, "text/plain; charset=utf-8", b"dashboard not installed\n")
        elif self.path == "/api/status":
            self._send(200, "application/json", json.dumps(self.state.status()).encode())
        elif self.path == "/api/runs":
            self._send(200, "application/json", json.dumps(self.state.runs()).encode())
        elif self.path == "/api/options":
            self._send(200, "application/json", json.dumps(self.state.options()).encode())
        elif self.path == "/events":
            body = f"event: snapshot\ndata: {self.state.event()}\n\n".encode()
            self._send(200, "text/event-stream; charset=utf-8", body)
        else:
            self._send(404, "text/plain; charset=utf-8", b"not found\n")

    def log_message(self, format: str, *args) -> None:
        return


def serve(host: str = "127.0.0.1", port: int = 8765, version: str = "0.2.0", runs: list[dict] | None = None) -> None:
    handler = type("BoundDashboardHandler", (DashboardHandler,), {})
    handler.state = DashboardState(version, runs or [])
    handler.root = Path(__file__).resolve().parent.parent / "dashboard"
    with ThreadingHTTPServer((host, port), handler) as server:
        print(f"Dashboard listening on http://{host}:{port}")
        server.serve_forever()


if __name__ == "__main__":
    serve()
