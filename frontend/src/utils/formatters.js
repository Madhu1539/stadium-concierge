/**
 * Format a density value as a percentage string.
 */
export function formatDensity(density) {
  return `${Math.round(density * 100)}%`;
}

/**
 * Get a human-readable density label.
 */
export function getDensityLabel(density) {
  if (density < 0.4) return 'Low';
  if (density < 0.7) return 'Moderate';
  if (density < 0.85) return 'High';
  return 'Critical';
}

/**
 * Get a color for a density value (for SVG fills).
 */
export function getDensityColor(density) {
  if (density < 0.4) return 'hsl(145, 70%, 45%)';   // green
  if (density < 0.7) return 'hsl(42, 95%, 55%)';    // yellow
  if (density < 0.85) return 'hsl(25, 90%, 55%)';   // orange
  return 'hsl(0, 78%, 55%)';                         // red
}

/**
 * Colorblind-safe density colors (Blue→Orange→Magenta palette).
 * Safe for Deuteranopia and Protanopia (~8% of male population).
 */
export function getDensityColorAccessible(density) {
  if (density < 0.4) return 'hsl(210, 80%, 55%)';   // blue
  if (density < 0.7) return 'hsl(45, 100%, 50%)';   // amber
  if (density < 0.85) return 'hsl(30, 100%, 50%)';  // orange
  return 'hsl(300, 75%, 50%)';                       // magenta
}

/**
 * Format a timestamp for display.
 */
export function formatTime(ts) {
  const d = new Date(ts);
  return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

/**
 * Format a timestamp as relative time (e.g. "3 min ago").
 */
export function formatRelativeTime(ts) {
  const diff = Date.now() - new Date(ts).getTime();
  const minutes = Math.floor(diff / 60000);
  if (minutes < 1) return 'just now';
  if (minutes < 60) return `${minutes}m ago`;
  const hours = Math.floor(minutes / 60);
  return `${hours}h ago`;
}
