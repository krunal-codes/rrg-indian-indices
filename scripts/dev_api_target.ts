/** Only a validated loopback port from this checkout's launcher may override the fallback. */
export function runtimeApiTarget(state: string | undefined, fallback: string): string {
  try {
    const port = JSON.parse(state ?? '').backend_port;
    if (Number.isInteger(port) && port >= 1024 && port <= 65535) return `http://127.0.0.1:${port}`;
  } catch { /* No launcher state: keep explicit/manual dev configuration. */ }
  return fallback;
}
