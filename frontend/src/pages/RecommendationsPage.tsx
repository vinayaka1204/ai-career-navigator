import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Sparkles } from 'lucide-react';
import { api } from '../lib/api';
import { Job } from '../types';
import { LoadingSpinner } from '../components/LoadingSpinner';
import { EmptyState } from '../components/EmptyState';

export const RecommendationsPage: React.FC = () => {
  const [minScore, setMinScore] = useState(0);
  const [recs, setRecs] = useState<Job[]>([]);
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(true);

  const load = (score: number) => {
    setLoading(true);
    api.get(`/recommendations?min_score=${score}`)
      .then((res) => {
        setRecs(res.data.recommendations || []);
        setMessage(res.data.message || '');
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load(minScore);
  }, [minScore]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">AI Job Recommendations</h1>
          <p className="text-sm text-slate-500">Weighted: Skills 40% • Experience 20% • Education 15% • Title 15% • Location 10%</p>
        </div>
        <div className="flex items-center gap-3 text-sm">
          <span>Min Match: <strong>{minScore}%</strong></span>
          <input type="range" min={0} max={90} step={10} value={minScore} onChange={(e) => setMinScore(Number(e.target.value))} />
        </div>
      </div>

      {loading ? (
        <LoadingSpinner label="Calculating semantic job matches..." />
      ) : recs.length === 0 ? (
        <EmptyState
          icon={Sparkles}
          title="No recommendations available yet"
          description={message || 'Sync live jobs or lower the minimum match score filter.'}
          action={<Link to="/jobs" className="btn-primary">Go to Job Search</Link>}
        />
      ) : (
        <div className="space-y-4">
          {recs.map((job) => (
            <div key={job.id} className="card p-5 space-y-3">
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div>
                  <Link to={`/jobs/${job.id}`} className="text-lg font-semibold hover:text-brand-600">{job.title}</Link>
                  <p className="text-sm text-slate-500">{job.company} • {job.location} • {job.work_mode}</p>
                </div>
                <div className="text-right">
                  <span className="text-2xl font-bold text-brand-600">{job.match?.match_score}%</span>
                  <span className="block text-[11px] text-slate-500">Match Score</span>
                </div>
              </div>
              <p className="text-sm text-slate-700 dark:text-slate-300">{job.match?.explanation}</p>
              <div className="flex flex-wrap gap-2">
                {job.match?.matching_skills?.map((s) => (
                  <span key={`m-${s}`} className="badge bg-emerald-50 text-emerald-700 dark:bg-emerald-900/30 dark:text-emerald-300">✓ {s}</span>
                ))}
                {job.match?.missing_skills?.slice(0, 5).map((s) => (
                  <span key={`x-${s}`} className="badge bg-rose-50 text-rose-700 dark:bg-rose-900/30 dark:text-rose-300">Missing: {s}</span>
                ))}
              </div>
              <div className="flex justify-end gap-2">
                <Link to={`/jobs/${job.id}`} className="btn-secondary">Details</Link>
                <Link to={`/apply/${job.id}`} className="btn-primary">Apply</Link>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
