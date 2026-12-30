import React, { useEffect, useRef, useState } from 'react';
import { Bot, Send, User } from 'lucide-react';
import { Link } from 'react-router-dom';
import { api } from '../lib/api';

interface ChatMsg {
  role: 'user' | 'assistant';
  content: string;
  referenced_jobs?: Array<{ id: string; title: string; company: string; location: string }>;
}

const PROMPTS = [
  'Which jobs suit my resume?',
  'What skills am I missing?',
  'How can I improve my resume?',
  'Prepare me for a Python interview.',
];

export const ChatbotPage: React.FC = () => {
  const [messages, setMessages] = useState<ChatMsg[]>([]);
  const [input, setInput] = useState('');
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [status, setStatus] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    api.get('/chatbot/status').then((r) => setStatus(r.data));
    api.get('/chatbot/history').then((r) => {
      const hist = (r.data.messages || []).map((m: any) => ({ role: m.role, content: m.content }));
      if (hist.length > 0) setMessages(hist);
    });
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const send = async (text: string) => {
    if (!text.trim() || loading) return;
    setMessages((prev) => [...prev, { role: 'user', content: text }]);
    setInput('');
    setLoading(true);
    try {
      const res = await api.post('/chatbot/message', { message: text, session_id: sessionId || undefined });
      setSessionId(res.data.session_id);
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', content: res.data.reply, referenced_jobs: res.data.referenced_jobs },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex flex-col h-[calc(100vh-8rem)] space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2"><Bot className="w-6 h-6 text-brand-600" /> AI Career Assistant</h1>
          <p className="text-xs text-slate-500">
            Engine: {status ? `${status.provider} (${status.model})` : 'Loading...'}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {PROMPTS.map((p) => (
            <button key={p} onClick={() => send(p)} className="text-xs px-3 py-1.5 rounded-full bg-slate-100 dark:bg-slate-800 hover:bg-brand-50 hover:text-brand-700 transition">
              {p}
            </button>
          ))}
        </div>
      </div>

      <div className="card flex-1 overflow-y-auto p-5 space-y-4">
        {messages.length === 0 && (
          <div className="h-full flex flex-col items-center justify-center text-center text-slate-500 text-sm">
            <Bot className="w-10 h-10 text-brand-500 mb-3" />
            <p className="font-medium text-slate-700 dark:text-slate-200">Ask me anything about your resume, skills, or real job listings.</p>
            <p className="text-xs mt-1">I use RAG retrieval over your profile and live jobs stored in MongoDB.</p>
          </div>
        )}

        {messages.map((m, i) => (
          <div key={i} className={`flex gap-3 ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            {m.role === 'assistant' && (
              <div className="w-8 h-8 rounded-full bg-brand-100 dark:bg-brand-900/40 text-brand-600 flex items-center justify-center shrink-0">
                <Bot className="w-4 h-4" />
              </div>
            )}
            <div className={`max-w-[80%] rounded-2xl px-4 py-3 text-sm whitespace-pre-line ${m.role === 'user' ? 'bg-brand-600 text-white' : 'bg-slate-100 dark:bg-slate-800 text-slate-800 dark:text-slate-100'}`}>
              {m.content}
              {m.referenced_jobs && m.referenced_jobs.length > 0 && (
                <div className="mt-3 pt-2 border-t border-slate-300/40 space-y-1">
                  {m.referenced_jobs.map((j) => (
                    <Link key={j.id} to={`/jobs/${j.id}`} className="block text-xs text-brand-600 dark:text-brand-300 hover:underline">
                      → {j.title} at {j.company} ({j.location})
                    </Link>
                  ))}
                </div>
              )}
            </div>
            {m.role === 'user' && (
              <div className="w-8 h-8 rounded-full bg-slate-200 dark:bg-slate-700 flex items-center justify-center shrink-0">
                <User className="w-4 h-4" />
              </div>
            )}
          </div>
        ))}
        {loading && <p className="text-xs text-slate-400">Thinking...</p>}
        <div ref={bottomRef} />
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          send(input);
        }}
        className="flex gap-2"
      >
        <input className="input flex-1" value={input} onChange={(e) => setInput(e.target.value)} placeholder="Ask about matching jobs, missing skills, interview prep..." />
        <button type="submit" disabled={loading || !input.trim()} className="btn-primary px-5">
          <Send className="w-4 h-4" />
        </button>
      </form>
    </div>
  );
};
