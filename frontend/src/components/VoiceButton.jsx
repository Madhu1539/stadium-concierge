import { Mic, MicOff } from 'lucide-react';
import './VoiceButton.css';

export default function VoiceButton({ isListening, isSupported, onToggle }) {
  if (!isSupported) return null;

  return (
    <button
      className={`voice-btn ${isListening ? 'voice-btn--active' : ''}`}
      onClick={onToggle}
      title={isListening ? 'Stop listening' : 'Start voice input'}
      aria-label={isListening ? 'Stop voice input' : 'Start voice input'}
    >
      {isListening ? <MicOff size={18} /> : <Mic size={18} />}
      {isListening && <span className="voice-btn__ring" />}
    </button>
  );
}
