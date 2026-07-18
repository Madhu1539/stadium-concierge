import { NavLink } from 'react-router-dom';
import { MessageCircle, Activity, Zap } from 'lucide-react';
import './Navbar.css';

export default function Navbar() {
  return (
    <nav className="navbar glass-card">
      <div className="navbar__brand">
        <Zap className="navbar__icon" size={24} />
        <span className="navbar__title">AI Stadium Concierge</span>
        <span className="navbar__badge">FIFA 2026</span>
      </div>

      <div className="navbar__links">
        <NavLink to="/" className={({ isActive }) => `navbar__link ${isActive ? 'navbar__link--active' : ''}`}>
          <MessageCircle size={18} />
          <span>AI Concierge</span>
        </NavLink>
        <NavLink to="/crowd" className={({ isActive }) => `navbar__link ${isActive ? 'navbar__link--active' : ''}`}>
          <Activity size={18} />
          <span>Crowd Monitor</span>
        </NavLink>
      </div>

      <div className="navbar__status">
        <span className="navbar__live-dot" />
        <span className="navbar__live-text">Live</span>
      </div>
    </nav>
  );
}
