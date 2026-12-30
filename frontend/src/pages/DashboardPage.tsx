import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Bell,
  Bookmark,
  Briefcase,
  ClipboardList,
  FileCheck2,
  FileUp,
  Sparkles,
  UserCheck,
} from 'lucide-react';
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { api } from '../lib/api';
import { useAuth } from '../context/AuthContext';
import { StatCard } from '../components/StatCard';
import { LoadingSpinner } from '../components/LoadingSpinner';

export const DashboardPage: React.FC = () => {
  const { user } = useAuth();
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get('/analytics/dashboard')
      .then((res) => setData(res.data))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingSpinner label="Loading your career dashboard..." />;
  const stats = data?.stats || {};
  const breakdown = data?.application_breakdown || [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Welcome back, {user?.full_name?.split(' ')[0]}</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Real-time snapshot of your resume readiness, live job pool, and applications.
          </p>
        </div>
        <div className="flex gap-2">
          <Link to="/resumes/upload" className="btn-primary"><FileUp className="w-4 h-4" /> Upload Resume</Link>
          <Link to="/jobs" className="btn-secondary"><Briefcase className="w-4 h-4" /> Browse Jobs</Link>
        </div>
      </div>

      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="Profile Completion" value={`${stats.profile_completion ?? 0}%`} icon={UserCheck} hint="Complete profile for better matches" />
        <StatCard label="Latest ATS Score" value={stats.latest_ats_score != null ? `${stats.latest_ats_score}/100` : '—'} icon={FileCheck2} hint={`${stats.resume_count ?? 0} resume version(s)`} />
        <StatCard label="Live Jobs Indexed" value={stats.total_live_jobs ?? 0} icon={Briefcase} hint="Synced from real providers" />
        <StatCard label="Applications Tracked" value={stats.applications ?? 0} icon={ClipboardList} hint={`${stats.saved_jobs ?? 0} saved jobs`} />
      </div>

      <div className="grid lg:grid-cols-3 gap-6">
        <div className="card p-6 lg:col-span-2">
          <h2 className="font-semibold mb-4">Application Status Breakdown</h2>
          {breakdown.length === 0 ? (
            <div className="py-12 text-center text-sm text-slate-500">
              No applications tracked yet. Visit <Link to="/jobs" className="text-brand-600 underline">Job Search</Link> to apply.
            </div>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={breakdown}>
                  <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#4f46e5" radius={[8, 8, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="card p-6 space-y-3">
          <h2 className="font-semibold">Quick Actions</h2>
          <Link to="/recommendations" className="flex items-center gap-3 p-3 rounded-xl hover:bg-slate-50 dark:hover:bg-slate-800 transition">
            <Sparkles className="w-5 h-5 text-brand-600" />
            <div><p className="text-sm font-medium">View AI Recommendations</p><p className="text-xs text-slate-500">Weighted skill & role matches</p></div>
          </Link>
          <Link to="/saved-jobs" className="flex items-center gap-3 p-3 rounded-xl hover:bg-slate-50 dark:hover:bg-slate-800 transition">
            <Bookmark className="w-5 h-5 text-amber-500" />
            <div><p className="text-sm font-medium">Saved Jobs ({stats.saved_jobs ?? 0})</p><p className="text-xs text-slate-500">Review bookmarked listings</p></div>
          </Link>
          <Link to="/notifications" className="flex items-center gap-3 p-3 rounded-xl hover:bg-slate-50 dark:hover:bg-slate-800 transition">
            <Bell className="w-5 h-5 text-emerald-500" />
            <div><p className="text-sm font-medium">Unread Alerts ({stats.unread_notifications ?? 0})</p><p className="text-xs text-slate-500">Job updates & reminders</p></div>
          </Link>
        </div>
      </div>
    </div>
  );
};
