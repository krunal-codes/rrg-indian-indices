export function stockLinks(rawSymbol: string) {
  const input = rawSymbol.trim().toUpperCase();
  const symbol = input.replace(/\.(NS|BO)$/, '');
  const exchange = input.endsWith('.BO') || /^\d{6}$/.test(symbol) ? 'BSE' : 'NSE';
  const tradingSymbol = symbol.replace(/[&-]/g, '_');
  return {
    tradingView: `https://www.tradingview.com/chart/?symbol=${encodeURIComponent(`${exchange}:${tradingSymbol}`)}`,
    screener: `https://www.screener.in/company/${encodeURIComponent(symbol)}/consolidated/#chart`,
  };
}
