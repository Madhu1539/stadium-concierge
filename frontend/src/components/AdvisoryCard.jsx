import { AlertTriangle, AlertCircle, CheckCircle, ChevronDown, ChevronUp } from 'lucide-react';
import { useState } from 'react';
import { formatRelativeTime } from '../utils/formatters';
import './AdvisoryCard.css';

const SEVERITY_ICONS = {
  green: CheckCircle,
  yellow: AlertCircle,
  red: AlertTriangle,
};

export default function AdvisoryCard({ advisory }) {
  const [expanded, setExpanded] = useState(false);
  const Icon = SEVERITY_ICONS[advisory.severity] || AlertCircle;

  return (
    <div className={`advisory-card glass-card advisory-card--${advisory.severity} animate-slide-up`}>
      <div className="advisory-card__header" onClick={() => setExpanded(!expanded)}>
        <div className="advisory-card__header-left">
          <span className={`badge badge--${advisory.severity}`}>
            <Icon size={12} aria-hidden="true" />
            {advisory.severity.toUpperCase()}
          </span>
          <div className="advisory-card__info">
            <h4 className="advisory-card__headline">{advisory.headline}</h4>
            <span className="advisory-card__meta">
              {advisory.zone_name} · {formatRelativeTime(advisory.created_at)}
            </span>
          </div>
        </div>
        <button className="advisory-card__toggle" aria-label={expanded ? "Collapse briefing details" : "Expand briefing details"}>
          {expanded ? <ChevronUp size={16} aria-hidden="true" /> : <ChevronDown size={16} aria-hidden="true" />}
        </button>
      </div>

      {expanded && (
        <div className="advisory-card__body animate-fade-in">
          {advisory.body_text && (
            <p className="advisory-card__body-text">{advisory.body_text}</p>
          )}
          {advisory.staff_briefing && (
            <div className="advisory-card__briefing">
              <h5>📋 Staff Briefing</h5>
              <p>{advisory.staff_briefing}</p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
