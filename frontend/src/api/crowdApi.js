const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

/** Shared error handler for API responses. */
async function handleResponse(res) {
  if (!res.ok) {
    let detail = `Server returned HTTP ${res.status}`;
    try {
      const errBody = await res.json();
      detail = errBody?.detail || errBody?.message || detail;
    } catch { /* body was not JSON */ }
    throw new Error(detail);
  }
  return res.json();
}

/**
 * Get current density for all zones.
 */
export async function getDensity() {
  const res = await fetch(`${API_BASE}/api/crowd/density`);
  return handleResponse(res);
}

/**
 * Get density history for a specific zone.
 */
export async function getZoneHistory(zoneId, limit = 12) {
  const res = await fetch(`${API_BASE}/api/crowd/density/${zoneId}/history?limit=${limit}`);
  return handleResponse(res);
}

/**
 * Get crowd forecast for all zones.
 */
export async function getForecast(horizon = 30) {
  const res = await fetch(`${API_BASE}/api/crowd/forecast?horizon=${horizon}`);
  return handleResponse(res);
}

/**
 * Get active advisories.
 */
export async function getAdvisories() {
  const res = await fetch(`${API_BASE}/api/crowd/advisories`);
  return handleResponse(res);
}

/**
 * Generate new advisories (triggers threshold evaluation + LLM briefing).
 */
export async function generateAdvisories() {
  const res = await fetch(`${API_BASE}/api/crowd/advisories/generate`, {
    method: 'POST',
    headers: {
      'X-Admin-Key': 'stadium-admin-2026'
    }
  });
  return handleResponse(res);
}

/**
 * Advance crowd simulation by one tick.
 */
export async function simulateTick() {
  const res = await fetch(`${API_BASE}/api/crowd/simulate/tick`, {
    method: 'POST',
    headers: {
      'X-Admin-Key': 'stadium-admin-2026'
    }
  });
  return handleResponse(res);
}
