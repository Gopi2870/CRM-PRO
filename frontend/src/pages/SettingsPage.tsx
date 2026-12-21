import React, { useEffect, useState } from 'react';
import { api } from '../lib/api';

export const SettingsPage: React.FC = () => {
  const [org, setOrg] = useState<any>(null);
  const [notifications, setNotifications] = useState<any[]>([]);
  const [auditLogs, setAuditLogs] = useState<any[]>([]);

  useEffect(() => {
    api.get('/settings/organization').then((res) => setOrg(res.data)).catch(() => {});
    api.get('/notifications').then((res) => setNotifications(res.data.items)).catch(() => {});
    api.get('/settings/audit-logs').then((res) => setAuditLogs(res.data.items)).catch(() => {});
  }, []);

  const markAllRead = async () => {
    await api.put('/notifications/read-all');
    const res = await api.get('/notifications');
    setNotifications(res.data.items);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Settings & Notifications</h1>
        <p className="text-sm text-slate-500">Organization configuration, notifications, and security audit logs</p>
      </div>

      {org && (
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-5">
          <h2 className="text-base font-semibold mb-2">Organization Profile</h2>
          <p className="text-sm"><span className="text-slate-500">Name:</span> {org.name}</p>
          <p className="text-sm"><span className="text-slate-500">Slug:</span> {org.slug}</p>
          <p className="text-sm"><span className="text-slate-500">Plan:</span> <span className="uppercase">{org.plan}</span></p>
        </div>
      )}

      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-5">
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-base font-semibold">Notifications</h2>
          <button onClick={markAllRead} className="text-xs text-indigo-600 hover:underline">Mark all read</button>
        </div>
        {notifications.length === 0 ? (
          <p className="text-sm text-slate-400">No notifications</p>
        ) : (
          <ul className="divide-y divide-slate-100 dark:divide-slate-800 text-sm">
            {notifications.map((n) => (
              <li key={n.id} className="py-2 flex justify-between">
                <span className={n.is_read ? 'text-slate-500' : 'font-medium'}>{n.title}: {n.message}</span>
              </li>
            ))}
          </ul>
        )}
      </div>

      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-5">
        <h2 className="text-base font-semibold mb-3">Recent Audit Logs</h2>
        {auditLogs.length === 0 ? (
          <p className="text-sm text-slate-400">No audit logs available</p>
        ) : (
          <ul className="divide-y divide-slate-100 dark:divide-slate-800 text-xs">
            {auditLogs.slice(0, 15).map((log) => (
              <li key={log.id} className="py-2 flex justify-between text-slate-600 dark:text-slate-400">
                <span>{log.action} · {log.entity_type}</span>
                <span>{new Date(log.created_at).toLocaleString()}</span>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
};
