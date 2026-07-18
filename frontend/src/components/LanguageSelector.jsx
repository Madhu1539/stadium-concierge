import { Globe } from 'lucide-react';
import { SUPPORTED_LANGUAGES } from '../utils/constants';
import './LanguageSelector.css';

export default function LanguageSelector({ value, onChange }) {
  const selected = SUPPORTED_LANGUAGES.find(l => l.code === value) || SUPPORTED_LANGUAGES[0];

  return (
    <div className="lang-selector">
      <Globe size={14} className="lang-selector__icon" />
      <select
        className="lang-selector__select"
        value={value}
        onChange={e => onChange(e.target.value)}
        aria-label="Select language"
      >
        {SUPPORTED_LANGUAGES.map(lang => (
          <option key={lang.code} value={lang.code}>
            {lang.flag} {lang.name}
          </option>
        ))}
      </select>
    </div>
  );
}
