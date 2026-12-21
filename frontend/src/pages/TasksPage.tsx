import React, { useEffect, useState } from 'react';
import { Plus, CheckCircle2, Circle } from 'lucide-react';
import { api } from '../lib/api';

export const TasksPage: React.FC = () => {
  const [tasks, setTasks] = useState<any[]>([]);
  const [showModal, setShowModal] = useState(false);
  const [form, setForm] = useState({ title: '', priority: 'Medium', due_date: '', category: 'Follow-up' });

  const fetchTasks = async () => {
    try {
      const res = await api.get('/tasks');
      setTasks(res.data.items);
    } catch {
      // Backend offline
    }
  };

  useEffect(() => {
    fetchTasks();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post('/tasks', form);
    setShowModal(false);
    setForm({ title: '', priority: 'Medium', due_date: '', category: 'Follow-up' });
    fetchTasks();
  };

  const toggleComplete = async (task: any) => {
    const nextStatus = task.status === 'Completed' ? 'Pending' : 'Completed';
    await api.put(`/tasks/${task.id}`, { status: nextStatus });
    fetchTasks();
  };

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold">Tasks & Follow-ups</h1>
          <p className="text-sm text-slate-500">Stay on top of customer follow-ups and team deliverables</p>
        </div>
        <button
          onClick={() => setShowModal(true)}
          className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-medium flex items-center gap-1.5"
        >
          <Plus className="w-4 h-4" /> Add Task
        </button>
      </div>

      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl divide-y divide-slate-100 dark:divide-slate-800">
        {tasks.length === 0 ? (
          <p className="p-8 text-center text-sm text-slate-400">No tasks yet</p>
        ) : (
          tasks.map((t) => (
            <div key={t.id} className="p-4 flex items-center justify-between hover:bg-slate-50 dark:hover:bg-slate-800/40">
              <div className="flex items-center gap-3">
                <button onClick={() => toggleComplete(t)} className="text-indigo-600">
                  {t.status === 'Completed' ? <CheckCircle2 className="w-5 h-5" /> : <Circle className="w-5 h-5 text-slate-400" />}
                </button>
                <div>
                  <p className={`text-sm font-medium ${t.status === 'Completed' ? 'line-through text-slate-400' : ''}`}>
                    {t.title}
                  </p>
                  <p className="text-xs text-slate-500">
                    {t.category} · Priority: {t.priority} {t.due_date ? `· Due ${t.due_date}` : ''}
                  </p>
                </div>
              </div>
              {t.is_overdue && (
                <span className="px-2 py-0.5 rounded-full text-xs font-medium bg-red-50 text-red-700 dark:bg-red-950 dark:text-red-300">
                  Overdue
                </span>
              )}
            </div>
          ))
        )}
      </div>

      {showModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl max-w-md w-full p-6">
            <h2 className="text-lg font-semibold mb-4">Create Task</h2>
            <form onSubmit={handleCreate} className="space-y-3">
              <input
                required
                placeholder="Task Title *"
                value={form.title}
                onChange={(e) => setForm({ ...form, title: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
              />
              <input
                type="date"
                value={form.due_date}
                onChange={(e) => setForm({ ...form, due_date: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
              />
              <select
                value={form.priority}
                onChange={(e) => setForm({ ...form, priority: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
              >
                <option value="Low">Low</option>
                <option value="Medium">Medium</option>
                <option value="High">High</option>
                <option value="Urgent">Urgent</option>
              </select>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowModal(false)} className="px-4 py-2 rounded-lg border text-sm">
                  Cancel
                </button>
                <button type="submit" className="px-4 py-2 rounded-lg bg-indigo-600 text-white text-sm font-medium">
                  Save Task
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
