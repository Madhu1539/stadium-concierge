const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

/** Default SSE stream timeout (ms) — 60 s is generous for a Gemini response */
const STREAM_TIMEOUT_MS = 60_000;

/**
 * Send a chat message via SSE streaming.
 *
 * Returns a raw fetch Response so the caller can consume the body as a
 * ReadableStream.  Throws on network error or non-OK HTTP status.
 *
 * @param {string|null} sessionId   - Existing session UUID or null for a new session.
 * @param {string}      message     - The user's message text.
 * @param {string}      [language]  - ISO language code, or 'auto' (default).
 * @returns {Promise<Response>}
 */
export async function streamChat(sessionId, message, language = 'auto') {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), STREAM_TIMEOUT_MS);

  try {
    const response = await fetch(`${API_BASE}/api/chat/stream`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        session_id: sessionId || null,
        message,
        language,
      }),
      signal: controller.signal,
    });

    if (!response.ok) {
      // Try to extract a JSON error body for a better message
      let detail = `Server returned HTTP ${response.status}`;
      try {
        const errBody = await response.json();
        detail = errBody?.detail || errBody?.message || detail;
      } catch {
        // body was not JSON — keep the status-only message
      }
      throw new Error(detail);
    }

    return response;
  } catch (err) {
    if (err.name === 'AbortError') {
      throw new Error(`Request timed out after ${STREAM_TIMEOUT_MS / 1000}s. Please try again.`);
    }
    throw err;
  } finally {
    clearTimeout(timeoutId);
  }
}

/**
 * Send a chat message (non-streaming) and return the parsed JSON response.
 *
 * @param {string|null} sessionId
 * @param {string}      message
 * @param {string}      [language]
 * @returns {Promise<Object>}
 */
export async function sendChat(sessionId, message, language = 'auto') {
  const res = await fetch(`${API_BASE}/api/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      session_id: sessionId || null,
      message,
      language,
    }),
  });

  if (!res.ok) {
    let detail = `Server returned HTTP ${res.status}`;
    try {
      const errBody = await res.json();
      detail = errBody?.detail || errBody?.message || detail;
    } catch { /* ignore */ }
    throw new Error(detail);
  }

  return res.json();
}

/**
 * Get conversation history for a session.
 *
 * @param {string} sessionId
 * @returns {Promise<Object>}
 */
export async function getChatHistory(sessionId) {
  const res = await fetch(`${API_BASE}/api/chat/history/${sessionId}`);
  if (!res.ok) throw new Error(`Failed to load history: HTTP ${res.status}`);
  return res.json();
}
