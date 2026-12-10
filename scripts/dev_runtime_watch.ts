/** Runtime/cache writes are API data, never frontend source updates. */
export function runtimeWatchIgnored(root: string): string[] {
  const base = root.replace(/\\/g, '/').replace(/\/$/, '');
  return [`${base}/.runtime/**`, `${base}/data/**`];
}
