import React, { useEffect, useState } from 'react';
import { Mic } from 'lucide-react';
import { api } from '../lib/api';

export const CallRecordingsPage: React.FC = () => {
  const [recordings, setRecordings] = useState<any[]>([]);

  useEffect(() => {
    api.get('/calling/recordings').then((res) => setRecordings(res.data.items)).catch(() => {});
  }, []);

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-semibold flex items-center gap-2">
          <Mic className="w-6 h-6 text-indigo-600" /> Call Recordings
        </h1>
        <p className="text-sm text-slate-500">Private, authenticated call recordings from telephony webhooks</p>
      </div>
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl divide-y divide-slate-100 dark:divide-slate-800">
        {recordings.length === 0 ? (
          <p className="p-8 text-center text-sm text-slate-400">No call recordings available yet</p>
        ) : (
          recordings.map((r) => (
            <div key={r.id} className="p-4 flex items-center justify-between text-sm">
              <div>
                <p className="font-medium">Call ID: {r.call_id}</p>
                <p className="text-xs text-slate-500">Duration: {r.duration_seconds}s · Provider ID: {r.provider_recording_id}</p>
              </div>
              <span className="px-2 py-0.5 rounded-full text-xs bg-emerald-50 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300">
                {r.status}
              </span>
            </div>
          ))
        )}
      </div>
    </div>
  );
};
