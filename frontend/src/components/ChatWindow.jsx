import { useState, useRef, useEffect } from 'react';
import { Send, Trash2, AlertTriangle } from 'lucide-react';
import ChatBubble from './ChatBubble';
import VoiceButton from './VoiceButton';
import LanguageSelector from './LanguageSelector';
import './ChatWindow.css';

/** Contextual follow-up suggestions based on last assistant response */
const FOLLOW_UP_CHIPS = [
  { keywords: ['food', 'halal', 'vegan', 'eat', 'khana', 'restaurant'], chips: ['📍 Nearest food stand?', '💧 Water refill stations?', '📱 Mobile ordering?'] },
  { keywords: ['seat', 'section', 'gate', 'find'], chips: ['🍕 Food near my section?', '🚻 Nearest restrooms?', '♿ Elevators nearby?'] },
  { keywords: ['wheelchair', 'accessible', 'disability', 'elevator'], chips: ['📞 Accessibility Hotline', '🅿️ Accessible parking?', '🏥 Nearest first aid?'] },
  { keywords: ['medical', 'emergency', 'first aid', 'heart', 'hurt', 'injured'], chips: ['📞 Call 911', '🏥 AED locations?', '👨‍⚕️ Where are paramedics?'] },
  { keywords: ['parking', 'car', 'drive'], chips: ['💰 Parking prices?', '🚇 Public transit instead?', '🚗 Rideshare drop-off?'] },
  { keywords: ['metro', 'bus', 'transit', 'train'], chips: ['🚶 Walking directions?', '🚗 Rideshare pick-up?', '🅿️ Parking available?'] },
  { keywords: ['lost', 'child', 'kid', 'bacha'], chips: ['📞 Guest Services', '🏢 Lost & Found location?', '🆘 Security contact?'] },
  { keywords: ['wifi', 'internet', 'charging', 'phone'], chips: ['🔌 Charging stations?', '📱 Stadium app?', '📍 Find my seat'] },
];

function getSuggestionChips(lastAssistantMessage) {
  if (!lastAssistantMessage) return [];
  const content = lastAssistantMessage.toLowerCase();
  for (const group of FOLLOW_UP_CHIPS) {
    if (group.keywords.some(kw => content.includes(kw))) {
      return group.chips;
    }
  }
  // Default fallback chips
  return ['🍕 Food options', '📍 Find my seat', '🚇 Getting here'];
}

export default function ChatWindow({
  messages,
  isStreaming,
  language,
  onLanguageChange,
  onSendMessage,
  onClearChat,
  speechHook,
}) {
  const [input, setInput] = useState('');
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);

  // Auto-scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  // Handle speech transcript
  useEffect(() => {
    if (speechHook.transcript && !speechHook.isListening) {
      setInput(speechHook.transcript);
      // Auto-send after voice input completes
      if (speechHook.transcript.trim()) {
        onSendMessage(speechHook.transcript.trim());
        setInput('');
      }
    }
  }, [speechHook.transcript, speechHook.isListening, onSendMessage]);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!input.trim() || isStreaming) return;
    onSendMessage(input.trim());
    setInput('');
    inputRef.current?.focus();
  };

  const handleVoiceToggle = () => {
    if (speechHook.isListening) {
      speechHook.stopListening();
    } else {
      speechHook.startListening(language === 'auto' ? 'en-US' : language);
    }
  };

  const handleChipClick = (chip) => {
    // Strip emoji prefix for cleaner query
    const cleanQuery = chip.replace(/^[^\w]*/, '').trim();
    onSendMessage(cleanQuery);
  };

  const handleEmergency = () => {
    onSendMessage('I have a medical emergency. Someone needs help right now.');
  };

  // Get suggestion chips based on last assistant message
  const lastAssistant = [...messages].reverse().find(m => m.role === 'assistant' && !m.isStreaming);
  const chips = !isStreaming && lastAssistant ? getSuggestionChips(lastAssistant.content) : [];

  return (
    <div className="chat-window glass-card">
      {/* Header */}
      <div className="chat-window__header">
        <div className="chat-window__header-left">
          <h2 className="chat-window__title">Stadium Assistant</h2>
          <span className="chat-window__subtitle">Ask anything about the venue</span>
        </div>
        <div className="chat-window__header-right">
          <button
            className="chat-window__emergency-btn"
            onClick={handleEmergency}
            title="Report an emergency"
          >
            <AlertTriangle size={14} />
            <span>SOS</span>
          </button>
          <LanguageSelector value={language} onChange={onLanguageChange} />
          {messages.length > 0 && (
            <button className="chat-window__clear-btn" onClick={onClearChat} title="Clear chat">
              <Trash2 size={14} />
            </button>
          )}
        </div>
      </div>

      {/* Messages */}
      <div className="chat-window__messages">
        {messages.length === 0 && (
          <div className="chat-window__empty">
            <div className="chat-window__empty-icon">🏟️</div>
            <h3>Welcome to MetLife Stadium!</h3>
            <p>I'm your AI concierge for FIFA World Cup 2026. I can help with:</p>
            <div className="chat-window__empty-features">
              <span>📍 Navigation & Seating</span>
              <span>🍕 Food & Dietary Needs</span>
              <span>♿ Accessibility</span>
              <span>🚇 Getting Here</span>
              <span>📋 Stadium Policies</span>
              <span>🚨 Emergency Help</span>
            </div>
            <p className="chat-window__empty-hint">Type a question, tap a Quick Question, or use voice input 🎤</p>
          </div>
        )}
        {messages.map((msg) => (
          <ChatBubble key={msg.id} message={msg} />
        ))}
        {isStreaming && messages.length > 0 && messages[messages.length - 1].content === '' && (
          <div className="chat-window__typing">
            <span className="typing-dot" style={{ animationDelay: '0s' }} />
            <span className="typing-dot" style={{ animationDelay: '0.15s' }} />
            <span className="typing-dot" style={{ animationDelay: '0.3s' }} />
          </div>
        )}

        {/* Follow-up suggestion chips */}
        {chips.length > 0 && !isStreaming && (
          <div className="chat-window__chips animate-fade-in">
            {chips.map((chip) => (
              <button
                key={chip}
                className="chat-window__chip"
                onClick={() => handleChipClick(chip)}
              >
                {chip}
              </button>
            ))}
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Voice transcript preview */}
      {speechHook.isListening && speechHook.transcript && (
        <div className="chat-window__voice-preview">
          <span className="chat-window__voice-label">Listening:</span>
          <span>{speechHook.transcript}</span>
        </div>
      )}

      {/* Input */}
      <form className="chat-window__input-bar" onSubmit={handleSubmit}>
        <VoiceButton
          isListening={speechHook.isListening}
          isSupported={speechHook.isSupported}
          onToggle={handleVoiceToggle}
        />
        <input
          ref={inputRef}
          type="text"
          className="chat-window__input"
          placeholder={speechHook.isListening ? 'Listening...' : 'Type your question...'}
          value={input}
          onChange={e => setInput(e.target.value)}
          disabled={isStreaming || speechHook.isListening}
        />
        <button
          type="submit"
          className="chat-window__send-btn"
          disabled={!input.trim() || isStreaming}
        >
          <Send size={18} />
        </button>
      </form>
    </div>
  );
}
