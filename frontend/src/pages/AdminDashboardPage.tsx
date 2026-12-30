import React, { useEffect, useState } from 'react';
import { Briefcase, Flag, RefreshCw, ShieldCheck, Users } from 'lucide-react';
import { api } from '../lib/api';
import { StatCard } from '../components/StatCard';
import { LoadingSpinner } from '../components/LoadingSpinner';

export const AdminDashboardPage: React.FC = () => {
  const [overview, setOverview] = useState<any>(null);
  const [users, setUsers] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const [ovRes, uRes] = await Promise.all([api.get('/admin/overview'), api.get('/admin/users')]);
      setOverview(ovRes.data);
      setUsers(uRes.data.users || []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const syncAll = async () => {
    setSyncing(true);
    try {
      await api.post('/admin/sync');
      await load();
    } finally {
      setSyncing(false);
    }
  };

  const toggleUserActive = async (u: any) => {
    await api.patch(`/admin/users/${u.id}`, { is_active: !u.is_active });
    setUsers((prev) => prev.map((x) => (x.id === u.id ? { ...x, is_active: !x.is_active } : x)));
  };

  if (loading) return <LoadingSpinner label="Loading admin dashboard..." />;
  const s = overview?.stats || {};

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2"><ShieldCheck className="w-6 h-6 text-amber-500" /> Admin Dashboard</h1>
          <p className="text-xs text-slate-500">AI Engine: {overview?.ai_status?.provider} ({overview?.ai_status?.model})</p>
        </div>
        <button onClick={syncAll} disabled={syncing} className="btn-primary">
          <RefreshCw className={`w-4 h-4 ${syncing ? 'animate-spin' : ''}`} /> {syncing ? 'Syncing...' : 'Sync All Providers'}
        </button>
      </div>

      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="Total Users" value={s.total_users ?? 0} icon={Users} />
        <StatCard label="Active Jobs" value={s.active_jobs ?? 0} icon={Briefcase} hint={`${s.duplicate_jobs ?? 0} duplicates, ${s.expired_jobs ?? 0} expired`} />
        <StatCard label="Reported Jobs" value={s.reported_jobs ?? 0} icon={Flag} />
        <StatCard label="Applications" value={s.total_applications ?? 0} icon={ShieldCheck} hint={`${s.total_resumes ?? 0} resumes`} />
      </div>

      <div className="card p-6 overflow-x-auto">
        <h2 className="font-semibold mb-3">Job Provider Integration Status</h2>
        <table className="w-full text-sm text-left">
          <thead className="border-b border-slate-200 dark:border-slate-800 text-xs uppercase text-slate-500">
            <tr><th className="py-2">Provider</th><th className="py-2">Status</th><th className="py-2">Boards/Countries</th><th className="py-2">Last Count</th></tr>
          </thead>
          <tbody>
            {(overview?.sources || []).map((src: any) => (
              <tr key={src.provider} className="border-b border-slate-100 dark:border-slate-800 last:border-0">
                <td className="py-2.5 font-medium">{src.name}</td>
                <td className="py-2.5"><span className="badge bg-slate-100 dark:bg-slate-800 capitalize">{src.status.replace('_', ' ')}</span></td>
                <td className="py-2.5 text-xs text-slate-500">{(src.boards || []).join(', ')}</td>
                <td className="py-2.5">{src.last_sync_count ?? 0}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="card p-6 overflow-x-auto">
        <h2 className="font-semibold mb-3">User Management ({users.length})</h2>
        <table className="w-full text-sm text-left">
          <thead className="border-b border-slate-200 dark:border-slate-800 text-xs uppercase text-slate-500">
            <tr><th className="py-2">Name</th><th className="py-2">Email</th><th className="py-2">Role</th><th className="py-2">Status</th><th className="py-2 text-right">Action</th></tr>
          </thead>
          <tbody>
            {users.map((u) => (
              <tr key={u.id} className="border-b border-slate-100 dark:border-slate-800 last:border-0">
                <td className="py-2 font-medium">{u.full_name}</td>
                <td className="py-2 text-xs text-slate-500">{u.email}</td>
                <td className="py-2 capitalize">{u.role}</td>
                <td className="py-2"><span className={`badge ${u.is_active ? 'bg-emerald-50 text-emerald-700' : 'bg-rose-50 text-rose-700'}`}>{u.is_active ? 'Active' : 'Disabled'}</span></td>
                <td className="py-2 text-right">
                  <button onClick={() => toggleUserActive(u)} className="text-xs text-brand-600 hover:underline">
                    {u.is_active ? 'Deactivate' : 'Activate'}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
