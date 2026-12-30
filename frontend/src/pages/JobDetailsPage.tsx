import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { Bookmark, Building2, Calendar, ExternalLink, Flag, MapPin, ShieldAlert } from 'lucide-react';
import { api } from '../lib/api';
import { Job } from '../types';
import { LoadingSpinner } from '../components/LoadingSpinner';

export const JobDetailsPage: React.FC = () => {
  const { id } = useParams();
  const [job, setJob] = useState<Job | null>(null);
  const [loading, setLoading] = useState(true);
  const [reportedMsg, setReportedMsg] = useState('');

  useEffect(() => {
    api.get(`/jobs/${id}`)
      .then((res) => setJob(res.data.job))
      .finally(() => setLoading(false));
  }, [id]);

  const toggleSave = async () => {
    if (!job) return;
    if (job.is_saved) await api.delete(`/jobs/${job.id}/save`);
    else await api.post(`/jobs/${job.id}/save`);
    setJob({ ...job, is_saved: !job.is_saved });
  };

  const reportJob = async () => {
    if (!job) return;
    const reason = window.prompt('Why are you reporting this listing?');
    if (!reason || reason.length < 5) return;
    const res = await api.post(`/jobs/${job.id}/report`, { reason });
    setReportedMsg(res.data.message);
  };

  if (loading) return <LoadingSpinner label="Loading job details..." />;
  if (!job) return <div className="card p-8 text-center">Job not found.</div>;

  return (
    <div className="max-w-4xl space-y-6">
      <div className="card p-6 space-y-4">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <div className="flex flex-wrap gap-2 mb-2">
              <span className="badge bg-slate-100 dark:bg-slate-800 capitalize">{job.source}</span>
              <span className="badge bg-brand-50 text-brand-700 dark:bg-brand-900/30 dark:text-brand-300 capitalize">{job.work_mode}</span>
              <span className="badge bg-emerald-50 text-emerald-700 dark:bg-emerald-900/30 dark:text-emerald-300 capitalize">{job.experience_level}</span>
              <span className="badge bg-slate-100 dark:bg-slate-800">{job.employment_type}</span>
            </div>
            <h1 className="text-2xl font-bold">{job.title}</h1>
            <p className="text-sm text-slate-600 dark:text-slate-300 mt-1 flex flex-wrap items-center gap-3">
              <span className="inline-flex items-center gap-1"><Building2 className="w-4 h-4" />{job.company}</span>
              <span className="inline-flex items-center gap-1"><MapPin className="w-4 h-4" />{job.location}</span>
              {job.posted_at && <span className="inline-flex items-center gap-1"><Calendar className="w-4 h-4" />{new Date(job.posted_at).toLocaleDateString()}</span>}
            </p>
            {job.salary_text && <p className="text-sm font-semibold text-emerald-600 mt-2">{job.salary_text}</p>}
          </div>
          <div className="flex flex-wrap gap-2">
            <button onClick={toggleSave} className="btn-secondary">
              <Bookmark className="w-4 h-4" fill={job.is_saved ? 'currentColor' : 'none'} /> {job.is_saved ? 'Saved' : 'Save'}
            </button>
            <Link to={`/apply/${job.id}`} className="btn-primary">
              Apply Now <ExternalLink className="w-4 h-4" />
            </Link>
          </div>
        </div>

        <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 text-xs flex items-center gap-2 text-slate-600 dark:text-slate-300">
          <ShieldAlert className="w-4 h-4 text-brand-600 shrink-0" />
          {job.supports_direct_apply
            ? 'Direct application submission supported via employer integration.'
            : 'External application: you can prepare your details here and submit directly on the official company website.'}
        </div>

        {reportedMsg && <div className="p-3 rounded-xl bg-emerald-50 text-emerald-700 text-xs">{reportedMsg}</div>}
      </div>

      {job.required_skills?.length > 0 && (
        <div className="card p-6">
          <h2 className="font-semibold mb-3">Detected Required Skills</h2>
          <div className="flex flex-wrap gap-2">
            {job.required_skills.map((s) => (
              <span key={s} className="badge bg-brand-50 text-brand-700 dark:bg-brand-900/30 dark:text-brand-300">{s}</span>
            ))}
          </div>
        </div>
      )}

      <div className="card p-6 space-y-3">
        <h2 className="font-semibold">Job Description</h2>
        <div className="text-sm text-slate-700 dark:text-slate-300 whitespace-pre-line leading-relaxed">
          {job.description || 'Visit the official application URL for the full description.'}
        </div>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex gap-2">
          <Link to={`/cover-letters?company=${encodeURIComponent(job.company)}&title=${encodeURIComponent(job.title)}&jobId=${job.id}`} className="btn-secondary">
            Generate Cover Letter
          </Link>
          <Link to={`/interviews?jobId=${job.id}`} className="btn-secondary">
            Prepare Interview
          </Link>
        </div>
        <button onClick={reportJob} className="text-xs text-slate-500 hover:text-red-500 inline-flex items-center gap-1">
          <Flag className="w-3.5 h-3.5" /> Report listing
        </button>
      </div>
    </div>
  );
};
