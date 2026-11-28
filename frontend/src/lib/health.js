/**
 * Fetch /api/health and return the parsed JSON,
 * or a fallback if the API is unreachable.
 */
export async function fetchHealth() {
  try {
    const res = await fetch('/api/health');
    if (!res.ok) throw new Error(res.statusText);
    return await res.json();
  } catch {
    return {
      status: 'unreachable',
      services: {
        database: 'unknown',
        stt: 'unknown',
        tts: 'unknown',
        llm: 'unknown',
        geocoding: 'unknown',
      },
    };
  }
}
