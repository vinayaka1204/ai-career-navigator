import React, { useState } from 'react';
import { Target } from 'lucide-react';
import { api } from '../lib/api';
import { ScoreGauge } from '../components/ScoreGauge';

export const SkillGapPage: React.FC = () => {
  const [targetRole, setTargetRole] = useState('Backend Developer');
  const [gap, setGap] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const analyze = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await api.post('/career/skill-gap', { target_role: targetRole });
      setGap(res.data);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Skill Gap Analysis</h1>
      <form onSubmit={analyze} className="card p-5 flex flex-wrap gap-3">
        <input className="input flex-1 min-w-[240px]" value={targetRole} onChange={(e) => setTargetRole(e.target.value)} placeholder="Target role (e.g. AI Engineer, Data Scientist)" />
        <button type="submit" disabled={loading} className="btn-primary">
          <Target className="w-4 h-4" /> {loading ? 'Analyzing...' : 'Analyze Skill Gap'}
        </button>
      </form>

      {gap && (
        <div className="space-y-6">
          <div className="card p-6 grid md:grid-cols-3 gap-6 items-center">
            <ScoreGauge score={gap.readiness_score} label={`${gap.target_role} Readiness`} />
            <div className="md:col-span-2 space-y-4">
              <div>
                <h3 className="text-sm font-semibold mb-2">Matched Skills</h3>
                <div className="flex flex-wrap gap-2">
                  {gap.matched_skills.length ? gap.matched_skills.map((s: string) => (
                    <span key={s} className="badge bg-emerald-50 text-emerald-700">✓ {s}</span>
                  )) : <span className="text-xs text-slate-500">None yet — update your profile or upload a resume.</span>}
                </div>
              </div>
              <div>
                <h3 className="text-sm font-semibold mb-2">Missing Skills to Build</h3>
                <div className="flex flex-wrap gap-2">
                  {gap.missing_skills.map((s: string) => (
                    <span key={s} className="badge bg-rose-50 text-rose-700">{s}</span>
                  ))}
                </div>
              </div>
            </div>
          </div>

          <div className="grid md:grid-cols-2 gap-6">
            <div className="card p-6">
              <h3 className="font-semibold mb-3">Recommended Courses & Resources</h3>
              <ul className="space-y-2 text-sm">
                {gap.recommended_courses.map((c: any) => (
                  <li key={c.skill}><strong>{c.skill}:</strong> <span className="text-slate-600 dark:text-slate-300">{c.resource}</span></li>
                ))}
              </ul>
            </div>
            <div className="card p-6">
              <h3 className="font-semibold mb-3">Recommended Projects</h3>
              <div className="space-y-3">
                {gap.recommended_projects.map((p: any, i: number) => (
                  <div key={i} className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60">
                    <p className="font-medium text-sm">{p.title}</p>
                    <p className="text-xs text-slate-500 mt-1">{p.description}</p>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
