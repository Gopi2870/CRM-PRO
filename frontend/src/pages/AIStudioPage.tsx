import React, { useState } from 'react';
import { Sparkles, Send } from 'lucide-react';
import { api } from '../lib/api';

export const AIStudioPage: React.FC = () => {
  const [question, setQuestion] = useState('');
  const [answer, setAnswer] = useState('');
  const [emailPurpose, setEmailPurpose] = useState('');
  const [emailDraft, setEmailDraft] = useState('');
  const [meetingNotes, setMeetingNotes] = useState('');
  const [meetingSummary, setMeetingSummary] = useState('');
  const [loading, setLoading] = useState(false);

  const askAssistant = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!question.trim()) return;
    setLoading(true);
    try {
      const res = await api.post('/ai/assistant', { question });
      setAnswer(res.data.answer);
    } finally {
      setLoading(false);
    }
  };

  const generateEmail = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!emailPurpose.trim()) return;
    const res = await api.post('/ai/email-generator', { purpose: emailPurpose, tone: 'Professional' });
    setEmailDraft(res.data.draft);
  };

  const summarizeMeeting = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!meetingNotes.trim()) return;
    const res = await api.post('/ai/meeting-summary', { notes: meetingNotes });
    setMeetingSummary(res.data.summary);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold flex items-center gap-2">
          <Sparkles className="w-6 h-6 text-indigo-600" /> AI Studio
        </h1>
        <p className="text-sm text-slate-500">Gemini-powered business assistant, email generator, and meeting summarizer</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-5 space-y-3">
          <h2 className="text-base font-semibold">AI Business Assistant</h2>
          <form onSubmit={askAssistant} className="flex gap-2">
            <input
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Ask about customers, revenue, leads, or tasks..."
              className="flex-1 px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
            />
            <button
              type="submit"
              disabled={loading}
              className="px-4 py-2 rounded-lg bg-indigo-600 text-white text-sm font-medium flex items-center gap-1"
            >
              <Send className="w-4 h-4" /> Ask
            </button>
          </form>
          {answer && (
            <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/60 text-sm whitespace-pre-wrap">
              {answer}
            </div>
          )}
        </div>

        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-5 space-y-3">
          <h2 className="text-base font-semibold">AI Follow-up Email Generator</h2>
          <form onSubmit={generateEmail} className="flex gap-2">
            <input
              value={emailPurpose}
              onChange={(e) => setEmailPurpose(e.target.value)}
              placeholder="e.g., Follow up on Q4 enterprise proposal"
              className="flex-1 px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
            />
            <button type="submit" className="px-4 py-2 rounded-lg bg-indigo-600 text-white text-sm font-medium">
              Draft
            </button>
          </form>
          {emailDraft && (
            <textarea
              rows={5}
              value={emailDraft}
              onChange={(e) => setEmailDraft(e.target.value)}
              className="w-full p-3 rounded-lg border border-slate-200 dark:border-slate-700 bg-transparent text-sm"
            />
          )}
        </div>

        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-5 space-y-3 lg:col-span-2">
          <h2 className="text-base font-semibold">AI Meeting Summarizer</h2>
          <form onSubmit={summarizeMeeting} className="space-y-3">
            <textarea
              rows={3}
              value={meetingNotes}
              onChange={(e) => setMeetingNotes(e.target.value)}
              placeholder="Paste raw meeting notes here..."
              className="w-full p-3 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
            />
            <button type="submit" className="px-4 py-2 rounded-lg bg-indigo-600 text-white text-sm font-medium">
              Summarize Notes
            </button>
          </form>
          {meetingSummary && (
            <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/60 text-sm whitespace-pre-wrap">
              {meetingSummary}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
