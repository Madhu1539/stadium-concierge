export const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export const SEVERITY_COLORS = {
  green: 'var(--severity-green)',
  yellow: 'var(--severity-yellow)',
  red: 'var(--severity-red)',
};

export const SEVERITY_BG = {
  green: 'var(--severity-green-bg)',
  yellow: 'var(--severity-yellow-bg)',
  red: 'var(--severity-red-bg)',
};

export const DENSITY_THRESHOLDS = {
  low: 0.4,
  medium: 0.7,
  high: 0.85,
};

export const SUPPORTED_LANGUAGES = [
  { code: 'auto', name: 'Auto-detect', flag: '🌐' },
  { code: 'en', name: 'English', flag: '🇬🇧' },
  { code: 'es', name: 'Español', flag: '🇪🇸' },
  { code: 'fr', name: 'Français', flag: '🇫🇷' },
  { code: 'ar', name: 'العربية', flag: '🇸🇦' },
  { code: 'pt', name: 'Português', flag: '🇧🇷' },
  { code: 'de', name: 'Deutsch', flag: '🇩🇪' },
  { code: 'ja', name: '日本語', flag: '🇯🇵' },
  { code: 'ko', name: '한국어', flag: '🇰🇷' },
  { code: 'zh-cn', name: '中文', flag: '🇨🇳' },
];
