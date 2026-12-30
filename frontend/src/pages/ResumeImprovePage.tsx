import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { GitCompare, Save, Wand2 } from 'lucide-react';
import { api, getApiError } from '../lib/api';
import { Resume } from '../types';

export const ResumeImprovePage: React.FC = () => {
  const [params] = useSearchParams();
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [selectedId, setSelectedId] = useState(params.get('id') || '');
  const [targetRole, setTargetRole] = useState('');
  const [improved, setImproved] = useState('');
  const [note, setNote] = useState('');
  const [loading, setLoading] = useState(false);
  const [compareA, setCompareA] = useState('');
  const [compareB, setCompareB] = useState('');
  const [comparison, setComparison] = useState<any>(null);
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');

  const loadResumes = () => {
    api.get('/resumes').then((res) => {
      const list = res.data.resumes || [];
      setResumes(list);
      if (!selectedId && list.length > 0) setSelectedId(list[0].id);
      if (list.length >= 2) {
        setCompareA((a) => a || list[1].id);
        setCompareB((b) => b || list[0].id);
      }
    });
  };

  useEffect(() => {
    loadResumes();
  }, []);

  const handleImprove = async () => {
    if (!selectedId) return;
    setLoading(true);
    setErr('');
    setMsg('');
    try {
      const res = await api.post('/resumes/improve', { resume_id: selectedId, target_role: targetRole || undefined });
      setImproved(res.data.improved_text);
      setNote(res.data.note);
    } catch (e) {
      setErr(getApiError(e));
    } finally {
      setLoading(false);
    }
  };

  const handleSaveVersion = async () => {
    if (!improved.trim()) return;
    setErr('');
    try {
      const res = await api.post('/resumes/versions', {
        title: `Improved ${targetRole || 'Resume'} v${resumes.length + 1}`,
        content: improved,
        target_role: targetRole,
      });
      setMsg(`Saved as version ${res.data.resume.version}. You can download its PDF from Resume Analysis.`);
      loadResumes();
    } catch (e) {
      setErr(getApiError(e));
    }
  };

  const handleCompare = async () => {
    if (!compareA || !compareB) return;
    setErr('');
    try {
      const res = await api.get(`/resumes/compare?version_a=${compareA}&version_b=${compareB}`);
      setComparison(res.data);
    } catch (e) {
      setErr(getApiError(e));
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Resume Improvement & Version Compare</h1>
        <p className="text-sm text-slate-500">Rewrite into an ATS-friendly format, save new versions, and compare changes.</p>
      </div>

      {msg && <div className="p-3 rounded-xl bg-emerald-50 dark:bg-emerald-900/30 text-emerald-700 text-sm">{msg}</div>}
      {err && <div className="p-3 rounded-xl bg-red-50 dark:bg-red-900/30 text-red-700 text-sm">{err}</div>}

      <div className="card p-6 space-y-4">
        <div className="grid md:grid-cols-3 gap-4">
          <select className="input" value={selectedId} onChange={(e) => setSelectedId(e.target.value)}>
            <option value="">Select resume...</option>
            {resumes.map((r) => <option key={r.id} value={r.id}>v{r.version}: {r.title}</option>)}
          </select>
          <input className="input" placeholder="Target role (optional)" value={targetRole} onChange={(e) => setTargetRole(e.target.value)} />
          <button onClick={handleImprove} disabled={loading || !selectedId} className="btn-primary">
            <Wand2 className="w-4 h-4" /> {loading ? 'Generating...' : 'Generate Improved Resume'}
          </button>
        </div>

        {note && <p className="text-xs text-slate-500">{note}</p>}

        {improved && (
          <div className="space-y-3">
            <textarea className="input font-mono text-xs min-h-[320px]" value={improved} onChange={(e) => setImproved(e.target.value)} />
            <button onClick={handleSaveVersion} className="btn-primary">
              <Save className="w-4 h-4" /> Save as New Resume Version
            </button>
          </div>
        )}
      </div>

      <div className="card p-6 space-y-4">
        <h2 className="font-semibold flex items-center gap-2"><GitCompare className="w-4 h-4" /> Compare Resume Versions</h2>
        <div className="grid md:grid-cols-3 gap-4">
          <select className="input" value={compareA} onChange={(e) => setCompareA(e.target.value)}>
            <option value="">Version A</option>
            {resumes.map((r) => <option key={r.id} value={r.id}>v{r.version}: {r.title}</option>)}
          </select>
          <select className="input" value={compareB} onChange={(e) => setCompareB(e.target.value)}>
            <option value="">Version B</option>
            {resumes.map((r) => <option key={r.id} value={r.id}>v{r.version}: {r.title}</option>)}
          </select>
          <button onClick={handleCompare} disabled={!compareA || !compareB} className="btn-secondary">Compare</button>
        </div>

        {comparison && (
          <div className="space-y-3 text-sm">
            <div className="flex flex-wrap gap-2">
              <span className="badge bg-emerald-50 text-emerald-700">Added Skills: {comparison.added_skills?.join(', ') || 'None'}</span>
              <span className="badge bg-rose-50 text-rose-700">Removed Skills: {comparison.removed_skills?.join(', ') || 'None'}</span>
            </div>
            <pre className="p-4 rounded-xl bg-slate-900 text-slate-100 text-xs overflow-x-auto max-h-72">{comparison.diff || 'No line differences detected.'}</pre>
          </div>
        )}
      </div>
    </div>
  );
};
