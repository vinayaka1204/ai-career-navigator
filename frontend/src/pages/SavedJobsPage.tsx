import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Bookmark, Trash2 } from 'lucide-react';
import { api } from '../lib/api';
import { Job } from '../types';
import { LoadingSpinner } from '../components/LoadingSpinner';
import { EmptyState } from '../components/EmptyState';

export const SavedJobsPage: React.FC = () => {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [loading, setLoading] = useState(true);

  const load = () => {
    setLoading(true);
    api.get('/jobs/saved')
      .then((res) => setJobs(res.data.jobs || []))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  const remove = async (id: string) => {
    await api.delete(`/jobs/${id}/save`);
    setJobs((prev) => prev.filter((j) => j.id !== id));
  };

  if (loading) return <LoadingSpinner />;
  if (!jobs.length) {
    return (
      <EmptyState
        icon={Bookmark}
        title="No saved jobs"
        description="Bookmark interesting roles while browsing Job Search to revisit and apply later."
        action={<Link to="/jobs" className="btn-primary">Browse Live Jobs</Link>}
      />
    );
  }

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold">Saved Jobs ({jobs.length})</h1>
      {jobs.map((job) => (
        <div key={job.id} className="card p-5 flex flex-wrap items-center justify-between gap-4">
          <div>
            <Link to={`/jobs/${job.id}`} className="font-semibold hover:text-brand-600">{job.title}</Link>
            <p className="text-sm text-slate-500">{job.company} • {job.location} • {job.work_mode}</p>
          </div>
          <div className="flex gap-2">
            <button onClick={() => remove(job.id)} className="btn-secondary text-red-500"><Trash2 className="w-4 h-4" /></button>
            <Link to={`/apply/${job.id}`} className="btn-primary">Apply</Link>
          </div>
        </div>
      ))}
    </div>
  );
};
