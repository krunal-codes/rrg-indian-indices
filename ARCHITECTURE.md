# ARCHITECTURE.md

## Overview
- **Frontend**: React 19 + TypeScript + Vite (`vite-plugin-singlefile` outputs `dist/index.html`).
  - `src/App.tsx`: Multi-universe state (`india` / `world`), controls (timeframe, benchmark, USD/Local currency mode, tail length, partial candle filter, zone filter, historic scrubbing/animation), and `/api/*refresh` triggers.
  - `src/components/RrgChart.tsx`: Responsive SVG spline chart (`860×560` viewBox) with adaptive square-ratio gridlines, drag-to-zoom, hover tooltips, white-halo endpoint labels, and PNG snapshot export.
  - `src/components/RrgTable.tsx`: Quadrant-sorted (`Leading → Improving → Weakening → Lagging`) metrics table with date-aligned window `% Change`, currency formatting, and `PR`/`TR`/`<39p` provenance badges.
  - `src/components/RrgSidebar.tsx`: Searchable selector, category/region quick-load chips, quadrant-tinted pills, and methodology note.
  - `src/types/rrg.ts`: Shared `resolveSeriesWindow()` helper guaranteeing identical date slicing across chart, table, and sidebar.
- **Backend / Data Pipeline**:
  - `scripts/rrg_math.py`: Shared RRG-style calculation (`SMA(10)/SMA(30)*100` & `Ratio/SMA(9)*100`), quadrant classifier, and FX USD converter.
  - `scripts/generate_rrg_data.py`: Builds `src/data/indianIndicesBootstrap.json` (`103` NSE indices + `GOLDBEES.NS` + `10` starter `.NS` stocks).
  - `scripts/generate_world_rrg_data.py`: Builds `src/data/worldIndicesBootstrap.json` (`19` global equity indices + `GLD` in both USD-normalized and Local currency modes).
  - `scripts/api_server.py`: Local `ThreadingHTTPServer` (`127.0.0.1:8787`, proxied at `/api` by Vite) serving `/api/refresh` and `/api/world/refresh`.
