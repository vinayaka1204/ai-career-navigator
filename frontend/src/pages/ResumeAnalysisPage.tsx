import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { AlertCircle, CheckCircle2, Download, FileUp, Wand2 } from 'lucide-react';
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { api } from '../lib/api';
import { Resume, ResumeAnalysis } from '../types';
import { LoadingSpinner } from '../components/LoadingSpinner';
import { EmptyState } from '../components/EmptyState';
import { ScoreGauge } from '../components/ScoreGauge';

export const ResumeAnalysisPage: React.FC = () => {
  const [params] = useSearchParams();
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [selectedId, setSelectedId] = useState(params.get('id') || '');
  const [resume, setResume] = useState<Resume | null>(null);
  const [analysis, setAnalysis] = useState<ResumeAnalysis | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get('/resumes').then((res) => {
      const list = res.data.resumes || [];
      setResumes(list);
      if (!selectedId && list.length > 0) setSelectedId(list[0].id);
      if (list.length === 0) setLoading(false);
    });
  }, []);

  useEffect(() => {
    if (!selectedId) return;
    setLoading(true);
    api.get(`/resumes/${selectedId}`)
      .then((res) => {
        setResume(res.data.resume);
        setAnalysis(res.data.analysis);
      })
      .finally(() => setLoading(false));
  }, [selectedId]);

  const downloadPdf = async () => {
    if (!resume) return;
    const res = await api.get(`/resumes/${resume.id}/download-pdf`, { responseType: 'blob' });
    const url = window.URL.createObjectURL(res.data);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${resume.title || 'resume'}.pdf`;
    a.click();
    window.URL.revokeObjectURL(url);
  };

  if (loading) return <LoadingSpinner label="Analyzing resume details..." />;
  if (!resumes.length || !analysis) {
    return (
      <EmptyState
        icon={FileUp}
        title="No resumes uploaded yet"
        description="Upload your first PDF or DOCX resume to receive ATS compatibility scoring, skill extraction, and actionable feedback."
        action={<Link to="/resumes/upload" className="btn-primary">Upload Resume</Link>}
      />
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Resume Analysis</h1>
          <p className="text-sm text-slate-500">Automated structural, keyword, grammar, and ATS readiness evaluation.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <select className="input w-auto" value={selectedId} onChange={(e) => setSelectedId(e.target.value)}>
            {resumes.map((r) => (
              <option key={r.id} value={r.id}>v{r.version}: {r.title}</option>
            ))}
          </select>
          <button onClick={downloadPdf} className="btn-secondary"><Download className="w-4 h-4" /> PDF</button>
          <Link to={`/resumes/improve?id=${resume?.id}`} className="btn-primary"><Wand2 className="w-4 h-4" /> Improve</Link>
        </div>
      </div>

      <div className="p-3 rounded-xl bg-amber-50 dark:bg-amber-900/20 border border-amber-200 dark:border-amber-800 text-xs text-amber-800 dark:text-amber-300">
        {analysis.disclaimer}
      </div>

      <div className="grid md:grid-cols-3 gap-6">
        <div className="card p-6 flex items-center justify-around">
          <ScoreGauge score={analysis.ats_score} label="ATS Compatibility" />
          <ScoreGauge score={analysis.quality_score} label="Quality Score" />
        </div>
        <div className="card p-6 md:col-span-2">
          <h2 className="font-semibold mb-3">Score Breakdown</h2>
          <div className="h-44">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analysis.score_breakdown || []}>
                <XAxis dataKey="metric" tick={{ fontSize: 11 }} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="score" fill="#6366f1" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="grid md:grid-cols-2 gap-6">
        <div className="card p-6">
          <h2 className="font-semibold mb-3">Extracted Technical Skills</h2>
          <div className="flex flex-wrap gap-2">
            {(analysis.technical_skills || []).length ? analysis.technical_skills.map((s) => (
              <span key={s} className="badge bg-brand-50 text-brand-700 dark:bg-brand-900/40 dark:text-brand-300">{s}</span>
            )) : <span className="text-sm text-slate-500">No technical skills detected.</span>}
          </div>
          {(analysis.missing_skills || []).length > 0 && (
            <>
              <h3 className="font-semibold text-sm mt-5 mb-2">Missing / Suggested Keywords</h3>
              <div className="flex flex-wrap gap-2">
                {analysis.missing_skills.map((s) => (
                  <span key={s} className="badge bg-rose-50 text-rose-700 dark:bg-rose-900/30 dark:text-rose-300">{s}</span>
                ))}
              </div>
            </>
          )}
        </div>

        <div className="card p-6">
          <h2 className="font-semibold mb-3">Section Analysis</h2>
          <div className="space-y-2">
            {(analysis.section_analysis || []).map((sec) => (
              <div key={sec.section} className="flex items-center justify-between text-sm py-1.5 border-b border-slate-100 dark:border-slate-800 last:border-0">
                <span className="flex items-center gap-2 font-medium">
                  {sec.present ? <CheckCircle2 className="w-4 h-4 text-emerald-500" /> : <AlertCircle className="w-4 h-4 text-amber-500" />}
                  {sec.section}
                </span>
                <span className="text-xs text-slate-500">{sec.note}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="grid md:grid-cols-2 gap-6">
        <div className="card p-6">
          <h2 className="font-semibold mb-3">Improvement Recommendations</h2>
          <ul className="space-y-2 text-sm text-slate-700 dark:text-slate-300 list-disc pl-5">
            {(analysis.improvement_suggestions || []).map((tip, i) => <li key={i}>{tip}</li>)}
          </ul>
        </div>
        <div className="card p-6">
          <h2 className="font-semibold mb-3">Formatting & Grammar Checks</h2>
          <ul className="space-y-2 text-sm text-slate-700 dark:text-slate-300 list-disc pl-5">
            {(analysis.formatting_recommendations || []).map((tip, i) => <li key={`f-${i}`}>{tip}</li>)}
            {(analysis.grammar_suggestions || []).map((g, i) => (
              <li key={`g-${i}`}><strong>{g.issue}:</strong> {g.suggestion}</li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
};
