import React, { useEffect, useState } from 'react';
import { Save } from 'lucide-react';
import { api, getApiError } from '../lib/api';
import { LoadingSpinner } from '../components/LoadingSpinner';

export const ProfilePage: React.FC = () => {
  const [profile, setProfile] = useState<any>(null);
  const [skillsText, setSkillsText] = useState('');
  const [rolesText, setRolesText] = useState('');
  const [locsText, setLocsText] = useState('');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');

  useEffect(() => {
    api.get('/profile')
      .then((res) => {
        const p = res.data.profile;
        setProfile(p);
        setSkillsText((p.skills || []).join(', '));
        setRolesText((p.target_roles || []).join(', '));
        setLocsText((p.preferred_locations || []).join(', '));
      })
      .finally(() => setLoading(false));
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setMsg('');
    setErr('');
    try {
      const payload = {
        full_name: profile.full_name,
        phone: profile.phone,
        location: profile.location,
        headline: profile.headline,
        summary: profile.summary,
        profile_type: profile.profile_type,
        years_of_experience: Number(profile.years_of_experience || 0),
        expected_salary: profile.expected_salary,
        linkedin_url: profile.linkedin_url,
        github_url: profile.github_url,
        portfolio_url: profile.portfolio_url,
        skills: skillsText.split(',').map((s) => s.trim()).filter(Boolean),
        target_roles: rolesText.split(',').map((s) => s.trim()).filter(Boolean),
        preferred_locations: locsText.split(',').map((s) => s.trim()).filter(Boolean),
      };
      const res = await api.put('/profile', payload);
      setProfile(res.data.profile);
      setMsg(`Profile saved (${res.data.profile.completion_percentage}% complete).`);
    } catch (error) {
      setErr(getApiError(error));
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <LoadingSpinner />;

  return (
    <div className="space-y-6 max-w-4xl">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Profile Management</h1>
          <p className="text-sm text-slate-500">Completion: <strong>{profile.completion_percentage ?? 0}%</strong></p>
        </div>
      </div>

      <div className="w-full h-2.5 bg-slate-200 dark:bg-slate-800 rounded-full overflow-hidden">
        <div className="h-full bg-brand-600 transition-all" style={{ width: `${profile.completion_percentage ?? 0}%` }} />
      </div>

      {msg && <div className="p-3 rounded-xl bg-emerald-50 dark:bg-emerald-900/30 text-emerald-700 dark:text-emerald-300 text-sm">{msg}</div>}
      {err && <div className="p-3 rounded-xl bg-red-50 dark:bg-red-900/30 text-red-700 dark:text-red-300 text-sm">{err}</div>}

      <form onSubmit={handleSave} className="card p-6 space-y-4">
        <div className="grid md:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-medium mb-1">Full Name</label>
            <input className="input" value={profile.full_name || ''} onChange={(e) => setProfile({ ...profile, full_name: e.target.value })} />
          </div>
          <div>
            <label className="block text-xs font-medium mb-1">Career Stage</label>
            <select className="input" value={profile.profile_type || 'fresher'} onChange={(e) => setProfile({ ...profile, profile_type: e.target.value })}>
              <option value="student">Student</option>
              <option value="fresher">Fresher</option>
              <option value="experienced">Experienced Professional</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium mb-1">Phone</label>
            <input className="input" value={profile.phone || ''} onChange={(e) => setProfile({ ...profile, phone: e.target.value })} />
          </div>
          <div>
            <label className="block text-xs font-medium mb-1">Location</label>
            <input className="input" placeholder="e.g. Bengaluru, India" value={profile.location || ''} onChange={(e) => setProfile({ ...profile, location: e.target.value })} />
          </div>
          <div>
            <label className="block text-xs font-medium mb-1">Years of Experience</label>
            <input className="input" type="number" step="0.5" min="0" value={profile.years_of_experience ?? 0} onChange={(e) => setProfile({ ...profile, years_of_experience: e.target.value })} />
          </div>
          <div>
            <label className="block text-xs font-medium mb-1">Expected Salary</label>
            <input className="input" placeholder="e.g. INR 10-14 LPA" value={profile.expected_salary || ''} onChange={(e) => setProfile({ ...profile, expected_salary: e.target.value })} />
          </div>
        </div>

        <div>
          <label className="block text-xs font-medium mb-1">Headline</label>
          <input className="input" placeholder="Full Stack Developer | Python & React" value={profile.headline || ''} onChange={(e) => setProfile({ ...profile, headline: e.target.value })} />
        </div>
        <div>
          <label className="block text-xs font-medium mb-1">Professional Summary</label>
          <textarea className="input min-h-[90px]" value={profile.summary || ''} onChange={(e) => setProfile({ ...profile, summary: e.target.value })} />
        </div>
        <div>
          <label className="block text-xs font-medium mb-1">Skills (comma separated)</label>
          <input className="input" value={skillsText} onChange={(e) => setSkillsText(e.target.value)} placeholder="Python, FastAPI, React, MongoDB, Docker" />
        </div>
        <div className="grid md:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-medium mb-1">Target Roles (comma separated)</label>
            <input className="input" value={rolesText} onChange={(e) => setRolesText(e.target.value)} placeholder="Software Engineer, Backend Developer" />
          </div>
          <div>
            <label className="block text-xs font-medium mb-1">Preferred Locations (comma separated)</label>
            <input className="input" value={locsText} onChange={(e) => setLocsText(e.target.value)} placeholder="Remote, Bengaluru, Hyderabad" />
          </div>
        </div>
        <div className="grid md:grid-cols-3 gap-4">
          <input className="input" placeholder="LinkedIn URL" value={profile.linkedin_url || ''} onChange={(e) => setProfile({ ...profile, linkedin_url: e.target.value })} />
          <input className="input" placeholder="GitHub URL" value={profile.github_url || ''} onChange={(e) => setProfile({ ...profile, github_url: e.target.value })} />
          <input className="input" placeholder="Portfolio URL" value={profile.portfolio_url || ''} onChange={(e) => setProfile({ ...profile, portfolio_url: e.target.value })} />
        </div>

        <button type="submit" disabled={saving} className="btn-primary">
          <Save className="w-4 h-4" /> {saving ? 'Saving...' : 'Save Profile'}
        </button>
      </form>
    </div>
  );
};
