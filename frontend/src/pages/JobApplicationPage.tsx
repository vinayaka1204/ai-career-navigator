import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { CheckCircle2, ExternalLink, Info } from 'lucide-react';
import { api, getApiError } from '../lib/api';
import { useAuth } from '../context/AuthContext';
import { Job, Resume } from '../types';
import { LoadingSpinner } from '../components/LoadingSpinner';

export const JobApplicationPage: React.FC = () => {
  const { jobId } = useParams();
  const { user } = useAuth();
  const [job, setJob] = useState<Job | null>(null);
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState('');

  const [form, setForm] = useState({
    resume_id: '',
    applicant_name: user?.full_name || '',
    applicant_email: user?.email || '',
    applicant_phone: '',
    cover_letter: '',
    notes: '',
  });

  useEffect(() => {
    Promise.all([api.get(`/jobs/${jobId}`), api.get('/resumes')])
      .then(([jRes, rRes]) => {
        setJob(jRes.data.job);
        const list = rRes.data.resumes || [];
        setResumes(list);
        if (list.length > 0) setForm((f) => ({ ...f, resume_id: list[0].id }));
      })
      .finally(() => setLoading(false));
  }, [jobId]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!job) return;
    setSubmitting(true);
    setError('');
    try {
      const res = await api.post('/applications', {
        job_id: job.id,
        ...form,
        application_method: job.supports_direct_apply ? 'direct' : 'external',
      });
      setResult(res.data);
    } catch (err) {
      setError(getApiError(err));
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) return <LoadingSpinner />;
  if (!job) return <div className="card p-8 text-center">Job not found.</div>;

  return (
    <div className="max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Apply: {job.title}</h1>
        <p className="text-sm text-slate-500">{job.company} • {job.location}</p>
      </div>

      <div className="p-4 rounded-xl bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-800 text-xs text-blue-800 dark:text-blue-200 flex items-start gap-2">
        <Info className="w-4 h-4 shrink-0 mt-0.5" />
        <div>
          {job.supports_direct_apply ? (
            <strong>Method A — Direct Application Supported:</strong>
          ) : (
            <strong>Method B — External Employer Application:</strong>
          )}{' '}
          {job.supports_direct_apply
            ? 'Your resume and details will be submitted through the employer integration.'
            : 'This employer does not expose a direct submission API. Saving this form logs your application in the tracker, and you must complete final submission on the official company website.'}
        </div>
      </div>

      {result ? (
        <div className="card p-8 space-y-4 text-center">
          <CheckCircle2 className="w-12 h-12 text-emerald-500 mx-auto" />
          <h2 className="text-xl font-bold">
            {result.application.application_method === 'direct' ? 'Application Submitted!' : 'Application Logged in Tracker'}
          </h2>
          <p className="text-sm text-slate-600 dark:text-slate-300">{result.message}</p>
          {result.application.submission_reference && (
            <p className="text-xs font-mono text-slate-500">Reference: {result.application.submission_reference}</p>
          )}
          <div className="flex flex-wrap justify-center gap-3 pt-2">
            {job.apply_url && (
              <a href={job.apply_url} target="_blank" rel="noreferrer" className="btn-primary">
                Apply on Company Website <ExternalLink className="w-4 h-4" />
              </a>
            )}
            <Link to="/applications" className="btn-secondary">Go to Application Tracker</Link>
          </div>
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="card p-6 space-y-4">
          {error && <div className="p-3 rounded-xl bg-red-50 text-red-700 text-sm">{error}</div>}
          <div className="grid md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium mb-1">Full Name</label>
              <input className="input" required value={form.applicant_name} onChange={(e) => setForm({ ...form, applicant_name: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Email</label>
              <input className="input" type="email" required value={form.applicant_email} onChange={(e) => setForm({ ...form, applicant_email: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Phone</label>
              <input className="input" value={form.applicant_phone} onChange={(e) => setForm({ ...form, applicant_phone: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Select Resume</label>
              <select className="input" value={form.resume_id} onChange={(e) => setForm({ ...form, resume_id: e.target.value })}>
                <option value="">No resume selected</option>
                {resumes.map((r) => <option key={r.id} value={r.id}>v{r.version}: {r.title}</option>)}
              </select>
            </div>
          </div>
          <div>
            <label className="block text-xs font-medium mb-1">Cover Letter</label>
            <textarea className="input min-h-[140px]" placeholder="Paste or write your tailored cover letter..." value={form.cover_letter} onChange={(e) => setForm({ ...form, cover_letter: e.target.value })} />
          </div>
          <div>
            <label className="block text-xs font-medium mb-1">Personal Notes</label>
            <input className="input" placeholder="Referral name, follow-up reminder, etc." value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} />
          </div>
          <div className="flex flex-wrap gap-3">
            <button type="submit" disabled={submitting} className="btn-primary">
              {submitting ? 'Saving...' : job.supports_direct_apply ? 'Submit Direct Application' : 'Log Application & Continue to Company Site'}
            </button>
            {job.apply_url && (
              <a href={job.apply_url} target="_blank" rel="noreferrer" className="btn-secondary">
                Open Official Job Page <ExternalLink className="w-4 h-4" />
              </a>
            )}
          </div>
        </form>
      )}
    </div>
  );
};
