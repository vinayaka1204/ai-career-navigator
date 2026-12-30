import React, { useEffect, useState } from 'react';
import { ClipboardList, ExternalLink, Trash2 } from 'lucide-react';
import { api } from '../lib/api';
import { Application } from '../types';
import { LoadingSpinner } from '../components/LoadingSpinner';
import { EmptyState } from '../components/EmptyState';
import { Link } from 'react-router-dom';

const STATUSES = [
  'Saved',
  'Applied',
  'Application submitted',
  'Under review',
  'Shortlisted',
  'Interview scheduled',
  'Selected',
  'Rejected',
];

export const ApplicationTrackerPage: React.FC = () => {
  const [apps, setApps] = useState<Application[]>([]);
  const [filter, setFilter] = useState('');
  const [loading, setLoading] = useState(true);

  const load = () => {
    setLoading(true);
    api.get('/applications', { params: filter ? { status: filter } : {} })
      .then((res) => setApps(res.data.applications || []))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, [filter]);

  const updateStatus = async (id: string, status: string) => {
    await api.put(`/applications/${id}`, { status });
    setApps((prev) => prev.map((a) => (a.id === id ? { ...a, status } : a)));
  };

  const remove = async (id: string) => {
    await api.delete(`/applications/${id}`);
    setApps((prev) => prev.filter((a) => a.id !== id));
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-2xl font-bold">Application Tracker</h1>
        <select className="input w-auto" value={filter} onChange={(e) => setFilter(e.target.value)}>
          <option value="">All Statuses</option>
          {STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
        </select>
      </div>

      {loading ? (
        <LoadingSpinner />
      ) : apps.length === 0 ? (
        <EmptyState
          icon={ClipboardList}
          title="No applications tracked yet"
          description="Apply to live jobs from Job Search to track statuses, interview dates, and follow-ups."
          action={<Link to="/jobs" className="btn-primary">Find Jobs</Link>}
        />
      ) : (
        <div className="card overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="border-b border-slate-200 dark:border-slate-800 text-xs uppercase text-slate-500">
              <tr>
                <th className="p-4">Role & Company</th>
                <th className="p-4">Method</th>
                <th className="p-4">Status</th>
                <th className="p-4">Updated</th>
                <th className="p-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody>
              {apps.map((a) => (
                <tr key={a.id} className="border-b border-slate-100 dark:border-slate-800 last:border-0">
                  <td className="p-4">
                    <p className="font-semibold">{a.job_title}</p>
                    <p className="text-xs text-slate-500">{a.company} • {a.location}</p>
                  </td>
                  <td className="p-4">
                    <span className="badge bg-slate-100 dark:bg-slate-800 capitalize">{a.application_method}</span>
                  </td>
                  <td className="p-4">
                    <select className="input py-1.5 text-xs w-44" value={a.status} onChange={(e) => updateStatus(a.id, e.target.value)}>
                      {STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
                    </select>
                  </td>
                  <td className="p-4 text-xs text-slate-500">{new Date(a.updated_at).toLocaleDateString()}</td>
                  <td className="p-4 text-right space-x-2 whitespace-nowrap">
                    {a.apply_url && (
                      <a href={a.apply_url} target="_blank" rel="noreferrer" className="inline-flex text-brand-600 hover:underline text-xs items-center gap-1">
                        Site <ExternalLink className="w-3.5 h-3.5" />
                      </a>
                    )}
                    <button onClick={() => remove(a.id)} className="text-slate-400 hover:text-red-500"><Trash2 className="w-4 h-4 inline" /></button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
