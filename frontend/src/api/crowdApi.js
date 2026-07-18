const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

/**
 * Get current density for all zones.
 */
export async function getDensity() {
  const res = await fetch(`${API_BASE}/api/crowd/density`);
  return res.json();
}

/**
 * Get density history for a specific zone.
 */
export async function getZoneHistory(zoneId, limit = 12) {
  const res = await fetch(`${API_BASE}/api/crowd/density/${zoneId}/history?limit=${limit}`);
  return res.json();
}

/**
 * Get crowd forecast for all zones.
 */
export async function getForecast(horizon = 30) {
  const res = await fetch(`${API_BASE}/api/crowd/forecast?horizon=${horizon}`);
  return res.json();
}

/**
 * Get active advisories.
 */
export async function getAdvisories() {
  const res = await fetch(`${API_BASE}/api/crowd/advisories`);
  return res.json();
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
  return res.json();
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
  return res.json();
}
