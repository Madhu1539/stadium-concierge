import StadiumMap from './StadiumMap';
import { useState } from 'react';
import { Eye } from 'lucide-react';

/**
 * Wrapper component around StadiumMap that provides density data integration,
 * accessibility toggle, and advisories passthrough.
 */
export default function DensityHeatmap({ densityData, selectedZone, onSelectZone, advisories = [] }) {
  const [accessibleColors, setAccessibleColors] = useState(false);

  return (
    <div className="density-heatmap">
      <StadiumMap
        densityData={densityData}
        selectedZone={selectedZone}
        onSelectZone={onSelectZone}
        advisories={advisories}
        useAccessibleColors={accessibleColors}
      />

      {/* Legend + Accessibility Toggle */}
      <div style={{
        display: 'flex',
        justifyContent: 'center',
        alignItems: 'center',
        gap: '16px',
        marginTop: '12px',
        fontSize: 'var(--text-xs)',
        color: 'var(--color-text-muted)',
        flexWrap: 'wrap',
      }}>
        {accessibleColors ? (
          <>
            <LegendItem color="hsl(210, 80%, 55%)" label="Low (<40%)" />
            <LegendItem color="hsl(45, 100%, 50%)" label="Moderate" />
            <LegendItem color="hsl(30, 100%, 50%)" label="High" />
            <LegendItem color="hsl(300, 75%, 50%)" label="Critical (>85%)" />
          </>
        ) : (
          <>
            <LegendItem color="hsl(145, 70%, 45%)" label="Low (<40%)" />
            <LegendItem color="hsl(42, 95%, 55%)" label="Moderate" />
            <LegendItem color="hsl(25, 90%, 55%)" label="High" />
            <LegendItem color="hsl(0, 78%, 55%)" label="Critical (>85%)" />
          </>
        )}

        <button
          onClick={() => setAccessibleColors(!accessibleColors)}
          title={accessibleColors ? 'Switch to standard colors' : 'Switch to colorblind-safe colors'}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '4px',
            padding: '3px 8px',
            fontSize: 'var(--text-xs)',
            border: `1px solid ${accessibleColors ? 'var(--color-primary)' : 'hsla(220,15%,30%,0.5)'}`,
            borderRadius: 'var(--radius-sm)',
            background: accessibleColors ? 'hsla(160,70%,40%,0.15)' : 'transparent',
            color: accessibleColors ? 'var(--color-primary)' : 'var(--color-text-muted)',
            cursor: 'pointer',
            transition: 'all 0.2s ease',
          }}
          aria-pressed={accessibleColors}
          aria-label="Toggle colorblind-accessible color palette"
        >
          <Eye size={12} />
          {accessibleColors ? '♿ Accessible' : '♿'}
        </button>
      </div>
    </div>
  );
}

function LegendItem({ color, label }) {
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
      <div style={{
        width: 10,
        height: 10,
        borderRadius: 3,
        background: color,
        opacity: 0.8,
      }} />
      <span>{label}</span>
    </div>
  );
}
