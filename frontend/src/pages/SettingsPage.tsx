import React, { useState } from 'react';
import { api, getApiError } from '../lib/api';
import { useAuth } from '../context/AuthContext';

export const SettingsPage: React.FC = () => {
  const { user, refreshUser } = useAuth();
  const [prefs, setPrefs] = useState(
    user?.notification_preferences || {
      email_alerts: true,
      daily_alerts: false,
      weekly_recommendations: true,
      interview_reminders: true,
      deadline_reminders: true,
      job_closure_alerts: true,
      min_match_score: 60,
    }
  );
  const [pw, setPw] = useState({ current_password: '', new_password: '' });
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');

  const savePrefs = async () => {
    setMsg('');
    setErr('');
    try {
      await api.put('/auth/notification-preferences', prefs);
      await refreshUser();
      setMsg('Notification preferences saved.');
    } catch (e) {
      setErr(getApiError(e));
    }
  };

  const changePw = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg('');
    setErr('');
    try {
      await api.post('/auth/change-password', pw);
      setPw({ current_password: '', new_password: '' });
      setMsg('Password updated successfully.');
    } catch (e) {
      setErr(getApiError(e));
    }
  };

  return (
    <div className="max-w-3xl space-y-6">
      <h1 className="text-2xl font-bold">Account Settings</h1>
      {msg && <div className="p-3 rounded-xl bg-emerald-50 text-emerald-700 text-sm">{msg}</div>}
      {err && <div className="p-3 rounded-xl bg-red-50 text-red-700 text-sm">{err}</div>}

      <div className="card p-6 space-y-4">
        <h2 className="font-semibold">Notification Preferences</h2>
        {[
          ['email_alerts', 'Email alerts for matching jobs'],
          ['daily_alerts', 'Daily job digest'],
          ['weekly_recommendations', 'Weekly AI recommendations'],
          ['interview_reminders', 'Interview reminders'],
          ['deadline_reminders', 'Application deadline reminders'],
          ['job_closure_alerts', 'Job closure alerts'],
        ].map(([key, label]) => (
          <label key={key} className="flex items-center justify-between text-sm">
            <span>{label}</span>
            <input
              type="checkbox"
              checked={(prefs as any)[key]}
              onChange={(e) => setPrefs({ ...prefs, [key]: e.target.checked })}
              className="w-4 h-4 accent-brand-600"
            />
          </label>
        ))}
        <div className="flex items-center justify-between text-sm pt-2">
          <span>Minimum match score for alerts: <strong>{prefs.min_match_score}%</strong></span>
          <input type="range" min={0} max={100} step={5} value={prefs.min_match_score} onChange={(e) => setPrefs({ ...prefs, min_match_score: Number(e.target.value) })} />
        </div>
        <button onClick={savePrefs} className="btn-primary">Save Preferences</button>
      </div>

      <form onSubmit={changePw} className="card p-6 space-y-4">
        <h2 className="font-semibold">Change Password</h2>
        <input className="input" type="password" required placeholder="Current password" value={pw.current_password} onChange={(e) => setPw({ ...pw, current_password: e.target.value })} />
        <input className="input" type="password" required minLength={8} placeholder="New password (min 8 chars)" value={pw.new_password} onChange={(e) => setPw({ ...pw, new_password: e.target.value })} />
        <button type="submit" className="btn-secondary">Update Password</button>
      </form>
    </div>
  );
};
