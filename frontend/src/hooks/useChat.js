import { useState, useCallback, useRef } from 'react';
import { streamChat } from '../api/chatApi';

/**
 * Custom hook for managing chat state, streaming, and history.
 */
export function useChat() {
  const [messages, setMessages] = useState([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [sessionId, setSessionId] = useState(null);
  const [language, setLanguage] = useState('auto');
  const [detectedLanguage, setDetectedLanguage] = useState('en');
  const abortRef = useRef(null);

  const sendMessage = useCallback(async (text) => {
    if (!text.trim() || isStreaming) return;

    // Add user message
    const userMsg = { role: 'user', content: text, id: Date.now() };
    const assistantMsg = { role: 'assistant', content: '', id: Date.now() + 1, sources: [], isStreaming: true };

    setMessages(prev => [...prev, userMsg, assistantMsg]);
    setIsStreaming(true);

    try {
      const response = await streamChat(sessionId, text, language);

      if (!response.ok) {
        throw new Error(`Server error: ${response.status}`);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const data = JSON.parse(line.slice(6));

              if (data.done) {
                // Final event — update session info
                if (data.session_id) setSessionId(data.session_id);
                if (data.detected_language) setDetectedLanguage(data.detected_language);

                setMessages(prev => prev.map(m =>
                  m.id === assistantMsg.id
                    ? { ...m, sources: data.sources || [], isStreaming: false }
                    : m
                ));
              } else if (data.token) {
                // Append token to assistant message
                setMessages(prev => prev.map(m =>
                  m.id === assistantMsg.id
                    ? { ...m, content: m.content + data.token }
                    : m
                ));
              }
            } catch {
              // Ignore parse errors for malformed SSE chunks
            }
          }
        }
      }
    } catch (error) {
      console.error('Chat error:', error);
      setMessages(prev => prev.map(m =>
        m.id === assistantMsg.id
          ? { ...m, content: 'Sorry, I encountered an error. Please try again.', isStreaming: false }
          : m
      ));
    } finally {
      setIsStreaming(false);
    }
  }, [sessionId, language, isStreaming]);

  const clearChat = useCallback(() => {
    setMessages([]);
    setSessionId(null);
  }, []);

  return {
    messages,
    isStreaming,
    sessionId,
    language,
    setLanguage,
    detectedLanguage,
    sendMessage,
    clearChat,
  };
}
