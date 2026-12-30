import React, { useEffect, useState } from 'react';
import { Bell, CheckCheck } from 'lucide-react';
import { Link } from 'react-router-dom';
import { api } from '../lib/api';
import { EmptyState } from '../components/EmptyState';

export const NotificationsPage: React.FC = () => {
  const [items, setItems] = useState<any[]>([]);

  const load = () => {
    api.get('/notifications').then((r) => setItems(r.data.notifications || []));
  };

  useEffect(() => {
    load();
  }, []);

  const markRead = async (id: string) => {
    await api.post(`/notifications/${id}/read`);
    setItems((prev) => prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)));
  };

  const markAll = async () => {
    await api.post('/notifications/read-all');
    setItems((prev) => prev.map((n) => ({ ...n, is_read: true })));
  };

  return (
    <div className="max-w-3xl space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Notifications</h1>
        {items.length > 0 && (
          <button onClick={markAll} className="btn-secondary text-xs"><CheckCheck className="w-4 h-4" /> Mark All Read</button>
        )}
      </div>

      {items.length === 0 ? (
        <EmptyState icon={Bell} title="You're all caught up" description="New job matches, application updates, and interview reminders will appear here." />
      ) : (
        <div className="space-y-3">
          {items.map((n) => (
            <div key={n.id} className={`card p-4 flex items-start justify-between gap-4 ${n.is_read ? 'opacity-70' : 'border-brand-400'}`}>
              <div>
                <p className="font-semibold text-sm">{n.title}</p>
                <p className="text-xs text-slate-600 dark:text-slate-300 mt-0.5">{n.message}</p>
                {n.link && <Link to={n.link} className="text-xs text-brand-600 hover:underline mt-1 inline-block">Open →</Link>}
              </div>
              {!n.is_read && (
                <button onClick={() => markRead(n.id)} className="text-xs text-brand-600 hover:underline shrink-0">Mark read</button>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
