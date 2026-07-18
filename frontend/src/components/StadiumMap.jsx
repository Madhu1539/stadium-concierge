import { getDensityColor, getDensityColorAccessible, formatDensity } from '../utils/formatters';
import { useState } from 'react';
import './StadiumMap.css';

/**
 * Interactive SVG stadium map with 12 zones, landmark icons, and ARIA labels.
 * Each zone is colored by density and clickable.
 */
export default function StadiumMap({ densityData, selectedZone, onSelectZone, advisories = [], useAccessibleColors = false }) {
  const [hoveredZone, setHoveredZone] = useState(null);

  const colorFn = useAccessibleColors ? getDensityColorAccessible : getDensityColor;

  // Build a lookup of density by zone name
  const densityByName = {};
  (densityData || []).forEach(r => {
    densityByName[r.zone_name] = r;
  });

  // Build a set of zone names with RED advisories
  const redZoneNames = new Set(
    (advisories || [])
      .filter(a => a.severity === 'red')
      .map(a => a.zone_name)
  );

  const getZoneColor = (name) => {
    const reading = densityByName[name];
    return reading ? colorFn(reading.density) : 'hsla(220, 15%, 25%, 0.5)';
  };

  const getZoneOpacity = (name) => {
    const isSelected = selectedZone?.zone_name === name;
    const isHovered = hoveredZone === name;
    if (isSelected) return 0.95;
    if (isHovered) return 0.85;
    return 0.7;
  };

  const handleZoneClick = (name) => {
    const reading = densityByName[name];
    if (reading) onSelectZone(reading);
  };

  const zones = [
    // Gates (small arcs on perimeter)
    { name: 'Gate A (North)', d: 'M 200,30 A 180,140 0 0,1 300,30 L 300,50 A 160,120 0 0,0 200,50 Z' },
    { name: 'Gate B (East)', d: 'M 430,120 A 140,180 0 0,1 430,230 L 410,230 A 120,160 0 0,0 410,120 Z' },
    { name: 'Gate C (South)', d: 'M 200,310 A 180,140 0 0,0 300,310 L 300,330 A 160,120 0 0,1 200,330 Z' },
    { name: 'Gate D (West)', d: 'M 70,120 A 140,180 0 0,0 70,230 L 90,230 A 120,160 0 0,1 90,120 Z' },
    // Sections (main seating bowl)
    { name: 'North Stand (101-110)', d: 'M 130,55 Q 250,10 370,55 L 350,90 Q 250,55 150,90 Z' },
    { name: 'East Stand (111-120)', d: 'M 380,70 Q 440,180 380,290 L 350,270 Q 400,180 350,90 Z' },
    { name: 'South Stand (121-130)', d: 'M 130,305 Q 250,350 370,305 L 350,270 Q 250,305 150,270 Z' },
    { name: 'West Stand (131-140)', d: 'M 120,70 Q 60,180 120,290 L 150,270 Q 100,180 150,90 Z' },
    // Concourses (rings)
    { name: 'Lower Concourse', d: 'M 155,95 Q 250,60 345,95 L 345,105 Q 250,72 155,105 Z M 345,255 Q 250,295 155,255 L 155,265 Q 250,300 345,265 Z' },
    { name: 'Upper Concourse', d: 'M 160,110 L 160,120 Q 250,85 340,120 L 340,110 Q 250,78 160,110 Z M 340,240 L 340,250 Q 250,280 160,250 L 160,240 Q 250,270 340,240 Z' },
    // Concessions
    { name: 'Food Court Level 1', d: 'M 170,125 L 195,125 L 195,145 L 170,145 Z M 305,125 L 330,125 L 330,145 L 305,145 Z' },
    { name: 'Food Court Level 2', d: 'M 170,215 L 195,215 L 195,235 L 170,235 Z M 305,215 L 330,215 L 330,235 L 305,235 Z' },
  ];

  // Landmark positions (restrooms, first aid, AED, elevators)
  const landmarks = [
    // Restrooms
    { type: '🚻', x: 220, y: 44, label: 'Restroom – Gate A' },
    { type: '🚻', x: 220, y: 318, label: 'Restroom – Gate C' },
    // First Aid
    { type: '➕', x: 280, y: 44, label: 'First Aid – Gate A' },
    { type: '➕', x: 280, y: 318, label: 'First Aid – Gate C' },
    // AED
    { type: '⚡', x: 250, y: 20, label: 'AED – Gate A' },
    { type: '⚡', x: 448, y: 175, label: 'AED – Gate B' },
    { type: '⚡', x: 250, y: 345, label: 'AED – Gate C' },
    { type: '⚡', x: 52, y: 175, label: 'AED – Gate D' },
    // Elevators
    { type: '🛗', x: 160, y: 70, label: 'Elevator – NW Junction' },
    { type: '🛗', x: 340, y: 70, label: 'Elevator – NE Junction' },
    { type: '🛗', x: 340, y: 290, label: 'Elevator – SE Junction' },
    { type: '🛗', x: 160, y: 290, label: 'Elevator – SW Junction' },
  ];

  // The pitch (center)
  const pitchD = 'M 180,135 Q 250,115 320,135 L 320,225 Q 250,245 180,225 Z';

  return (
    <div className="stadium-map">
      <svg viewBox="0 0 500 360" className="stadium-map__svg" role="img" aria-label="Interactive stadium density map showing crowd levels across 12 zones">
        {/* Stadium outline */}
        <ellipse cx="250" cy="180" rx="210" ry="165" fill="none" stroke="hsla(220,15%,30%,0.3)" strokeWidth="2" />

        {/* Zones */}
        {zones.map(zone => {
          const reading = densityByName[zone.name];
          const densityPct = reading ? `${Math.round(reading.density * 100)}% density` : 'No data';
          const headcount = reading ? `${reading.headcount?.toLocaleString()} people` : '';

          return (
            <path
              key={zone.name}
              d={zone.d}
              fill={getZoneColor(zone.name)}
              opacity={getZoneOpacity(zone.name)}
              stroke={selectedZone?.zone_name === zone.name ? 'white' : 'hsla(220,15%,40%,0.5)'}
              strokeWidth={selectedZone?.zone_name === zone.name ? 2 : 0.5}
              className={`stadium-map__zone ${redZoneNames.has(zone.name) ? 'stadium-map__zone--critical' : ''}`}
              onClick={() => handleZoneClick(zone.name)}
              onMouseEnter={() => setHoveredZone(zone.name)}
              onMouseLeave={() => setHoveredZone(null)}
              role="button"
              tabIndex={0}
              aria-label={`${zone.name}: ${densityPct}, ${headcount}`}
              onKeyDown={(e) => { if (e.key === 'Enter') handleZoneClick(zone.name); }}
            />
          );
        })}

        {/* Pitch */}
        <path d={pitchD} fill="hsl(140, 50%, 25%)" opacity="0.6" stroke="hsla(140,50%,50%,0.3)" strokeWidth="1" />
        <text x="250" y="183" textAnchor="middle" fill="hsla(140,50%,60%,0.6)" fontSize="11" fontFamily="var(--font-heading)" fontWeight="600">
          PITCH
        </text>

        {/* Zone labels */}
        {zones.map(zone => {
          const reading = densityByName[zone.name];
          if (!reading) return null;
          const pos = getZoneLabelPos(zone.name);
          return (
            <g key={`label-${zone.name}`} className="stadium-map__label-group">
              <text
                x={pos.x}
                y={pos.y}
                textAnchor="middle"
                fill="white"
                fontSize="9"
                fontWeight="600"
                fontFamily="var(--font-body)"
                style={{ pointerEvents: 'none', textShadow: '0 1px 3px rgba(0,0,0,0.8)' }}
              >
                {formatDensity(reading.density)}
              </text>
            </g>
          );
        })}

        {/* Phase 3: Landmark icons */}
        {landmarks.map((lm, i) => (
          <text
            key={`landmark-${i}`}
            x={lm.x}
            y={lm.y}
            textAnchor="middle"
            dominantBaseline="central"
            fontSize="10"
            style={{ pointerEvents: 'none', filter: 'drop-shadow(0 1px 2px rgba(0,0,0,0.6))' }}
            aria-label={lm.label}
          >
            {lm.type}
          </text>
        ))}
      </svg>

      {/* Tooltip */}
      {hoveredZone && densityByName[hoveredZone] && (
        <div className="stadium-map__tooltip animate-fade-in">
          <strong>{hoveredZone}</strong>
          <span>Density: {formatDensity(densityByName[hoveredZone].density)}</span>
          <span>Headcount: {densityByName[hoveredZone].headcount?.toLocaleString()}</span>
        </div>
      )}
    </div>
  );
}

function getZoneLabelPos(name) {
  const positions = {
    'Gate A (North)': { x: 250, y: 42 },
    'Gate B (East)': { x: 422, y: 178 },
    'Gate C (South)': { x: 250, y: 324 },
    'Gate D (West)': { x: 78, y: 178 },
    'North Stand (101-110)': { x: 250, y: 73 },
    'East Stand (111-120)': { x: 375, y: 180 },
    'South Stand (121-130)': { x: 250, y: 292 },
    'West Stand (131-140)': { x: 125, y: 180 },
    'Lower Concourse': { x: 250, y: 94 },
    'Upper Concourse': { x: 250, y: 110 },
    'Food Court Level 1': { x: 182, y: 138 },
    'Food Court Level 2': { x: 182, y: 228 },
  };
  return positions[name] || { x: 250, y: 180 };
}
