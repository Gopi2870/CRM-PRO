import React, { useEffect, useState } from 'react';
import { api } from '../lib/api';

export const CallHistoryPage: React.FC = () => {
  const [calls, setCalls] = useState<any[]>([]);

  useEffect(() => {
    api.get('/calling/history').then((res) => setCalls(res.data.items)).catch(() => {});
  }, []);

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-semibold">Call History</h1>
        <p className="text-sm text-slate-500">Complete log of outbound AI calls and provider statuses</p>
      </div>
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 dark:bg-slate-800/60 text-slate-500 text-xs uppercase">
            <tr>
              <th className="px-4 py-3">Business</th>
              <th className="px-4 py-3">Phone</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">Duration</th>
              <th className="px-4 py-3">Outcome</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
            {calls.length === 0 ? (
              <tr><td colSpan={5} className="px-4 py-8 text-center text-slate-400">No calls recorded yet</td></tr>
            ) : (
              calls.map((c) => (
                <tr key={c.id}>
                  <td className="px-4 py-3 font-medium">{c.business_name || '—'}</td>
                  <td className="px-4 py-3 text-slate-500">{c.phone_number}</td>
                  <td className="px-4 py-3 capitalize">{c.status}</td>
                  <td className="px-4 py-3">{c.duration_seconds || 0}s</td>
                  <td className="px-4 py-3">{c.outcome || '—'}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};
