# India & Global RRG Terminal — MCP Integration Guide

The entire RRG Terminal is exposed as an MCP server via [`scripts/mcp_rrg_server.py`](./scripts/mcp_rrg_server.py) (`India-RRG-Terminal`), supporting **stdio**, **streamable-http**, and **sse** transports (Weekly & Monthly RRG timeframes only; daily RRG is intentionally disabled).

---

## 1. Available MCP Tools (12 Tools + 1 Resource)

| Module | Tool | Description |
|---|---|---|
| **Guide** | `rrg://terminal/guide` *(Resource)* | Top-down workflow instructions for AI assistants |
| **Risk Regime** | `get_market_risk_regime(timeframe)` | `-8..+8` score, regime label, and confirmations (`monthly` / `weekly`) |
| **Nifty 500 Phase** | `get_nifty500_market_phase()` | Current phase, streak, 50/200-DMA distance, 52W drawdown |
| **Stress & Breadth** | `get_market_stress_and_breadth()` | Global/India VIX, HY spread, 200-DMA breadth (`500`/`50`/`Mid150`/`Small250`), valuations |
| **Macro & Flows** | `get_macro_and_fpi_flows(sector_filter, top_sectors)` | NSE FII/DII cash, NSDL 24-sector FPI radar, 2026 monthly FPI, global macro tide |
| **Asset & Cap RRG** | `get_india_asset_and_cap_rrg(timeframe, benchmark)` | Equity (`NIFTY_500`) vs Gold (`GOLD_BEES`), `NIFTY_MIDCAP_150`, `NIFTY_SMALLCAP_250` |
| **Sector Rotation** | `get_sector_rotation_summary(timeframe, quadrant)` | 38-row Weekly/Monthly rotation table with `4W`/`4M >200D` breadth, returns, NSDL FPI |
| **Sectors & Industries** | `screen_sectors_and_industries(timeframe, benchmark, quadrants)` | `102` official NSE indices + `20` Equal-Weight Nifty 500 industries |
| **94 Sub-Industries** | `screen_sub_industries(timeframe, benchmark, quadrants, min_stocks)` | All `94` granular Nifty 500 Sub-Industries (e.g. *Aerospace & Defense*, *Capital Markets*) |
| **501 Stocks** | `screen_nifty500_stocks(timeframe, benchmark, quadrants, industry, sub_industry, sector_id, above_200dma_only, limit)` | Filter all `501` Nifty 500 stocks by quadrant, sector, industry, sub-industry, and `>200DMA` |
| **One-Shot Funnel** | `find_top_down_leaders(timeframe, benchmark, quadrants)` | Top-down sweep: Leading/Improving sectors, industries, 94 sub-industries + constituent stocks |
| **World RRG** | `screen_world_rrg(timeframe, benchmark, currency, quadrants, watchlist)` | All `51` global macro/equity/commodity/FX/bond instruments (`usd` or `local`) |
| **Trajectory Trail** | `get_instrument_rrg_trail(instrument_id, universe, timeframe, benchmark, tail_length, currency)` | Completed RS-Ratio & RS-Momentum tail points for any India/World/Sub-Industry ID |

---

## 2. Connect via `stdio` (Antigravity / Claude Desktop / Cursor)

Add this to your `mcp_config.json` / `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "india-rrg-terminal": {
      "command": "uv",
      "args": [
        "run",
        "--with", "mcp",
        "--with", "pandas",
        "--with", "numpy",
        "--with", "requests",
        "python3",
        "/Users/krunal/Downloads/RRG/scripts/mcp_rrg_server.py"
      ]
    }
  }
}
```

---

## 3. Connect via `streamable-http` / `sse` (ChatGPT / Remote over Tailscale)

Start the HTTP MCP endpoint:

```bash
uv run --with mcp --with pandas --with numpy --with requests \
  python3 /Users/krunal/Downloads/RRG/scripts/mcp_rrg_server.py \
  --transport streamable-http --host 127.0.0.1 --port 8788
```

*(Bind `--host 0.0.0.0` if accessing privately over Tailscale.)*

---

## 4. Example AI Prompts
- *"Check today's India Market Risk Regime, Nifty 500 Phase, and Stress & Breadth. Should I be aggressive or defensive?"*
- *"On Monthly RRG, which Nifty 500 Sub-Industries are Leading or Improving, and which stocks inside them are above their 200-DMA?"*
- *"Compare Weekly Sector Rotation against NSDL FPI flows — which Leading sectors also have positive 3M FPI inflows?"*
- *"Check World RRG in USD vs ACWI — how are Gold, Emerging Markets, and India (`NSEI`) rotating?"*
