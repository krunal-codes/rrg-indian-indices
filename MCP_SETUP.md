# India & World RRG Terminal — MCP Setup Guide

Expose the entire RRG Terminal (India Sectors, 94 Sub-Industries, 501 Nifty 500 Stocks, World Macro RRG, Multi-Asset ETFs, Market Risk Regime, Terminal Intelligence, Rotation Trails, and Crisis Replay) to **ChatGPT**, **Gemini**, **Claude Desktop**, **Antigravity**, or **Cursor** via the Model Context Protocol (MCP).

---

## 1. Quick Start (No Manual Venv Needed with `uv`)

`uv` is recommended so `mcp` and `pandas` run in an isolated environment automatically:

```bash
# Stdio mode (for Gemini CLI, Antigravity, Claude Desktop, Cursor)
npm run mcp:stdio

# Streamable HTTP mode on http://127.0.0.1:8000/mcp (for ChatGPT & remote clients)
npm run mcp:http
```

Or install into a local `.venv`:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-mcp.txt
python scripts/mcp_rrg_server.py --transport stdio
```

---

## 2. Connect to Any AI Client

### A. Gemini CLI / Antigravity / Claude Desktop / Cursor (`stdio`)
Add this entry to your client's MCP config (`mcp_config.json`, `~/.gemini/settings.json`, or `claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "india-world-rrg": {
      "command": "uv",
      "args": [
        "run",
        "--with-requirements",
        "/Users/krunal/Downloads/RRG/requirements-mcp.txt",
        "python",
        "/Users/krunal/Downloads/RRG/scripts/mcp_rrg_server.py",
        "--transport",
        "stdio"
      ]
    }
  }
}
```

### B. ChatGPT (Developer Mode / Custom MCP Connector over HTTPS)
ChatGPT connects to remote MCP servers over **Streamable HTTP** (`https://.../mcp`):

1. Start the local Streamable HTTP server:
   ```bash
   npm run mcp:http
   ```
2. Expose port `8000` over HTTPS using `cloudflared` (no account needed) or `ngrok`:
   ```bash
   cloudflared tunnel --url http://127.0.0.1:8000
   ```
3. In **ChatGPT → Settings → Connectors → Create**, paste `<YOUR_TUNNEL_URL>/mcp`.

---

## 3. Exposed MCP Tools (11 Total)

| Tool | What it covers |
| :--- | :--- |
| `screen_sectors_and_industries` | Official NSE indices (`Sectoral`, `Thematic`, `Broad Market`, `Strategy`) + 20 Equal-Weight Nifty 500 industries (`groups=["Sectoral"]` filters strictly to Sectoral). Grouped by `byGroup` and `byQuadrant`. |
| `screen_sub_industries` | All 94 granular Nifty 500 Sub-Industries (`Lodging`, `Resorts & Casinos`, `Aerospace & Defense`, etc.). Grouped by `byParentIndustry` and `byQuadrant`. |
| `screen_nifty500_stocks` | All 501 Nifty 500 stocks filtered by quadrant, `sector_id`, `industry`, `sub_industry`, or `above_200dma_only`. |
| `find_top_down_leaders` | One-shot top-down screener: Leading/Improving sectors + industries + sub-industries + their constituent stocks. |
| `screen_world_rrg` | All 51 World RRG instruments (global equities, commodities, bonds, currencies) in `USD` or `LOCAL` mode. |
| `screen_india_multi_asset` | India Alternative Assets & ETFs (Gold, Silver, Debt, etc.) vs `NIFTY_50`. |
| `get_rrg_trail` | Recent N-period RRG rotation trail (`rsRatio`, `rsMomentum`, `quadrant`, `price`) for any `india`, `world`, or `sub_industry` instrument. |
| `get_market_risk_regime` | India Market Risk Regime (`Risk-On` / `Mild Risk-On` / `Neutral` / `Risk-Off`) for `weekly` or `monthly`. |
| `get_nifty500_market_phase` | Nifty 500 breadth (`% > 200DMA`, `% > 50DMA`, net new highs/lows, phase label). |
| `get_terminal_intelligence` | Macro indicators, FII/DII institutional flows, market risk, and rotation intelligence. |
| `get_crisis_replay` | Historical macro crisis replay snapshots (`2008_gfc`, `2020_covid`, etc.). |
