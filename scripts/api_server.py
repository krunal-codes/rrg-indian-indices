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

        if self.path == "/api/multi-asset/refresh":
            try:
                refresh_ma_and_ratios()
                ma = json.loads(MULTI_ASSET_PATH.read_text(encoding="utf-8"))
                ratios = json.loads(RATIOS_PATH.read_text(encoding="utf-8"))
                self._send_json(200, {"ok": True, "multiAsset": ma, "ratios": ratios})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return

        if self.path == "/api/terminal/refresh":
            try:
                refresh_terminal()
                term = json.loads(TERMINAL_PATH.read_text(encoding="utf-8"))
                self._send_json(200, {"ok": True, "terminal": term})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return

        if self.path == "/api/ai/analyze":
            try:
                body = self._read_json_body()
                provider = body.get("provider", "openai_compat")
                api_key = (body.get("apiKey") or os.environ.get("OPENAI_API_KEY") or os.environ.get("GEMINI_API_KEY") or "").strip()
                if not api_key:
                    self._send_json(400, {"ok": False, "error": "No API key provided. Use the built-in deterministic brief or enter a provider key."})
                    return
                question = str(body.get("question", "")).strip()
                digest = body.get("digest", {})
                sys_prompt = (
                    "You are an objective Global CIO & India Investment Research Assistant. "
                    "Analyze ONLY the observed structured JSON digest provided. "
                    "Cite exact observation dates, distinguish facts from interpretations, "
                    "highlight uncertainties and invalidating evidence, and never give automatic buy/sell commands."
                )
                user_prompt = f"Question: {question}\n\nObserved Terminal Digest:\n{json.dumps(digest)}"

                if provider == "gemini":
                    model = body.get("model") or "gemini-2.5-flash"
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
                    resp = requests.post(
                        url,
                        json={"contents": [{"parts": [{"text": f"{sys_prompt}\n\n{user_prompt}"}]}]},
                        timeout=30,
                    )
                    resp.raise_for_status()
                    text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
                    self._send_json(200, {"ok": True, "answer": text})
                    return

                base_url = (body.get("baseUrl") or "https://api.openai.com/v1").rstrip("/")
                model = body.get("model") or "gpt-4o-mini"
                resp = requests.post(
                    f"{base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                    json={
                        "model": model,
                        "messages": [
                            {"role": "system", "content": sys_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                        "temperature": 0.2,
                    },
                    timeout=30,
                )
                resp.raise_for_status()
                text = resp.json()["choices"][0]["message"]["content"]
                self._send_json(200, {"ok": True, "answer": text})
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
