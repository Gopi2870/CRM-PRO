import React, { useEffect, useState } from 'react';
import { Globe, Upload, UserPlus, Search } from 'lucide-react';
import { api } from '../lib/api';

export const BusinessDiscoveryPage: React.FC = () => {
  const [records, setRecords] = useState<any[]>([]);
  const [filters, setFilters] = useState({ country: 'IN', state: '', city: '', industry: '', business_name: '', max_results: 25 });
  const [message, setMessage] = useState('');
  const [selected, setSelected] = useState<string[]>([]);

  const fetchRecords = async () => {
    try {
      const res = await api.get('/discovery/records');
      setRecords(res.data.items);
    } catch {
      // Backend offline
    }
  };

  useEffect(() => {
    fetchRecords();
  }, []);

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await api.post('/discovery/search', filters);
    setMessage(res.data.message || `Inserted ${res.data.inserted} records`);
    fetchRecords();
  };

  const handleCsvUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const formData = new FormData();
    formData.append('file', file);
    const res = await api.post('/discovery/import/csv', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    setMessage(`Imported ${res.data.inserted} businesses (${res.data.duplicates} duplicates skipped).`);
    fetchRecords();
  };

  const promoteSelected = async () => {
    if (selected.length === 0) return;
    const res = await api.post('/discovery/promote-to-leads', { record_ids: selected });
    setMessage(`Promoted ${res.data.promoted} business records to Lead Database.`);
    setSelected([]);
    fetchRecords();
  };

  const toggleSelect = (id: string) => {
    setSelected((prev) => (prev.includes(id) ? prev.filter((i) => i !== id) : [...prev, id]));
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold flex items-center gap-2">
            <Globe className="w-6 h-6 text-indigo-600" /> Business Discovery
          </h1>
          <p className="text-sm text-slate-500">Discover authorized B2B businesses, validate contacts, and promote to leads</p>
        </div>
        <div className="flex items-center gap-2">
          <label className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 text-sm font-medium flex items-center gap-1.5 cursor-pointer hover:bg-slate-100 dark:hover:bg-slate-800">
            <Upload className="w-4 h-4" /> Import CSV
            <input type="file" accept=".csv" onChange={handleCsvUpload} className="hidden" />
          </label>
          {selected.length > 0 && (
            <button
              onClick={promoteSelected}
              className="px-4 py-2 rounded-lg bg-emerald-600 text-white text-sm font-medium flex items-center gap-1.5"
            >
              <UserPlus className="w-4 h-4" /> Promote ({selected.length}) to Leads
            </button>
          )}
        </div>
      </div>

      <form onSubmit={handleSearch} className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-4 grid grid-cols-1 sm:grid-cols-3 lg:grid-cols-6 gap-3">
        <input placeholder="Country (e.g. IN)" value={filters.country} onChange={(e) => setFilters({ ...filters, country: e.target.value })} className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm" />
        <input placeholder="State" value={filters.state} onChange={(e) => setFilters({ ...filters, state: e.target.value })} className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm" />
        <input placeholder="City" value={filters.city} onChange={(e) => setFilters({ ...filters, city: e.target.value })} className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm" />
        <input placeholder="Industry" value={filters.industry} onChange={(e) => setFilters({ ...filters, industry: e.target.value })} className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm" />
        <input placeholder="Business Name" value={filters.business_name} onChange={(e) => setFilters({ ...filters, business_name: e.target.value })} className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm" />
        <button type="submit" className="px-4 py-2 rounded-lg bg-indigo-600 text-white text-sm font-medium flex items-center justify-center gap-1.5">
          <Search className="w-4 h-4" /> Search
        </button>
      </form>

      {message && (
        <div className="p-3 rounded-lg bg-indigo-50 dark:bg-indigo-950/40 border border-indigo-200 dark:border-indigo-900 text-indigo-700 dark:text-indigo-300 text-sm">
          {message}
        </div>
      )}

      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 dark:bg-slate-800/60 text-slate-500 text-xs uppercase">
            <tr>
              <th className="px-4 py-3 w-10"></th>
              <th className="px-4 py-3">Business Name</th>
              <th className="px-4 py-3">Phone</th>
              <th className="px-4 py-3">City / State</th>
              <th className="px-4 py-3">Source</th>
              <th className="px-4 py-3">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
            {records.length === 0 ? (
              <tr><td colSpan={6} className="px-4 py-8 text-center text-slate-400">No discovered businesses yet. Import a CSV or run a directory search.</td></tr>
            ) : (
              records.map((r) => (
                <tr key={r.id}>
                  <td className="px-4 py-3">
                    <input type="checkbox" checked={selected.includes(r.id)} onChange={() => toggleSelect(r.id)} disabled={r.converted_to_lead} />
                  </td>
                  <td className="px-4 py-3 font-medium">{r.business_name}</td>
                  <td className="px-4 py-3 text-slate-500">{r.phone || '—'}</td>
                  <td className="px-4 py-3 text-slate-500">{[r.city, r.state].filter(Boolean).join(', ') || '—'}</td>
                  <td className="px-4 py-3 text-slate-500">{r.data_source}</td>
                  <td className="px-4 py-3">
                    <span className="px-2 py-0.5 rounded-full text-xs bg-slate-100 dark:bg-slate-800">{r.converted_to_lead ? 'In Leads' : r.verification_status}</span>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};
