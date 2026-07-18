import { useCrowdData } from '../hooks/useCrowdData';
import DensityHeatmap from '../components/DensityHeatmap';
import AdvisoryCard from '../components/AdvisoryCard';
import TrendSparkline from '../components/TrendSparkline';
import { Play, RefreshCw, AlertTriangle, TrendingUp, TrendingDown, MapPin, Activity, Clock, Users, CheckCircle } from 'lucide-react';
import { formatDensity, getDensityLabel, getDensityColor, formatTime } from '../utils/formatters';
import { useRef } from 'react';
import './CrowdDashboardPage.css';

const DEFAULT_VENUE_CAPACITY = 82500;

export default function CrowdDashboardPage() {
  const {
    densityData,
    advisories,
    selectedZone,
    selectZone,
    zoneHistory,
    zoneForecast,
    isLoading,
    simTick,
    lastUpdated,
    advanceSimulation,
    triggerAdvisories,
  } = useCrowdData();

  const advisoriesRef = useRef(null);

  if (isLoading) {
    return (
      <div className="crowd-dashboard crowd-dashboard--loading">
        <div className="crowd-dashboard__loader">Loading crowd data...</div>
      </div>
    );
  }

  const redAlerts = advisories.filter(a => a.severity === 'red');
  const activeAlerts = advisories.filter(a => a.severity !== 'green');
  const highestDensity = densityData.length > 0
    ? Math.max(...densityData.map(r => r.density))
    : 0;
  const totalHeadcount = densityData.reduce((sum, r) => sum + (r.headcount || 0), 0);
  const venueCapacity = densityData.reduce((sum, r) => sum + (r.capacity || 0), 0) || DEFAULT_VENUE_CAPACITY;
  const venueFillPct = Math.round((totalHeadcount / venueCapacity) * 100);

  // Trend direction based on last two sim ticks
  const isDensityRising = simTick > 1 && highestDensity > 0.5;

  return (
    <div className="crowd-dashboard">
      {/* Phase 1: Global Alert Banner */}
      {redAlerts.length > 0 && (
        <div
          className="crowd-dashboard__alert-banner animate-fade-in"
          onClick={() => advisoriesRef.current?.scrollIntoView({ behavior: 'smooth' })}
          role="alert"
        >
          <AlertTriangle size={18} />
          <span>
            <strong>CRITICAL:</strong> {redAlerts.length} zone{redAlerts.length > 1 ? 's' : ''} at dangerous density levels — Immediate action required
          </span>
          <span className="crowd-dashboard__alert-banner-action">View Advisories ↓</span>
        </div>
      )}

      {/* Top Controls */}
      <div className="crowd-dashboard__controls">
        <div className="crowd-dashboard__controls-left">
          <h2 className="crowd-dashboard__title">Crowd Monitor</h2>
          <span className="crowd-dashboard__tick">
            Simulation: T+{simTick * 5}min
          </span>
          {/* Phase 5: Connection status */}
          <span className="crowd-dashboard__status-light" title="System connected">
            <span className="crowd-dashboard__status-dot" />
            Live
          </span>
        </div>
        <div className="crowd-dashboard__controls-right">
          <button className="crowd-dashboard__btn crowd-dashboard__btn--primary" onClick={advanceSimulation}>
            <Play size={14} />
            Simulate +5 min
          </button>
          <button className="crowd-dashboard__btn" onClick={triggerAdvisories}>
            <RefreshCw size={14} />
            Generate Advisories
          </button>
        </div>
      </div>

      {/* Phase 2 + 5: Summary Stats with deltas */}
      <div className="crowd-dashboard__stats">
        <div className="crowd-dashboard__stat glass-card">
          <span className="crowd-dashboard__stat-label">Zones</span>
          <span className="crowd-dashboard__stat-value">{densityData.length}</span>
        </div>
        <div className="crowd-dashboard__stat glass-card">
          <span className="crowd-dashboard__stat-label">Peak Density</span>
          <div className="crowd-dashboard__stat-row">
            <span className="crowd-dashboard__stat-value" style={{ color: getDensityColor(highestDensity) }}>
              {formatDensity(highestDensity)}
            </span>
            {isDensityRising ? (
              <span className="crowd-dashboard__stat-delta crowd-dashboard__stat-delta--up">
                <TrendingUp size={14} /> Rising
              </span>
            ) : (
              <span className="crowd-dashboard__stat-delta crowd-dashboard__stat-delta--down">
                <TrendingDown size={14} /> Stable
              </span>
            )}
          </div>
        </div>
        <div className="crowd-dashboard__stat glass-card">
          <span className="crowd-dashboard__stat-label">Active Alerts</span>
          <span className="crowd-dashboard__stat-value" style={{ color: activeAlerts.length > 0 ? 'var(--severity-red)' : 'var(--severity-green)' }}>
            {activeAlerts.length}
          </span>
        </div>
        <div className="crowd-dashboard__stat glass-card">
          <span className="crowd-dashboard__stat-label">Total Headcount</span>
          <span className="crowd-dashboard__stat-value">
            {totalHeadcount.toLocaleString()}
          </span>
        </div>
        {/* Phase 5: Venue Fill Rate */}
        <div className="crowd-dashboard__stat glass-card">
          <span className="crowd-dashboard__stat-label">
            <Users size={12} style={{ marginRight: 4, verticalAlign: 'middle' }} />
            Venue Fill Rate
          </span>
          <div className="crowd-dashboard__stat-row">
            <span className="crowd-dashboard__stat-value" style={{ color: venueFillPct > 85 ? 'var(--severity-red)' : venueFillPct > 60 ? 'hsl(42, 95%, 55%)' : 'var(--severity-green)' }}>
              {venueFillPct}%
            </span>
          </div>
          <div className="crowd-dashboard__fill-bar">
            <div
              className="crowd-dashboard__fill-bar-inner"
              style={{
                width: `${Math.min(100, venueFillPct)}%`,
                background: venueFillPct > 85 ? 'var(--severity-red)' : venueFillPct > 60 ? 'hsl(42, 95%, 55%)' : 'var(--color-primary)',
              }}
            />
          </div>
        </div>
      </div>

      {/* Phase 5: Last Updated */}
      {lastUpdated && (
        <div className="crowd-dashboard__last-updated">
          <Clock size={12} />
          <span>Last updated: {new Date(lastUpdated).toLocaleTimeString()}</span>
        </div>
      )}

      {/* Main Content: Map + Panel */}
      <div className="crowd-dashboard__content">
        {/* Left: Stadium Map */}
        <div className="crowd-dashboard__map-section glass-card">
          <h3 className="crowd-dashboard__section-title">
            <MapPin size={16} />
            Live Density Map
          </h3>
          <DensityHeatmap
            densityData={densityData}
            selectedZone={selectedZone}
            onSelectZone={selectZone}
            advisories={advisories}
          />
        </div>

        {/* Right: Panel */}
        <div className="crowd-dashboard__panel">
          {/* Zone Detail (if selected) */}
          {selectedZone && (
            <div className="crowd-dashboard__zone-detail glass-card animate-fade-in">
              <h3 className="crowd-dashboard__section-title">
                <TrendingUp size={16} />
                {selectedZone.zone_name}
              </h3>
              <div className="crowd-dashboard__zone-stats">
                <div className="crowd-dashboard__zone-stat">
                  <span className="crowd-dashboard__zone-stat-label">Current</span>
                  <span
                    className="crowd-dashboard__zone-stat-value"
                    style={{ color: getDensityColor(selectedZone.density) }}
                  >
                    {formatDensity(selectedZone.density)}
                  </span>
                </div>
                <div className="crowd-dashboard__zone-stat">
                  <span className="crowd-dashboard__zone-stat-label">Status</span>
                  <span className={`badge badge--${selectedZone.density > 0.8 ? 'red' : selectedZone.density > 0.6 ? 'yellow' : 'green'}`}>
                    {getDensityLabel(selectedZone.density)}
                  </span>
                </div>
                <div className="crowd-dashboard__zone-stat">
                  <span className="crowd-dashboard__zone-stat-label">Headcount</span>
                  <span className="crowd-dashboard__zone-stat-value">
                    {selectedZone.headcount?.toLocaleString()} / {selectedZone.capacity?.toLocaleString()}
                  </span>
                </div>
              </div>

              <div className="crowd-dashboard__zone-trend">
                <span className="crowd-dashboard__zone-trend-label">
                  <Activity size={12} style={{ marginRight: 4, verticalAlign: 'middle' }} />
                  Trend (last 60 min) {zoneForecast.length > 0 && '· Forecast (dashed)'}
                </span>
                <TrendSparkline readings={zoneHistory} forecast={zoneForecast} />
              </div>
            </div>
          )}

          {!selectedZone && (
            <div className="crowd-dashboard__zone-detail glass-card">
              <div className="crowd-dashboard__zone-empty">
                <MapPin size={24} />
                <p>Click a zone on the map to view details</p>
              </div>
            </div>
          )}

          {/* Advisories */}
          <div className="crowd-dashboard__advisories" ref={advisoriesRef}>
            <h3 className="crowd-dashboard__section-title">
              <AlertTriangle size={16} />
              Advisories ({advisories.length})
            </h3>
            {advisories.length === 0 ? (
              <div className="crowd-dashboard__no-alerts glass-card">
                <CheckCircle size={28} style={{ color: 'var(--severity-green)' }} />
                <span className="badge badge--green">ALL CLEAR</span>
                <p>No active advisories. All zones operating normally.</p>
              </div>
            ) : (
              <div className="crowd-dashboard__advisory-list">
                {advisories.map(adv => (
                  <AdvisoryCard key={adv.id} advisory={adv} />
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
