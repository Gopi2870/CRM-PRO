import React, { useEffect, useState } from 'react';
import { Plus, Play, Pause, Square } from 'lucide-react';
import { api } from '../lib/api';

export const CampaignsPage: React.FC = () => {
  const [campaigns, setCampaigns] = useState<any[]>([]);
  const [showModal, setShowModal] = useState(false);
  const [form, setForm] = useState({ name: '', script: 'Hello, this is an AI assistant calling from our sales team.', max_attempts: 3 });

  const fetchCampaigns = async () => {
    try {
      const res = await api.get('/campaigns');
      setCampaigns(res.data.items);
    } catch {
      // Backend offline
    }
  };

  useEffect(() => {
    fetchCampaigns();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post('/campaigns', form);
    setShowModal(false);
    fetchCampaigns();
  };

  const triggerAction = async (id: string, action: string) => {
    await api.post(`/campaigns/${id}/action/${action}`);
    fetchCampaigns();
  };

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold">Calling Campaigns</h1>
          <p className="text-sm text-slate-500">Manage automated AI outbound calling campaigns and schedules</p>
        </div>
        <button onClick={() => setShowModal(true)} className="px-4 py-2 rounded-lg bg-indigo-600 text-white text-sm font-medium flex items-center gap-1.5">
          <Plus className="w-4 h-4" /> New Campaign
        </button>
      </div>

      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl divide-y divide-slate-100 dark:divide-slate-800">
        {campaigns.length === 0 ? (
          <p className="p-8 text-center text-sm text-slate-400">No calling campaigns yet</p>
        ) : (
          campaigns.map((c) => (
            <div key={c.id} className="p-4 flex items-center justify-between">
              <div>
                <p className="font-semibold text-sm">{c.name}</p>
                <p className="text-xs text-slate-500">Status: {c.status} · Hours: {c.calling_hours_start}–{c.calling_hours_end}</p>
              </div>
              <div className="flex items-center gap-2">
                {c.status !== 'Running' && (
                  <button onClick={() => triggerAction(c.id, 'start')} className="p-2 rounded border text-emerald-600 hover:bg-slate-100 dark:hover:bg-slate-800" title="Start">
                    <Play className="w-4 h-4" />
                  </button>
                )}
                {c.status === 'Running' && (
                  <button onClick={() => triggerAction(c.id, 'pause')} className="p-2 rounded border text-amber-600 hover:bg-slate-100 dark:hover:bg-slate-800" title="Pause">
                    <Pause className="w-4 h-4" />
                  </button>
                )}
                <button onClick={() => triggerAction(c.id, 'stop')} className="p-2 rounded border text-red-600 hover:bg-slate-100 dark:hover:bg-slate-800" title="Stop">
                  <Square className="w-4 h-4" />
                </button>
              </div>
            </div>
          ))
        )}
      </div>

      {showModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl max-w-md w-full p-6">
            <h2 className="text-lg font-semibold mb-4">Create Calling Campaign</h2>
            <form onSubmit={handleCreate} className="space-y-3">
              <input required placeholder="Campaign Name *" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm" />
              <textarea required rows={3} placeholder="AI Conversation Script *" value={form.script} onChange={(e) => setForm({ ...form, script: e.target.value })} className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm" />
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowModal(false)} className="px-4 py-2 rounded-lg border text-sm">Cancel</button>
                <button type="submit" className="px-4 py-2 rounded-lg bg-indigo-600 text-white text-sm font-medium">Create</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
