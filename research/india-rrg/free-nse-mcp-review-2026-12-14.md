# Internal-use update — December14,2026

The user explicitly clarified this is personal/internal, not a commercial subscription product. The earlier commercial-use concern below no longer blocks this work. Both official endpoints were connected successfully:25Bhavcopytools,18CMtools;schemasandrealresponses archived in `nse-mcp-2026-12-14/`. `scripts/nse_mcp.py` provides a tested read-only, cached and persistently paced client. Rawobservations retain actualNSEtimestamps and unadjustedbasis in `data/nse-mcp/`; they do not replace adjusted RRG histories, Nifty50TRI orScreenerfundamentals. No third-partyMCPrepositorycode was executed.

# Free NSE MCP options checked December 14, 2026

The official NSE page https://www.nseindia.in/nse-mcp documents two remote services, without a registration/API key: https://mcp.nseindia.in/bhavcopy/cm/mcp and https://mcp.nseindia.in/cmmkt/mcp . Documented scope includes EOD history, delayed snapshots, multiple-stock quotes, breadth, indices and corporate actions. The page does not establish a complete current four-level company-classification feed or Nifty 50 TRI availability. Tool schemas, live availability and precise response semantics have not been tested in this review.

The official page explicitly excludes commercial use. Therefore this review does not install or connect those services to the planned paid dashboard, and imports no MCP market observations. Historical prices are documented as unadjusted; any future personal research integration must preserve raw values and validate corporate-action adjustments independently. Source terms and source rights are separate from a client's code license.

Open-source client: https://github.com/shivendra-agarwal/nse-mcp-agents . Its LICENSE was checked through the GitHub connector: MIT. It wraps the official remote services and advertises optional adjustment helpers. None of its code was installed or executed; its adjustment logic is not independently verified. Its code license does not override NSE data terms.

Alternative server: https://github.com/manitgupta/NSE-MCP . README documents NSE public endpoints for flows/events/indices and Yahoo for stock quotes. LICENSE checked through GitHub: Apache 2.0, despite README saying MIT. This does not supply a guaranteed independent replacement for blocked/rate-limited upstream endpoints or establish commercial redistribution rights. Not installed.

For this app, finish canonical NSE taxonomy/membership verification using archived primary evidence. Keep existing source boundaries, adjusted price basis and Screener consolidated fundamentals policy. A production data-provider choice must separately establish coverage, adjustment semantics, reliability and permitted paid-product use; the availability of free MCP transport alone does not establish them.
