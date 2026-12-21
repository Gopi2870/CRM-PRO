import React, { useEffect, useState } from 'react';
import { Plus } from 'lucide-react';
import { api } from '../lib/api';

const STATUSES = ['Open', 'In Progress', 'Waiting', 'Resolved', 'Closed'];

export const SupportPage: React.FC = () => {
  const [tickets, setTickets] = useState<any[]>([]);
  const [showModal, setShowModal] = useState(false);
  const [form, setForm] = useState({ subject: '', description: '', priority: 'Medium', category: 'General' });

  const fetchTickets = async () => {
    try {
      const res = await api.get('/tickets');
      setTickets(res.data.items);
    } catch {
      // Backend offline
    }
  };

  useEffect(() => {
    fetchTickets();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post('/tickets', form);
    setShowModal(false);
    setForm({ subject: '', description: '', priority: 'Medium', category: 'General' });
    fetchTickets();
  };

  const updateStatus = async (id: string, status: string) => {
    await api.put(`/tickets/${id}`, { status });
    fetchTickets();
  };

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold">Customer Support</h1>
          <p className="text-sm text-slate-500">Manage support tickets, priorities, and resolutions</p>
        </div>
        <button
          onClick={() => setShowModal(true)}
          className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-medium flex items-center gap-1.5"
        >
          <Plus className="w-4 h-4" /> New Ticket
        </button>
      </div>

      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl divide-y divide-slate-100 dark:divide-slate-800">
        {tickets.length === 0 ? (
          <p className="p-8 text-center text-sm text-slate-400">No support tickets</p>
        ) : (
          tickets.map((t) => (
            <div key={t.id} className="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div>
                <p className="text-sm font-semibold">{t.subject}</p>
                <p className="text-xs text-slate-500 mt-0.5">{t.description}</p>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-xs px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800">{t.priority}</span>
                <select
                  value={t.status}
                  onChange={(e) => updateStatus(t.id, e.target.value)}
                  className="text-xs px-2 py-1 rounded border border-slate-200 dark:border-slate-700 bg-transparent"
                >
                  {STATUSES.map((s) => (
                    <option key={s} value={s}>{s}</option>
                  ))}
                </select>
              </div>
            </div>
          ))
        )}
      </div>

      {showModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl max-w-md w-full p-6">
            <h2 className="text-lg font-semibold mb-4">Create Support Ticket</h2>
            <form onSubmit={handleCreate} className="space-y-3">
              <input
                required
                placeholder="Subject *"
                value={form.subject}
                onChange={(e) => setForm({ ...form, subject: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
              />
              <textarea
                required
                rows={3}
                placeholder="Description *"
                value={form.description}
                onChange={(e) => setForm({ ...form, description: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
              />
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowModal(false)} className="px-4 py-2 rounded-lg border text-sm">
                  Cancel
                </button>
                <button type="submit" className="px-4 py-2 rounded-lg bg-indigo-600 text-white text-sm font-medium">
                  Submit Ticket
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
