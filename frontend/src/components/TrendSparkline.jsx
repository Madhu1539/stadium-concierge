import { formatDensity } from '../utils/formatters';
import { getDensityColor } from '../utils/formatters';
import './TrendSparkline.css';

/**
 * Small inline SVG sparkline showing density trend over time.
 * Renders historical data as solid line and forecast as dashed.
 */
export default function TrendSparkline({
  readings = [],
  forecast = [],
  width = 260,
  height = 60,
}) {
  if (readings.length === 0 && forecast.length === 0) {
    return <div className="sparkline sparkline--empty">No data</div>;
  }

  const padding = { top: 4, right: 4, bottom: 4, left: 4 };
  const chartW = width - padding.left - padding.right;
  const chartH = height - padding.top - padding.bottom;

  // Combine all points for scale
  const allValues = [
    ...readings.map(r => r.density),
    ...forecast.map(f => f.predicted_density),
  ];
  const maxY = Math.max(1, ...allValues);
  const minY = 0;

  const scaleX = (i, total) => padding.left + (i / Math.max(1, total - 1)) * chartW;
  const scaleY = (v) => padding.top + chartH - ((v - minY) / (maxY - minY)) * chartH;

  // Build history polyline
  const historyPoints = readings
    .map((r, i) => `${scaleX(i, readings.length)},${scaleY(r.density)}`)
    .join(' ');

  // Build forecast polyline (starts from last history point)
  const forecastStartX = readings.length > 0 ? scaleX(readings.length - 1, readings.length) : padding.left;
  const forecastPoints = forecast
    .map((f, i) => {
      const x = forecastStartX + ((i + 1) / forecast.length) * (chartW - forecastStartX + padding.left);
      return `${x},${scaleY(f.predicted_density)}`;
    })
    .join(' ');

  // Last value for display
  const lastValue = readings.length > 0 ? readings[readings.length - 1].density : 0;
  const lastColor = getDensityColor(lastValue);

  // Threshold line at 80%
  const thresholdY = scaleY(0.8);

  return (
    <div className="sparkline">
      <svg width={width} height={height} className="sparkline__svg">
        {/* Threshold line */}
        <line
          x1={padding.left}
          y1={thresholdY}
          x2={width - padding.right}
          y2={thresholdY}
          stroke="hsla(0, 78%, 55%, 0.2)"
          strokeWidth="1"
          strokeDasharray="4 3"
        />

        {/* Gradient fill under history line */}
        <defs>
          <linearGradient id="sparkGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={lastColor} stopOpacity="0.3" />
            <stop offset="100%" stopColor={lastColor} stopOpacity="0" />
          </linearGradient>
        </defs>

        {readings.length > 1 && (
          <>
            {/* Area fill */}
            <polygon
              points={`${scaleX(0, readings.length)},${scaleY(0)} ${historyPoints} ${scaleX(readings.length - 1, readings.length)},${scaleY(0)}`}
              fill="url(#sparkGrad)"
            />
            {/* History line */}
            <polyline
              points={historyPoints}
              fill="none"
              stroke={lastColor}
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </>
        )}

        {/* Forecast line (dashed) */}
        {forecast.length > 0 && (
          <polyline
            points={forecastPoints}
            fill="none"
            stroke={lastColor}
            strokeWidth="1.5"
            strokeDasharray="4 3"
            opacity="0.6"
            strokeLinecap="round"
          />
        )}

        {/* Current value dot */}
        {readings.length > 0 && (
          <circle
            cx={scaleX(readings.length - 1, readings.length)}
            cy={scaleY(lastValue)}
            r="3.5"
            fill={lastColor}
            stroke="var(--color-bg-surface)"
            strokeWidth="1.5"
          />
        )}
      </svg>

      <div className="sparkline__value" style={{ color: lastColor }}>
        {formatDensity(lastValue)}
      </div>
    </div>
  );
}
