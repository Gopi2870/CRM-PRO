import React, { useEffect, useState } from 'react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';
import { Users, UserPlus, DollarSign, Briefcase, TrendingUp, LifeBuoy } from 'lucide-react';
import { api } from '../lib/api';

const COLORS = ['#4f46e5', '#06b6d4', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6'];

export const DashboardPage: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadDashboard = () => {
    setLoading(true);
    setError('');
    api
      .get('/analytics/dashboard')
      .then((res) => setData(res.data))
      .catch(() => setError('Failed to load dashboard metrics. Ensure the backend server is running on port 8000.'))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadDashboard();
  }, []);

  if (loading) {
    return (
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 animate-pulse">
        {[...Array(4)].map((_, i) => (
          <div key={i} className="h-28 rounded-xl bg-slate-200 dark:bg-slate-800" />
        ))}
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="p-4 rounded-lg bg-red-50 dark:bg-red-950/40 text-red-600 text-sm flex items-center justify-between">
        <span>{error}</span>
        <button onClick={loadDashboard} className="px-3 py-1 rounded bg-red-600 text-white text-xs font-medium">
          Retry
        </button>
      </div>
    );
  }

  const { kpis, lead_sources, pipeline_stages, upcoming_tasks, recent_activities } = data;

  const cards = [
    { label: 'Total Leads', value: `${kpis.total_leads} (${kpis.interested_leads ?? 0} interested)`, icon: UserPlus, color: 'text-cyan-600' },
    { label: 'Businesses Discovered', value: kpis.total_businesses ?? 0, icon: Users, color: 'text-indigo-600' },
    { label: 'Calls (Success / Failed)', value: `${kpis.total_calls ?? 0} (${kpis.successful_calls ?? 0} / ${kpis.failed_calls ?? 0})`, icon: Briefcase, color: 'text-amber-600' },
    { label: 'Pending Follow-ups', value: kpis.pending_follow_ups ?? 0, icon: LifeBuoy, color: 'text-rose-600' },
    { label: 'Won Revenue', value: `$${kpis.total_revenue.toLocaleString()}`, icon: DollarSign, color: 'text-emerald-600' },
    { label: 'Conversion Rate', value: `${kpis.conversion_rate}%`, icon: TrendingUp, color: 'text-violet-600' },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Dashboard</h1>
        <p className="text-sm text-slate-500 mt-0.5">Real-time business overview from your organization database</p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {cards.map((c) => {
          const Icon = c.icon;
          return (
            <div
              key={c.label}
              className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-5 flex items-center justify-between"
            >
              <div>
                <p className="text-xs font-medium text-slate-500 uppercase tracking-wider">{c.label}</p>
                <p className="text-2xl font-semibold mt-1">{c.value}</p>
              </div>
              <div className={`p-3 rounded-lg bg-slate-50 dark:bg-slate-800 ${c.color}`}>
                <Icon className="w-5 h-5" />
              </div>
            </div>
          );
        })}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-5">
          <h2 className="text-base font-semibold mb-4">Pipeline by Stage</h2>
          {pipeline_stages.length === 0 ? (
            <p className="text-sm text-slate-400 py-12 text-center">No deals recorded yet</p>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={pipeline_stages}>
                  <XAxis dataKey="stage" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Bar dataKey="value" fill="#4f46e5" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-5">
          <h2 className="text-base font-semibold mb-4">Lead Sources</h2>
          {lead_sources.length === 0 ? (
            <p className="text-sm text-slate-400 py-12 text-center">No leads recorded yet</p>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={lead_sources} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={85} label>
                    {lead_sources.map((_: any, idx: number) => (
                      <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-5">
          <h2 className="text-base font-semibold mb-3">Upcoming Tasks</h2>
          {upcoming_tasks.length === 0 ? (
            <p className="text-sm text-slate-400">No upcoming tasks</p>
          ) : (
            <ul className="divide-y divide-slate-100 dark:divide-slate-800">
              {upcoming_tasks.map((t: any) => (
                <li key={t.id} className="py-2.5 flex items-center justify-between text-sm">
                  <span className="font-medium">{t.title}</span>
                  <span className="text-xs text-slate-500">{t.due_date || 'No due date'}</span>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-5">
          <h2 className="text-base font-semibold mb-3">Recent Activities</h2>
          {recent_activities.length === 0 ? (
            <p className="text-sm text-slate-400">No recent activities</p>
          ) : (
            <ul className="divide-y divide-slate-100 dark:divide-slate-800">
              {recent_activities.map((a: any) => (
                <li key={a.id} className="py-2.5 text-sm">
                  <span className="font-medium">{a.subject}</span>
                  <span className="text-xs text-slate-500 ml-2 capitalize">({a.activity_type})</span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </div>
  );
};
