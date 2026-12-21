import React, { useEffect, useState } from 'react';
import { Plus } from 'lucide-react';
import { api } from '../lib/api';

const STAGES = ['Prospecting', 'Qualification', 'Proposal', 'Negotiation', 'Won', 'Lost'];

export const DealsPage: React.FC = () => {
  const [deals, setDeals] = useState<any[]>([]);
  const [summary, setSummary] = useState({ pipeline_value: 0, weighted_forecast: 0 });
  const [showModal, setShowModal] = useState(false);
  const [form, setForm] = useState({ title: '', value: 0, stage: 'Prospecting' });

  const fetchDeals = async () => {
    try {
      const res = await api.get('/deals');
      setDeals(res.data.items);
      setSummary({ pipeline_value: res.data.pipeline_value, weighted_forecast: res.data.weighted_forecast });
    } catch {
      // Backend offline
    }
  };

  useEffect(() => {
    fetchDeals();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post('/deals', form);
    setShowModal(false);
    setForm({ title: '', value: 0, stage: 'Prospecting' });
    fetchDeals();
  };

  const moveStage = async (dealId: string, newStage: string) => {
    await api.put(`/deals/${dealId}`, { stage: newStage });
    fetchDeals();
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold">Sales Pipeline</h1>
          <p className="text-sm text-slate-500">
            Open Pipeline: <span className="font-semibold text-slate-900 dark:text-white">${summary.pipeline_value.toLocaleString()}</span> ·
            Weighted Forecast: <span className="font-semibold text-indigo-600">${summary.weighted_forecast.toLocaleString()}</span>
          </p>
        </div>
        <button
          onClick={() => setShowModal(true)}
          className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-medium flex items-center gap-1.5"
        >
          <Plus className="w-4 h-4" /> New Deal
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-6 gap-4 overflow-x-auto">
        {STAGES.map((stage) => {
          const stageDeals = deals.filter((d) => d.stage === stage);
          return (
            <div key={stage} className="bg-slate-100/70 dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800 rounded-xl p-3 min-h-[360px]">
              <div className="flex items-center justify-between mb-3">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-600 dark:text-slate-300">{stage}</h3>
                <span className="text-xs px-1.5 py-0.5 rounded bg-slate-200 dark:bg-slate-800">{stageDeals.length}</span>
              </div>
              <div className="space-y-2.5">
                {stageDeals.map((d) => (
                  <div key={d.id} className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-lg p-3 shadow-xs">
                    <p className="text-sm font-medium">{d.title}</p>
                    <p className="text-xs text-emerald-600 font-semibold mt-1">${(d.value || 0).toLocaleString()}</p>
                    <select
                      value={d.stage}
                      onChange={(e) => moveStage(d.id, e.target.value)}
                      className="mt-2 w-full text-xs px-2 py-1 rounded border border-slate-200 dark:border-slate-700 bg-transparent"
                    >
                      {STAGES.map((s) => (
                        <option key={s} value={s}>{s}</option>
                      ))}
                    </select>
                  </div>
                ))}
              </div>
            </div>
          );
        })}
      </div>

      {showModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl max-w-md w-full p-6">
            <h2 className="text-lg font-semibold mb-4">Create Deal</h2>
            <form onSubmit={handleCreate} className="space-y-3">
              <input
                required
                placeholder="Deal Title *"
                value={form.title}
                onChange={(e) => setForm({ ...form, title: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
              />
              <input
                type="number"
                placeholder="Value ($)"
                value={form.value}
                onChange={(e) => setForm({ ...form, value: Number(e.target.value) })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
              />
              <select
                value={form.stage}
                onChange={(e) => setForm({ ...form, stage: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
              >
                {STAGES.map((s) => (
                  <option key={s} value={s}>{s}</option>
                ))}
              </select>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowModal(false)} className="px-4 py-2 rounded-lg border text-sm">
                  Cancel
                </button>
                <button type="submit" className="px-4 py-2 rounded-lg bg-indigo-600 text-white text-sm font-medium">
                  Create Deal
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
