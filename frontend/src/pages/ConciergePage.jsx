import { useChat } from '../hooks/useChat';
import { useSpeech } from '../hooks/useSpeech';
import ChatWindow from '../components/ChatWindow';
import { MapPin, Utensils, Accessibility, Shield, HelpCircle, AlertTriangle, Heart } from 'lucide-react';
import './ConciergePage.css';

const QUICK_ACTIONS = [
  { icon: AlertTriangle, label: 'Emergency Help', prompt: 'I have a medical emergency. Someone needs help right now.', variant: 'emergency' },
  { icon: MapPin, label: 'Find my seat', prompt: 'How do I find my seat? I have a ticket for Section 115.' },
  { icon: Utensils, label: 'Food options', prompt: 'What food options are available? I need halal food.' },
  { icon: Accessibility, label: 'Accessibility', prompt: 'Where are the wheelchair-accessible entrances and elevators?' },
  { icon: Heart, label: 'Pregnant / Elderly', prompt: 'What accommodations are available for pregnant women and elderly visitors?' },
  { icon: Shield, label: 'Bag policy', prompt: 'What is the stadium bag policy? What items are prohibited?' },
  { icon: HelpCircle, label: 'Getting here', prompt: 'How do I get to the stadium by public transit?' },
];

export default function ConciergePage() {
  const chat = useChat();
  const speech = useSpeech();

  const handleQuickAction = (prompt) => {
    chat.sendMessage(prompt);
  };

  return (
    <div className="concierge-page">
      {/* Sidebar — Quick Actions */}
      <aside className="concierge-page__sidebar">
        <h3 className="concierge-page__sidebar-title">Quick Questions</h3>
        <div className="concierge-page__actions">
          {QUICK_ACTIONS.map((action) => (
            <button
              key={action.label}
              className={`concierge-page__action-btn glass-card ${action.variant === 'emergency' ? 'concierge-page__action-btn--emergency' : ''}`}
              onClick={() => handleQuickAction(action.prompt)}
              disabled={chat.isStreaming}
            >
              <action.icon size={18} className="concierge-page__action-icon" />
              <span>{action.label}</span>
            </button>
          ))}
        </div>

        <div className="concierge-page__sidebar-info">
          <p>🌐 Supports 10+ languages</p>
          <p>🎤 Voice input available</p>
          <p>📚 RAG-powered answers</p>
        </div>
      </aside>

      {/* Main Chat Area */}
      <main className="concierge-page__chat">
        <ChatWindow
          messages={chat.messages}
          isStreaming={chat.isStreaming}
          language={chat.language}
          onLanguageChange={chat.setLanguage}
          onSendMessage={chat.sendMessage}
          onClearChat={chat.clearChat}
          speechHook={speech}
        />
      </main>
    </div>
  );
}
