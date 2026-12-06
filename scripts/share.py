#!/usr/bin/env python3
"""Serve an optional authenticated local object boundary."""
from __future__ import annotations

import argparse
import hashlib
import hmac
import ipaddress
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re
import sys

MAX_OBJECT_BYTES = 10 * 1024 * 1024
DIGEST = re.compile(r"[0-9a-f]{64}\Z")


def authorize(header: str | None, token: str) -> bool:
    expected = f"Bearer {token}".encode()
    if not token or not header or not hmac.compare_digest(header.encode(), expected):
        raise PermissionError("request is not authorized")
    return True


def validate_object(content: bytes, digest: str) -> str:
    if len(content) > MAX_OBJECT_BYTES:
        raise ValueError("object exceeds size limit")
    if not DIGEST.fullmatch(digest) or hashlib.sha256(content).hexdigest() != digest:
        raise ValueError("object digest does not match content")
    return digest


class ShareConfig:
    def __init__(self, token: str, host: str = "127.0.0.1", port: int = 8766) -> None:
        if not token:
            raise ValueError("share token is required")
        try:
            address = ipaddress.ip_address(host)
        except ValueError as exc:
            raise ValueError("share host must be a loopback IP address") from exc
        if not address.is_loopback:
            raise ValueError("share host must be a loopback IP address")
        self.token = token
        self.host = host
        self.port = port


def _store_functions():
    from store import get, put
    return get, put


class ShareHandler(BaseHTTPRequestHandler):
    root: Path
    config: ShareConfig

    def _auth(self) -> None:
        authorize(self.headers.get("Authorization"), self.config.token)

    def _reply(self, status: int, content_type: str, content: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _digest(self) -> str:
        prefix, _, digest = self.path.partition("/objects/")
        if prefix or not DIGEST.fullmatch(digest):
            raise ValueError("invalid object path")
        return digest

    def do_GET(self) -> None:
        try:
            self._auth()
            digest = self._digest()
            content = _store_functions()[0](self.root, digest)
            self._reply(200, "application/octet-stream", content)
        except PermissionError as exc:
            self._reply(401, "application/json", json.dumps({"error": str(exc)}).encode())
        except (OSError, ValueError) as exc:
            self._reply(400 if isinstance(exc, ValueError) else 404, "application/json", json.dumps({"error": str(exc)}).encode())

    def do_PUT(self) -> None:
        try:
            self._auth()
            digest = self._digest()
            length = int(self.headers.get("Content-Length", "-1"))
            if length < 0 or length > MAX_OBJECT_BYTES:
                raise ValueError("object exceeds size limit")
            content = self.rfile.read(length)
            validate_object(content, digest)
            _store_functions()[1](self.root, content)
            self._reply(201, "application/json", json.dumps({"digest": digest}).encode())
        except PermissionError as exc:
            self._reply(401, "application/json", json.dumps({"error": str(exc)}).encode())
        except (OSError, ValueError) as exc:
            self._reply(400, "application/json", json.dumps({"error": str(exc)}).encode())

    def log_message(self, format: str, *args) -> None:
        return


def serve(root: Path, token: str, host: str = "127.0.0.1", port: int = 8766) -> None:
    config = ShareConfig(token, host, port)
    handler = type("BoundShareHandler", (ShareHandler,), {})
    handler.root = root
    handler.config = config
    with ThreadingHTTPServer((config.host, config.port), handler) as server:
        print(f"Share server listening on http://{config.host}:{config.port}")
        server.serve_forever()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--token", required=True)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8766)
    args = parser.parse_args()
    serve(args.root, args.token, args.host, args.port)
