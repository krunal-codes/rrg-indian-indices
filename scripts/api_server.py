#!/usr/bin/env python3
"""Local HTTP API server for refreshing India/World/Multi-Asset/Macro RRG data and optional AI digest calls."""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import sys

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from generate_multi_asset_and_ratios import main as refresh_ma_and_ratios  # noqa: E402
from generate_rrg_data import build_bootstrap_payload, refresh_official_prices  # noqa: E402
from generate_terminal_intelligence import main as refresh_terminal  # noqa: E402
from generate_world_rrg_data import build_world_bootstrap_payload, refresh_world_prices  # noqa: E402

HOST = "127.0.0.1"
PORT = 8787
BOOTSTRAP_PATH = ROOT / "src" / "data" / "indianIndicesBootstrap.json"
WORLD_BOOTSTRAP_PATH = ROOT / "src" / "data" / "worldIndicesBootstrap.json"
MULTI_ASSET_PATH = ROOT / "src" / "data" / "multiAssetBootstrap.json"
RATIOS_PATH = ROOT / "src" / "data" / "crossAssetRatios.json"
TERMINAL_PATH = ROOT / "src" / "data" / "terminalIntelligence.json"


class RrgApiHandler(BaseHTTPRequestHandler):
    def _send_json(self, status: int, body: dict) -> None:
        raw = json.dumps(body, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(raw)

    def _read_json_body(self) -> dict:
        length = int(self.headers.get("Content-Length", "0") or "0")
        if length <= 0:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def do_OPTIONS(self) -> None:  # noqa: N802
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/api/health":
            self._send_json(200, {"ok": True})
            return
        if self.path == "/api/data":
            payload = (
                json.loads(BOOTSTRAP_PATH.read_text(encoding="utf-8"))
                if BOOTSTRAP_PATH.exists()
                else build_bootstrap_payload()
            )
            self._send_json(200, {"ok": True, "payload": payload})
            return
        if self.path == "/api/world/data":
            payload = (
                json.loads(WORLD_BOOTSTRAP_PATH.read_text(encoding="utf-8"))
                if WORLD_BOOTSTRAP_PATH.exists()
                else build_world_bootstrap_payload()
            )
            self._send_json(200, {"ok": True, "payload": payload})
            return
        self._send_json(404, {"ok": False, "error": "Not found"})

    def do_POST(self) -> None:  # noqa: N802
        if self.path == "/api/refresh":
            try:
                daily, warnings = refresh_official_prices()
                payload = build_bootstrap_payload(daily)
                self._send_json(200, {"ok": True, "asOfDate": payload["asOfDate"], "count": len(payload["instruments"]), "warnings": warnings, "payload": payload})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return

        if self.path == "/api/world/refresh":
            try:
                daily, warnings = refresh_world_prices()
                payload = build_world_bootstrap_payload(daily)
                self._send_json(200, {"ok": True, "asOfDate": payload["asOfDate"], "count": len(payload["instruments"]), "warnings": warnings, "payload": payload})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return

        if self.path == "/api/terminal/refresh":
            try:
                refresh_terminal()
                refresh_ma_and_ratios()
                term = json.loads(TERMINAL_PATH.read_text(encoding="utf-8"))
                ratios = json.loads(RATIOS_PATH.read_text(encoding="utf-8"))
                self._send_json(200, {"ok": True, "terminal": term, "ratios": ratios})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return

        self._send_json(404, {"ok": False, "error": "Not found"})


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), RrgApiHandler)
    print(f"RRG Terminal API listening on http://{HOST}:{PORT}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
