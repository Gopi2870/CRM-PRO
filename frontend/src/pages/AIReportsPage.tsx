import React, { useEffect, useState } from 'react';
import { Download, FileText } from 'lucide-react';
import { api } from '../lib/api';

export const AIReportsPage: React.FC = () => {
  const [reports, setReports] = useState<any[]>([]);

  useEffect(() => {
    api.get('/reports/calls').then((res) => setReports(res.data.items)).catch(() => {});
  }, []);

  const exportCsv = async () => {
    const res = await api.get('/reports/calls/export/csv', { responseType: 'blob' });
    const url = window.URL.createObjectURL(new Blob([res.data]));
    const a = document.createElement('a');
    a.href = url;
    a.download = 'call_reports.csv';
    a.click();
  };

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold flex items-center gap-2">
            <FileText className="w-6 h-6 text-indigo-600" /> AI Call Reports
          </h1>
          <p className="text-sm text-slate-500">Structured AI call summaries, outcomes, and sentiment analysis</p>
        </div>
        <button onClick={exportCsv} className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 text-sm font-medium flex items-center gap-1.5">
          <Download className="w-4 h-4" /> Export CSV
        </button>
      </div>
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl divide-y divide-slate-100 dark:divide-slate-800">
        {reports.length === 0 ? (
          <p className="p-8 text-center text-sm text-slate-400">No AI call reports generated yet</p>
        ) : (
          reports.map((r) => (
            <div key={r.id} className="p-4 space-y-1">
              <div className="flex items-center justify-between">
                <p className="font-semibold text-sm">{r.business_name || r.phone_number}</p>
                <span className="text-xs px-2 py-0.5 rounded bg-indigo-50 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300">{r.outcome}</span>
              </div>
              <p className="text-xs text-slate-500">{r.ai_summary}</p>
            </div>
          ))
        )}
      </div>
    </div>
  );
};
