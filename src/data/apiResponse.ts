/** Do not expose native JSON-parser failures when a proxy/service returns no JSON. */
export async function readApiJson<T = any>(response: Response): Promise<T> {
  const text = await response.text();
  const unavailable = 'The local data service is unavailable. Open the RRG desktop shortcut to start it, then reload this page.';
  if (!text.trim()) throw new Error(response.ok ? 'The data service returned an empty response. Please try again.' : unavailable);
  try {
    const body = JSON.parse(text);
    if (!body || typeof body !== 'object' || Array.isArray(body)) throw new Error('Invalid API response');
    return body as T;
  } catch {
    throw new Error(response.ok ? 'The data service returned an invalid response. Please try again.' : unavailable);
  }
}
