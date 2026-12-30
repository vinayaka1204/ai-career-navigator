import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Copy, Download, FileText, Save, Trash2 } from 'lucide-react';
import { api } from '../lib/api';

export const CoverLetterPage: React.FC = () => {
  const [params] = useSearchParams();
  const [letters, setLetters] = useState<any[]>([]);
  const [company, setCompany] = useState(params.get('company') || '');
  const [title, setTitle] = useState(params.get('title') || '');
  const [jd, setJd] = useState('');
  const [tone, setTone] = useState('professional');
  const [active, setActive] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const load = () => {
    api.get('/cover-letters').then((r) => setLetters(r.data.cover_letters || []));
  };

  useEffect(() => {
    load();
  }, []);

  const generate = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await api.post('/cover-letters/generate', {
        job_id: params.get('jobId') || undefined,
        company_name: company,
        job_title: title,
        job_description: jd,
        tone,
      });
      setActive(res.data.cover_letter);
      load();
    } finally {
      setLoading(false);
    }
  };

  const saveEdit = async () => {
    if (!active) return;
    await api.put(`/cover-letters/${active.id}`, { content: active.content, title: active.title });
    load();
  };

  const downloadPdf = async (id: string) => {
    const res = await api.get(`/cover-letters/${id}/download-pdf`, { responseType: 'blob' });
    const url = window.URL.createObjectURL(res.data);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'cover_letter.pdf';
    a.click();
    window.URL.revokeObjectURL(url);
  };

  const remove = async (id: string) => {
    await api.delete(`/cover-letters/${id}`);
    if (active?.id === id) setActive(null);
    load();
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">AI Cover Letter Generator</h1>
      <form onSubmit={generate} className="card p-6 space-y-4">
        <div className="grid md:grid-cols-3 gap-4">
          <input className="input" required placeholder="Company Name" value={company} onChange={(e) => setCompany(e.target.value)} />
          <input className="input" required placeholder="Job Title" value={title} onChange={(e) => setTitle(e.target.value)} />
          <select className="input" value={tone} onChange={(e) => setTone(e.target.value)}>
            <option value="professional">Professional</option>
            <option value="enthusiastic">Enthusiastic</option>
            <option value="concise">Concise</option>
          </select>
        </div>
        <textarea className="input min-h-[90px]" placeholder="Paste job description (optional)" value={jd} onChange={(e) => setJd(e.target.value)} />
        <button type="submit" disabled={loading} className="btn-primary">
          <FileText className="w-4 h-4" /> {loading ? 'Generating...' : 'Generate Cover Letter'}
        </button>
      </form>

      {active && (
        <div className="card p-6 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <input className="input max-w-sm font-semibold" value={active.title} onChange={(e) => setActive({ ...active, title: e.target.value })} />
            <div className="flex gap-2">
              <button onClick={() => navigator.clipboard.writeText(active.content)} className="btn-secondary text-xs"><Copy className="w-3.5 h-3.5" /> Copy</button>
              <button onClick={saveEdit} className="btn-secondary text-xs"><Save className="w-3.5 h-3.5" /> Save</button>
              <button onClick={() => downloadPdf(active.id)} className="btn-primary text-xs"><Download className="w-3.5 h-3.5" /> PDF</button>
            </div>
          </div>
          <textarea className="input min-h-[260px] text-sm leading-relaxed" value={active.content} onChange={(e) => setActive({ ...active, content: e.target.value })} />
        </div>
      )}

      {letters.length > 0 && (
        <div className="card p-6 space-y-2">
          <h2 className="font-semibold mb-2">Saved Cover Letters</h2>
          {letters.map((l) => (
            <div key={l.id} className="flex items-center justify-between py-2 border-b border-slate-100 dark:border-slate-800 last:border-0 text-sm">
              <button onClick={() => setActive(l)} className="font-medium hover:text-brand-600 text-left">{l.title}</button>
              <div className="flex gap-3">
                <button onClick={() => downloadPdf(l.id)} className="text-xs text-brand-600 hover:underline">PDF</button>
                <button onClick={() => remove(l.id)} className="text-slate-400 hover:text-red-500"><Trash2 className="w-4 h-4" /></button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
