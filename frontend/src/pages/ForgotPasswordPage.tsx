import React, { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { Compass } from 'lucide-react';
import { api, getApiError } from '../lib/api';

export const ForgotPasswordPage: React.FC = () => {
  const [params] = useSearchParams();
  const initialToken = params.get('token') || '';

  const [email, setEmail] = useState('');
  const [token, setToken] = useState(initialToken);
  const [newPassword, setNewPassword] = useState('');
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const requestReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setMessage('');
    setLoading(true);
    try {
      const res = await api.post('/auth/forgot-password', { email });
      setMessage(res.data.message);
      if (res.data.dev_reset_token) {
        setToken(res.data.dev_reset_token);
        setMessage(`${res.data.message} (SMTP not configured — dev token pre-filled below.)`);
      }
    } catch (err) {
      setError(getApiError(err));
    } finally {
      setLoading(false);
    }
  };

  const confirmReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setMessage('');
    setLoading(true);
    try {
      const res = await api.post('/auth/reset-password', { token, new_password: newPassword });
      setMessage(res.data.message);
    } catch (err) {
      setError(getApiError(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center p-4 bg-slate-50 dark:bg-slate-950">
      <div className="card w-full max-w-md p-8">
        <Link to="/" className="flex items-center gap-2 justify-center mb-6">
          <div className="w-9 h-9 rounded-xl bg-brand-600 text-white flex items-center justify-center">
            <Compass className="w-5 h-5" />
          </div>
          <span className="font-bold text-lg">AI Career Navigator</span>
        </Link>
        <h1 className="text-2xl font-bold text-center">Reset your password</h1>
        <p className="text-sm text-slate-500 text-center mt-1 mb-6">
          {token ? 'Enter your reset token and new password.' : 'We will generate a secure password reset token.'}
        </p>

        {message && <div className="mb-4 p-3 rounded-xl bg-emerald-50 dark:bg-emerald-900/30 text-emerald-700 dark:text-emerald-300 text-sm">{message}</div>}
        {error && <div className="mb-4 p-3 rounded-xl bg-red-50 dark:bg-red-900/30 text-red-700 dark:text-red-300 text-sm">{error}</div>}

        {!token ? (
          <form onSubmit={requestReset} className="space-y-4">
            <input className="input" type="email" required placeholder="Email address" value={email} onChange={(e) => setEmail(e.target.value)} />
            <button type="submit" disabled={loading} className="btn-primary w-full">
              {loading ? 'Sending...' : 'Send Reset Link'}
            </button>
          </form>
        ) : (
          <form onSubmit={confirmReset} className="space-y-4">
            <input className="input" required placeholder="Reset token" value={token} onChange={(e) => setToken(e.target.value)} />
            <input className="input" type="password" minLength={8} required placeholder="New password (min 8 chars)" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} />
            <button type="submit" disabled={loading} className="btn-primary w-full">
              {loading ? 'Updating...' : 'Reset Password'}
            </button>
          </form>
        )}

        <p className="text-xs text-center text-slate-500 mt-6">
          <Link to="/login" className="text-brand-600 font-medium hover:underline">Back to Sign In</Link>
        </p>
      </div>
    </div>
  );
};
