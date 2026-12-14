import { useState, type FormEvent } from 'react';
import './App.css';

function isAgentResponse(data: unknown): data is { response: string } {
  return (
    typeof data === 'object' &&
    data !== null &&
    'response' in data &&
    typeof data.response === 'string'
  );
}

export default function App() {
  const [input, setInput] = useState('');
  const [chatLog, setChatLog] = useState<{ role: 'user' | 'agent'; text: string }[]>([]);
  const [loading, setLoading] = useState(false);

  const handleSend = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (!input.trim()) return;

    const userMessage = input;
    const history = chatLog.slice(-20).map((message) => ({
      role: message.role === 'agent' ? 'assistant' as const : 'user' as const,
      content: message.text,
    }));
    setChatLog((prev) => [...prev, { role: 'user', text: userMessage }]);
    setInput('');
    setLoading(true);

    try {
      const apiBaseUrl = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';
      const response = await fetch(`${apiBaseUrl.replace(/\/$/, '')}/api/agent`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: userMessage, history }),
      });

      if (!response.ok) {
        throw new Error(`Request failed with status ${response.status}`);
      }

      const data: unknown = await response.json();
      if (!isAgentResponse(data)) {
        throw new Error('The AI service returned an invalid response');
      }

      setChatLog((prev) => [...prev, { role: 'agent', text: data.response }]);
    } catch (error) {
      console.error('Fel vid fetch:', error);
      setChatLog((prev) => [...prev, { role: 'agent', text: 'Ett fel uppstod vid kontakt med chattis.' }]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="chat-app">
      <h2>🤖 Min AI-Agent</h2>
      
      <div className="chat-log">
        {chatLog.length === 0 && <p className="chat-empty">Skriv något för att starta konversationen...</p>}
        {chatLog.map((msg, index) => (
          <div key={index} className={`chat-message chat-message-${msg.role}`}>
            <span className={`chat-bubble chat-bubble-${msg.role}`}>
              <strong>{msg.role === 'user' ? 'Du: ' : 'Chattis: '}</strong>
              {msg.text}
            </span>
          </div>
        ))}
        {loading && <p className="chat-loading">Chattis tänker...</p>}
      </div>

      <form className="chat-form" onSubmit={handleSend}>
        <input 
          type="text" 
          value={input} 
          onChange={(e) => setInput(e.target.value)} 
          placeholder="Ställ en fråga till din chattis..." 
          disabled={loading}
        />
        <button type="submit" disabled={loading}>
          Skicka
        </button>
      </form>
    </div>
  );
}
