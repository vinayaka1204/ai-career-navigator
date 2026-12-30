import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { MessageSquareCode, Mic } from 'lucide-react';
import { api } from '../lib/api';

export const InterviewPrepPage: React.FC = () => {
  const [params] = useSearchParams();
  const [role, setRole] = useState('Software Engineer');
  const [company, setCompany] = useState('');
  const [type, setType] = useState('mixed');
  const [difficulty, setDifficulty] = useState('medium');
  const [sessions, setSessions] = useState<any[]>([]);
  const [active, setActive] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const loadSessions = () => {
    api.get('/interviews').then((r) => setSessions(r.data.interviews || []));
  };

  useEffect(() => {
    loadSessions();
  }, []);

  const generate = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await api.post('/interviews/generate', {
        job_id: params.get('jobId') || undefined,
        role,
        company,
        interview_type: type,
        difficulty,
        count: 8,
      });
      setActive(res.data.interview);
      loadSessions();
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-2xl font-bold">Interview Preparation</h1>
        <Link to="/mock-interview" className="btn-primary"><Mic className="w-4 h-4" /> Open Voice Mock Interview</Link>
      </div>

      <form onSubmit={generate} className="card p-5 grid sm:grid-cols-2 lg:grid-cols-5 gap-3">
        <input className="input" value={role} onChange={(e) => setRole(e.target.value)} placeholder="Target Role" required />
        <input className="input" value={company} onChange={(e) => setCompany(e.target.value)} placeholder="Company (optional)" />
        <select className="input" value={type} onChange={(e) => setType(e.target.value)}>
          <option value="mixed">Mixed (Tech + HR + Coding)</option>
          <option value="technical">Technical</option>
          <option value="hr">HR / Behavioral</option>
          <option value="coding">Coding</option>
        </select>
        <select className="input" value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
          <option value="easy">Easy</option>
          <option value="medium">Medium</option>
          <option value="hard">Hard</option>
        </select>
        <button type="submit" disabled={loading} className="btn-primary">
          <MessageSquareCode className="w-4 h-4" /> {loading ? 'Generating...' : 'Generate Set'}
        </button>
      </form>

      {active && (
        <div className="card p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="font-bold text-lg">{active.role} {active.company ? `at ${active.company}` : ''}</h2>
            <Link to={`/mock-interview?sessionId=${active.id}`} className="btn-secondary text-xs">Practice Live</Link>
          </div>
          <div className="space-y-3">
            {(active.questions || []).map((q: any, i: number) => (
              <div key={q.id} className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/60">
                <div className="flex items-center gap-2 mb-1">
                  <span className="badge bg-brand-50 text-brand-700 capitalize">{q.category}</span>
                  <span className="text-xs text-slate-500">Question {i + 1}</span>
                </div>
                <p className="font-medium text-sm">{q.question}</p>
                <p className="text-xs text-slate-500 mt-1">Tip: {q.tips}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {sessions.length > 0 && (
        <div className="card p-6">
          <h2 className="font-semibold mb-3">Interview History</h2>
          <div className="space-y-2">
            {sessions.map((s) => (
              <div key={s.id} className="flex flex-wrap items-center justify-between gap-2 py-2 border-b border-slate-100 dark:border-slate-800 last:border-0 text-sm">
                <div>
                  <span className="font-medium">{s.role}</span> {s.company && <span className="text-slate-500">• {s.company}</span>}
                  <span className="ml-2 text-xs text-slate-400 capitalize">{s.interview_type} • Avg Score: {s.average_score ?? 0}/100</span>
                </div>
                <button onClick={() => setActive(s)} className="text-xs text-brand-600 hover:underline">View</button>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
