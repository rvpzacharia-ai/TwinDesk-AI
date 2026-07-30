import { useState, useRef, useEffect } from 'react';
import api from '../api/client';

/**
 * ChatPanel — Conversational NL query interface for workspace questions.
 */
export default function ChatPanel() {
  const [messages, setMessages] = useState([
    {
      role: 'ai',
      content:
        "Hello! I'm TwinDesk AI, your intelligent workspace assistant. Ask me anything about your desk — where objects are, your posture, work activity, or productivity. Try: \"Where is my phone?\" or \"How's my posture?\"",
    },
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSend = async () => {
    const question = input.trim();
    if (!question || loading) return;

    // Add user message
    setMessages((prev) => [...prev, { role: 'user', content: question }]);
    setInput('');
    setLoading(true);

    try {
      const response = await api.queryWorkspace(question);
      setMessages((prev) => [
        ...prev,
        { role: 'ai', content: response.answer },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: 'ai',
          content:
            "I'm having trouble connecting to the backend. Make sure the FastAPI server is running on port 8000.",
        },
      ]);
    } finally {
      setLoading(false);
      inputRef.current?.focus();
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const suggestions = [
    "Where is my phone?",
    "How's my posture?",
    "What am I doing right now?",
    "What items are on my desk?",
  ];

  return (
    <div className="glass-card chat-container">
      {/* Messages */}
      <div className="chat-messages">
        {messages.map((msg, i) => (
          <div key={i} className={`chat-message ${msg.role}`}>
            <div className="chat-message-label">
              {msg.role === 'ai' ? '🤖 TwinDesk AI' : '👤 You'}
            </div>
            {msg.content}
          </div>
        ))}

        {loading && (
          <div className="chat-typing">
            <div className="chat-typing-dot" />
            <div className="chat-typing-dot" />
            <div className="chat-typing-dot" />
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Quick Suggestions (show when only the intro message) */}
      {messages.length <= 1 && (
        <div style={{
          display: 'flex',
          gap: '0.5rem',
          padding: '0 1.5rem 0.5rem',
          flexWrap: 'wrap',
        }}>
          {suggestions.map((s) => (
            <button
              key={s}
              onClick={() => { setInput(s); inputRef.current?.focus(); }}
              style={{
                padding: '0.375rem 0.75rem',
                background: 'rgba(0, 212, 255, 0.08)',
                border: '1px solid rgba(0, 212, 255, 0.15)',
                borderRadius: 'var(--radius-full)',
                fontSize: 'var(--font-xs)',
                color: 'var(--accent-cyan)',
                cursor: 'pointer',
                transition: 'all 0.15s ease',
              }}
              onMouseEnter={(e) => {
                e.target.style.background = 'rgba(0, 212, 255, 0.15)';
              }}
              onMouseLeave={(e) => {
                e.target.style.background = 'rgba(0, 212, 255, 0.08)';
              }}
            >
              {s}
            </button>
          ))}
        </div>
      )}

      {/* Input */}
      <div className="chat-input-area">
        <input
          ref={inputRef}
          className="chat-input"
          type="text"
          placeholder="Ask about your workspace..."
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          disabled={loading}
          id="chat-input"
        />
        <button
          className="chat-send-btn"
          onClick={handleSend}
          disabled={!input.trim() || loading}
          aria-label="Send message"
          id="chat-send"
        >
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <line x1="22" y1="2" x2="11" y2="13" />
            <polygon points="22 2 15 22 11 13 2 9 22 2" />
          </svg>
        </button>
      </div>
    </div>
  );
}
