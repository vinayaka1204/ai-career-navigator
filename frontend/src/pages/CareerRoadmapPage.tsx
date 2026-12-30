import React, { useEffect, useState } from 'react';
import { CheckCircle2, Circle, Compass } from 'lucide-react';
import { api } from '../lib/api';

export const CareerRoadmapPage: React.FC = () => {
  const [roadmaps, setRoadmaps] = useState<any[]>([]);
  const [targetRole, setTargetRole] = useState('Full Stack Developer');
  const [level, setLevel] = useState('beginner');
  const [weeks, setWeeks] = useState(12);
  const [loading, setLoading] = useState(false);

  const load = () => {
    api.get('/career/roadmaps').then((res) => setRoadmaps(res.data.roadmaps || []));
  };

  useEffect(() => {
    load();
  }, []);

  const generate = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      await api.post('/career/roadmaps', { target_role: targetRole, current_level: level, timeline_weeks: Number(weeks) });
      load();
    } finally {
      setLoading(false);
    }
  };

  const togglePhase = async (roadmapId: string, idx: number) => {
    const res = await api.patch(`/career/roadmaps/${roadmapId}/phase/${idx}`);
    setRoadmaps((prev) => prev.map((r) => (r.id === roadmapId ? res.data.roadmap : r)));
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Personalized Career Roadmap</h1>
      <form onSubmit={generate} className="card p-5 grid md:grid-cols-4 gap-3">
        <input className="input" value={targetRole} onChange={(e) => setTargetRole(e.target.value)} placeholder="Target Role" required />
        <select className="input" value={level} onChange={(e) => setLevel(e.target.value)}>
          <option value="beginner">Beginner</option>
          <option value="intermediate">Intermediate</option>
          <option value="advanced">Advanced</option>
        </select>
        <input className="input" type="number" min={4} max={52} value={weeks} onChange={(e) => setWeeks(Number(e.target.value))} />
        <button type="submit" disabled={loading} className="btn-primary">
          <Compass className="w-4 h-4" /> {loading ? 'Building...' : 'Generate Roadmap'}
        </button>
      </form>

      {roadmaps.map((rm) => (
        <div key={rm.id} className="card p-6 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="font-bold text-lg">{rm.target_role}</h2>
              <p className="text-xs text-slate-500 capitalize">{rm.current_level} • {rm.timeline_weeks} weeks • Initial readiness {rm.readiness_score}%</p>
            </div>
            <span className="badge bg-brand-50 text-brand-700 px-3 py-1">{rm.progress_percentage ?? 0}% complete</span>
          </div>
          <div className="grid md:grid-cols-2 gap-4">
            {(rm.phases || []).map((p: any, idx: number) => (
              <div key={idx} className={`p-4 rounded-xl border ${p.completed ? 'border-emerald-300 bg-emerald-50/40 dark:bg-emerald-900/10' : 'border-slate-200 dark:border-slate-800'}`}>
                <button onClick={() => togglePhase(rm.id, idx)} className="flex items-center gap-2 font-semibold text-sm text-left w-full">
                  {p.completed ? <CheckCircle2 className="w-4 h-4 text-emerald-500" /> : <Circle className="w-4 h-4 text-slate-400" />}
                  Phase {p.phase}: {p.title}
                </button>
                <p className="text-xs text-slate-500 mt-1">{p.weeks} • Skills: {(p.skills || []).join(', ')}</p>
                <ul className="list-disc pl-5 text-xs mt-2 space-y-1 text-slate-600 dark:text-slate-300">
                  {(p.tasks || []).map((t: string, i: number) => <li key={i}>{t}</li>)}
                </ul>
              </div>
            ))}
          </div>
        </div>
      ))}
    </div>
  );
};
