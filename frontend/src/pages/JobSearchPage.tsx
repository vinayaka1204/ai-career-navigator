import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Bookmark, Briefcase, ExternalLink, MapPin, RefreshCw, Search } from 'lucide-react';
import { api, getApiError } from '../lib/api';
import { Job, JobSource } from '../types';
import { LoadingSpinner } from '../components/LoadingSpinner';
import { EmptyState } from '../components/EmptyState';

export const JobSearchPage: React.FC = () => {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [sources, setSources] = useState<JobSource[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [syncMsg, setSyncMsg] = useState('');
  const [filters, setFilters] = useState({
    q: '',
    location: '',
    skill: '',
    experience_level: '',
    work_mode: '',
    source: '',
    recent_days: '',
  });

  const fetchJobs = async (overrideFilters = filters) => {
    setLoading(true);
    try {
      const params: any = {};
      Object.entries(overrideFilters).forEach(([k, v]) => {
        if (v) params[k] = v;
      });
      const [jobsRes, srcRes] = await Promise.all([
        api.get('/jobs', { params }),
        api.get('/jobs/sources'),
      ]);
      setJobs(jobsRes.data.jobs || []);
      setTotal(jobsRes.data.total || 0);
      setSources(srcRes.data.sources || []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchJobs();
  }, []);

  const handleSync = async () => {
    setSyncing(true);
    setSyncMsg('');
    try {
      const res = await api.post('/jobs/sync');
      const summary = (res.data.results || [])
        .map((r: any) => `${r.provider}: ${r.status}${r.inserted ? ` (+${r.inserted} new)` : ''}`)
        .join(' | ');
      setSyncMsg(`Sync finished — ${summary}`);
      await fetchJobs();
    } catch (e) {
      setSyncMsg(getApiError(e));
    } finally {
      setSyncing(false);
    }
  };

  const toggleSave = async (job: Job) => {
    if (job.is_saved) await api.delete(`/jobs/${job.id}/save`);
    else await api.post(`/jobs/${job.id}/save`);
    setJobs((prev) => prev.map((j) => (j.id === job.id ? { ...j, is_saved: !j.is_saved } : j)));
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Real-Time Job Search</h1>
          <p className="text-sm text-slate-500">Showing {total} verified listing(s) from connected public APIs.</p>
        </div>
        <button onClick={handleSync} disabled={syncing} className="btn-primary">
          <RefreshCw className={`w-4 h-4 ${syncing ? 'animate-spin' : ''}`} />
          {syncing ? 'Syncing Live Jobs...' : 'Sync Live Jobs'}
        </button>
      </div>

      {/* Integration Status Bar */}
      <div className="flex flex-wrap gap-2">
        {sources.map((s) => (
          <span
            key={s.provider}
            className={`badge px-3 py-1 ${
              s.status === 'connected'
                ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-900/30 dark:text-emerald-300'
                : s.status === 'missing_credentials'
                ? 'bg-amber-50 text-amber-700 dark:bg-amber-900/30 dark:text-amber-300'
                : 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300'
            }`}
          >
            {s.name}: {s.status.replace('_', ' ')}
          </span>
        ))}
      </div>

      {syncMsg && <div className="p-3 rounded-xl bg-brand-50 dark:bg-brand-900/20 text-brand-800 dark:text-brand-200 text-xs">{syncMsg}</div>}

      {/* Filter Bar */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          fetchJobs();
        }}
        className="card p-4 grid sm:grid-cols-2 lg:grid-cols-4 gap-3"
      >
        <input className="input" placeholder="Title, company, keyword..." value={filters.q} onChange={(e) => setFilters({ ...filters, q: e.target.value })} />
        <input className="input" placeholder="Location (e.g. India, Remote)" value={filters.location} onChange={(e) => setFilters({ ...filters, location: e.target.value })} />
        <input className="input" placeholder="Skill (e.g. Python, React)" value={filters.skill} onChange={(e) => setFilters({ ...filters, skill: e.target.value })} />
        <select className="input" value={filters.experience_level} onChange={(e) => setFilters({ ...filters, experience_level: e.target.value })}>
          <option value="">All Experience Levels</option>
          <option value="internship">Internship</option>
          <option value="fresher">Fresher / Entry</option>
          <option value="mid">Mid-Level</option>
          <option value="senior">Senior / Lead</option>
        </select>
        <select className="input" value={filters.work_mode} onChange={(e) => setFilters({ ...filters, work_mode: e.target.value })}>
          <option value="">All Work Modes</option>
          <option value="remote">Remote</option>
          <option value="hybrid">Hybrid</option>
          <option value="onsite">Onsite</option>
        </select>
        <select className="input" value={filters.source} onChange={(e) => setFilters({ ...filters, source: e.target.value })}>
          <option value="">All Sources</option>
          <option value="greenhouse">Greenhouse</option>
          <option value="lever">Lever</option>
          <option value="ashby">Ashby</option>
          <option value="adzuna">Adzuna</option>
        </select>
        <select className="input" value={filters.recent_days} onChange={(e) => setFilters({ ...filters, recent_days: e.target.value })}>
          <option value="">Any Posting Date</option>
          <option value="1">Last 24 hours</option>
          <option value="7">Last 7 days</option>
          <option value="30">Last 30 days</option>
        </select>
        <button type="submit" className="btn-primary"><Search className="w-4 h-4" /> Search</button>
      </form>

      {loading ? (
        <LoadingSpinner label="Searching live jobs..." />
      ) : jobs.length === 0 ? (
        <EmptyState
          icon={Briefcase}
          title="No matching live jobs found"
          description="Click 'Sync Live Jobs' to pull real vacancies from Greenhouse, Lever, Ashby, and Adzuna (no fake jobs are ever generated)."
          action={<button onClick={handleSync} className="btn-primary">Sync Live Jobs Now</button>}
        />
      ) : (
        <div className="space-y-4">
          {jobs.map((job) => (
            <div key={job.id} className="card p-5 flex flex-col md:flex-row md:items-center justify-between gap-4 hover:border-brand-400 transition">
              <div className="space-y-1.5 min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <Link to={`/jobs/${job.id}`} className="font-semibold text-base hover:text-brand-600 truncate">
                    {job.title}
                  </Link>
                  <span className="badge bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 capitalize">{job.source}</span>
                  <span className="badge bg-brand-50 dark:bg-brand-900/30 text-brand-700 dark:text-brand-300 capitalize">{job.work_mode}</span>
                  <span className="badge bg-emerald-50 dark:bg-emerald-900/30 text-emerald-700 dark:text-emerald-300 capitalize">{job.experience_level}</span>
                </div>
                <p className="text-sm font-medium text-slate-700 dark:text-slate-300">
                  {job.company} • <span className="text-slate-500 font-normal inline-flex items-center gap-1"><MapPin className="w-3.5 h-3.5" />{job.location}</span>
                  {job.salary_text && <span className="ml-2 text-emerald-600">{job.salary_text}</span>}
                </p>
                <div className="flex flex-wrap gap-1.5 pt-1">
                  {(job.required_skills || []).slice(0, 6).map((sk) => (
                    <span key={sk} className="text-[11px] px-2 py-0.5 rounded-md bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">{sk}</span>
                  ))}
                </div>
              </div>
              <div className="flex items-center gap-2 shrink-0">
                <button onClick={() => toggleSave(job)} className={`btn-secondary px-3 ${job.is_saved ? 'text-amber-500' : ''}`} title="Save job">
                  <Bookmark className="w-4 h-4" fill={job.is_saved ? 'currentColor' : 'none'} />
                </button>
                <Link to={`/jobs/${job.id}`} className="btn-secondary">Details</Link>
                <Link to={`/apply/${job.id}`} className="btn-primary">
                  Apply <ExternalLink className="w-3.5 h-3.5" />
                </Link>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
