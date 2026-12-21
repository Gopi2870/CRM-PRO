import React, { useEffect, useState } from 'react';
import { Plus, ArrowRightCircle, Sparkles } from 'lucide-react';
import { api } from '../lib/api';

export const LeadsPage: React.FC = () => {
  const [leads, setLeads] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [showModal, setShowModal] = useState(false);
  const [form, setForm] = useState({ name: '', email: '', company: '', source: 'Website', estimated_value: 0 });

  const fetchLeads = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await api.get('/leads');
      setLeads(res.data.items);
    } catch {
      setError('Unable to reach backend API. Ensure the FastAPI server is running on port 8000.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchLeads();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post('/leads', form);
    setShowModal(false);
    setForm({ name: '', email: '', company: '', source: 'Website', estimated_value: 0 });
    fetchLeads();
  };

  const handleConvert = async (id: string) => {
    await api.post(`/leads/${id}/convert`, { create_deal: true });
    fetchLeads();
  };

  const handleAIScore = async (id: string) => {
    await api.post(`/ai/lead-score/${id}`);
    fetchLeads();
  };

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold">Leads</h1>
          <p className="text-sm text-slate-500">Track, score, and convert leads into customers and deals</p>
        </div>
        <button
          onClick={() => setShowModal(true)}
          className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-medium flex items-center gap-1.5"
        >
          <Plus className="w-4 h-4" /> Add Lead
        </button>
      </div>

      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 dark:bg-slate-800/60 text-slate-500 text-xs uppercase">
              <tr>
                <th className="px-4 py-3">Name</th>
                <th className="px-4 py-3">Company</th>
                <th className="px-4 py-3">Source</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Score</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {loading ? (
                <tr><td colSpan={6} className="px-4 py-8 text-center text-slate-400">Loading...</td></tr>
              ) : leads.length === 0 ? (
                <tr><td colSpan={6} className="px-4 py-8 text-center text-slate-400">No leads yet</td></tr>
              ) : (
                leads.map((l) => (
                  <tr key={l.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/40">
                    <td className="px-4 py-3 font-medium">{l.name}</td>
                    <td className="px-4 py-3 text-slate-500">{l.company || '—'}</td>
                    <td className="px-4 py-3 text-slate-500">{l.source}</td>
                    <td className="px-4 py-3">
                      <span className="px-2 py-0.5 rounded-full text-xs font-medium bg-indigo-50 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300">
                        {l.status}
                      </span>
                    </td>
                    <td className="px-4 py-3 font-semibold">{l.score || 0}/100</td>
                    <td className="px-4 py-3 text-right flex justify-end gap-2">
                      <button
                        onClick={() => handleAIScore(l.id)}
                        title="AI Lead Score"
                        className="px-2 py-1 rounded border border-slate-200 dark:border-slate-700 text-xs flex items-center gap-1 hover:bg-slate-100 dark:hover:bg-slate-800"
                      >
                        <Sparkles className="w-3.5 h-3.5 text-indigo-500" /> Score
                      </button>
                      {l.status !== 'Converted' && (
                        <button
                          onClick={() => handleConvert(l.id)}
                          className="px-2 py-1 rounded bg-emerald-600 text-white text-xs flex items-center gap-1 hover:bg-emerald-700"
                        >
                          <ArrowRightCircle className="w-3.5 h-3.5" /> Convert
                        </button>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {showModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl max-w-md w-full p-6">
            <h2 className="text-lg font-semibold mb-4">Add Lead</h2>
            <form onSubmit={handleCreate} className="space-y-3">
              <input
                required
                placeholder="Lead Name *"
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
              />
              <input
                type="email"
                placeholder="Email"
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
              />
              <input
                placeholder="Company"
                value={form.company}
                onChange={(e) => setForm({ ...form, company: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
              />
              <input
                type="number"
                placeholder="Estimated Value ($)"
                value={form.estimated_value}
                onChange={(e) => setForm({ ...form, estimated_value: Number(e.target.value) })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
              />
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowModal(false)} className="px-4 py-2 rounded-lg border text-sm">
                  Cancel
                </button>
                <button type="submit" className="px-4 py-2 rounded-lg bg-indigo-600 text-white text-sm font-medium">
                  Save Lead
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
