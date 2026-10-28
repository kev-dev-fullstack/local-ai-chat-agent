import { useState, type FormEvent } from 'react';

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
    setChatLog((prev) => [...prev, { role: 'user', text: userMessage }]);
    setInput('');
    setLoading(true);

    try {
      const apiBaseUrl = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';
      const response = await fetch(`${apiBaseUrl.replace(/\/$/, '')}/api/agent`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: userMessage }),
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
    <div style={{ maxWidth: '600px', margin: '50px auto', padding: '20px', fontFamily: 'sans-serif' }}>
      <h2>🤖 Min AI-Agent</h2>
      
      <div style={{ border: '1px solid #ccc', borderRadius: '8px', padding: '15px', height: '400px', overflowY: 'auto', marginBottom: '20px', backgroundColor: '#f9f9f9' }}>
        {chatLog.length === 0 && <p style={{ color: '#888', textAlign: 'center' }}>Skriv något för att starta konversationen...</p>}
        {chatLog.map((msg, index) => (
          <div key={index} style={{ textAlign: msg.role === 'user' ? 'right' : 'left', margin: '10px 0' }}>
            <span style={{ display: 'inline-block', padding: '10px', borderRadius: '12px', backgroundColor: msg.role === 'user' ? '#0070f3' : '#e5e5ea', color: msg.role === 'user' ? '#fff' : '#000', maxWidth: '80%' }}>
              <strong>{msg.role === 'user' ? 'Du: ' : 'Chattis: '}</strong>
              {msg.text}
            </span>
          </div>
        ))}
        {loading && <p style={{ color: '#888', fontStyle: 'italic' }}>Chattis tänker...</p>}
      </div>

      <form onSubmit={handleSend} style={{ display: 'flex', gap: '10px' }}>
        <input 
          type="text" 
          value={input} 
          onChange={(e) => setInput(e.target.value)} 
          placeholder="Ställ en fråga till din chattis..." 
          disabled={loading}
          style={{ flexGrow: 1, padding: '10px', borderRadius: '4px', border: '1px solid #ccc' }}
        />
        <button type="submit" disabled={loading} style={{ padding: '10px 20px', backgroundColor: '#0070f3', color: 'white', border: 'none', borderRadius: '4px', cursor: 'pointer' }}>
          Skicka
        </button>
      </form>
    </div>
  );
}
