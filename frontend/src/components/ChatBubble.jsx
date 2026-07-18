import ReactMarkdown from 'react-markdown';
import { Bot, User, ChevronDown, ChevronUp, ThumbsUp, ThumbsDown, BookOpen } from 'lucide-react';
import { useState } from 'react';
import './ChatBubble.css';

/** Map source filenames to user-friendly labels */
function friendlySourceLabel(src) {
  const title = src.title || src.file || 'Stadium Guide';
  // Remove the "filename > " prefix pattern and clean up
  const parts = title.split(' > ');
  return parts.length > 1 ? parts[parts.length - 1] : title;
}

export default function ChatBubble({ message }) {
  const [showSources, setShowSources] = useState(false);
  const [feedback, setFeedback] = useState(null); // null | 'up' | 'down'
  const isUser = message.role === 'user';

  // Only show sources with relevance > 50%
  const relevantSources = (message.sources || []).filter(s => s.score >= 0.5);
  const hasSources = relevantSources.length > 0;

  const handleFeedback = (type) => {
    setFeedback(prev => prev === type ? null : type);
    // Future: POST to /api/chat/feedback
  };

  return (
    <div className={`chat-bubble animate-fade-in ${isUser ? 'chat-bubble--user' : 'chat-bubble--assistant'}`}>
      <div className="chat-bubble__avatar">
        {isUser ? <User size={18} /> : <Bot size={18} />}
      </div>

      <div className="chat-bubble__body">
        <div className="chat-bubble__content">
          {isUser ? (
            <p>{message.content}</p>
          ) : (
            <>
              <ReactMarkdown>{message.content}</ReactMarkdown>
              {message.isStreaming && (
                <span className="chat-bubble__cursor">▊</span>
              )}
            </>
          )}
        </div>

        {/* Sources + Feedback row for assistant messages */}
        {!isUser && !message.isStreaming && (
          <div className="chat-bubble__footer">
            {hasSources && (
              <div className="chat-bubble__sources">
                <button
                  className="chat-bubble__sources-toggle"
                  onClick={() => setShowSources(!showSources)}
                >
                  <BookOpen size={12} />
                  <span>Based on {relevantSources.length} source{relevantSources.length > 1 ? 's' : ''}</span>
                  {showSources ? <ChevronUp size={12} /> : <ChevronDown size={12} />}
                </button>

                {showSources && (
                  <div className="chat-bubble__sources-list animate-fade-in">
                    {relevantSources.map((src, i) => (
                      <div key={i} className="chat-bubble__source-item">
                        <span className="chat-bubble__source-file">📄 {friendlySourceLabel(src)}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}

            {/* Feedback buttons */}
            <div className="chat-bubble__feedback">
              <button
                className={`chat-bubble__feedback-btn ${feedback === 'up' ? 'chat-bubble__feedback-btn--active' : ''}`}
                onClick={() => handleFeedback('up')}
                title="Helpful"
              >
                <ThumbsUp size={12} />
              </button>
              <button
                className={`chat-bubble__feedback-btn ${feedback === 'down' ? 'chat-bubble__feedback-btn--active-down' : ''}`}
                onClick={() => handleFeedback('down')}
                title="Not helpful"
              >
                <ThumbsDown size={12} />
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
