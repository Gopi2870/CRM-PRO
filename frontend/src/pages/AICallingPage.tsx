import React, { useEffect, useState } from 'react';
import { PhoneCall, AlertCircle } from 'lucide-react';
import { api } from '../lib/api';

export const AICallingPage: React.FC = () => {
  const [leads, setLeads] = useState<any[]>([]);
  const [history, setHistory] = useState<any[]>([]);
  const [selectedLead, setSelectedLead] = useState('');
  const [script, setScript] = useState('Hello, this is an AI assistant calling on behalf of our company to share how we can help your business.');
  const [statusMsg, setStatusMsg] = useState('');
  const [errorMsg, setErrorMsg] = useState('');

  const loadData = async () => {
    try {
      const [lRes, hRes] = await Promise.all([api.get('/leads'), api.get('/calling/history')]);
      setLeads(lRes.data.items);
      setHistory(hRes.data.items);
    } catch {
      // Backend offline
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const initiateCall = async (e: React.FormEvent) => {
    e.preventDefault();
    setStatusMsg('');
    setErrorMsg('');
    try {
      const res = await api.post('/calling/initiate', { lead_id: selectedLead, script, record_call: true });
      setStatusMsg(`Call initiated (Status: ${res.data.status})`);
      loadData();
    } catch (err: any) {
      setErrorMsg(err.response?.data?.detail || 'Failed to initiate call');
    }
  };

  const eligibleLeads = leads.filter((l) => l.calling_eligible);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold flex items-center gap-2">
          <PhoneCall className="w-6 h-6 text-indigo-600" /> AI Voice Calling
        </h1>
        <p className="text-sm text-slate-500">Initiate authorized AI outbound calls with consent & DND compliance checks</p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-4">
          <p className="text-xs text-slate-500 uppercase">Eligible Leads</p>
          <p className="text-2xl font-semibold mt-1">{eligibleLeads.length}</p>
        </div>
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-4">
          <p className="text-xs text-slate-500 uppercase">Total Calls</p>
          <p className="text-2xl font-semibold mt-1">{history.length}</p>
        </div>
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-4">
          <p className="text-xs text-slate-500 uppercase">Completed Calls</p>
          <p className="text-2xl font-semibold mt-1">{history.filter((c) => c.status === 'completed').length}</p>
        </div>
      </div>

      <form onSubmit={initiateCall} className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-5 space-y-4">
        <h2 className="text-base font-semibold">Place Outbound AI Call</h2>
        {errorMsg && (
          <div className="p-3 rounded-lg bg-red-50 dark:bg-red-950/40 text-red-600 text-sm flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" /> {errorMsg}
          </div>
        )}
        {statusMsg && (
          <div className="p-3 rounded-lg bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 text-sm">{statusMsg}</div>
        )}
        <select
          required
          value={selectedLead}
          onChange={(e) => setSelectedLead(e.target.value)}
          className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
        >
          <option value="">Select a lead...</option>
          {leads.map((l) => (
            <option key={l.id} value={l.id}>
              {l.name} ({l.phone || 'No phone'}) — {l.calling_eligible ? 'Eligible' : 'Consent Required'}
            </option>
          ))}
        </select>
        <textarea
          rows={3}
          value={script}
          onChange={(e) => setScript(e.target.value)}
          className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
        />
        <button type="submit" className="px-4 py-2 rounded-lg bg-indigo-600 text-white text-sm font-medium">
          Initiate AI Call
        </button>
      </form>
    </div>
  );
};
