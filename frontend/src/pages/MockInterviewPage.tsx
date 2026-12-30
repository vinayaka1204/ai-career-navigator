import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Mic, MicOff, Send } from 'lucide-react';
import { api } from '../lib/api';

export const MockInterviewPage: React.FC = () => {
  const [params] = useSearchParams();
  const [interview, setInterview] = useState<any>(null);
  const [idx, setIdx] = useState(0);
  const [answer, setAnswer] = useState('');
  const [evaluation, setEvaluation] = useState<any>(null);
  const [listening, setListening] = useState(false);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const sid = params.get('sessionId');
    api.get('/interviews').then((r) => {
      const list = r.data.interviews || [];
      if (sid) {
        const found = list.find((x: any) => x.id === sid);
        if (found) setInterview(found);
      } else if (list.length > 0) {
        setInterview(list[0]);
      } else {
        api.post('/interviews/generate', { role: 'Software Engineer', interview_type: 'mixed', count: 5 })
          .then((cr) => setInterview(cr.data.interview));
      }
    });
  }, []);

  const toggleVoice = () => {
    const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SpeechRecognition) {
      alert('Voice recognition is not supported in this browser. Try Chrome or Edge, or type your answer.');
      return;
    }
    const recognition = new SpeechRecognition();
    recognition.lang = 'en-US';
    recognition.interimResults = false;
    recognition.onstart = () => setListening(true);
    recognition.onend = () => setListening(false);
    recognition.onresult = (event: any) => {
      const transcript = event.results[0][0].transcript;
      setAnswer((prev) => `${prev} ${transcript}`.trim());
    };
    recognition.start();
  };

  const submitAnswer = async () => {
    if (!interview || !answer.trim()) return;
    const q = interview.questions[idx];
    setLoading(true);
    try {
      const res = await api.post(`/interviews/${interview.id}/evaluate`, {
        question_id: q.id,
        question: q.question,
        answer,
        category: q.category,
      });
      setEvaluation(res.data);
    } finally {
      setLoading(false);
    }
  };

  if (!interview) return <div className="card p-8 text-center">Preparing mock interview session...</div>;
  const q = interview.questions?.[idx];

  return (
    <div className="max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold">AI Mock Interview</h1>
        <p className="text-sm text-slate-500">{interview.role} • Question {idx + 1} of {interview.questions.length}</p>
      </div>

      {q && (
        <div className="card p-6 space-y-4">
          <div className="flex items-center gap-2">
            <span className="badge bg-brand-50 text-brand-700 capitalize">{q.category}</span>
            <span className="badge bg-slate-100 dark:bg-slate-800 capitalize">{q.difficulty}</span>
          </div>
          <p className="text-lg font-semibold">{q.question}</p>
          <p className="text-xs text-slate-500">Hint: {q.tips}</p>

          <textarea className="input min-h-[150px]" value={answer} onChange={(e) => setAnswer(e.target.value)} placeholder="Type your answer or click Voice Input to speak..." />

          <div className="flex flex-wrap gap-3">
            <button onClick={toggleVoice} type="button" className="btn-secondary">
              {listening ? <MicOff className="w-4 h-4 text-red-500" /> : <Mic className="w-4 h-4" />}
              {listening ? 'Listening...' : 'Voice Input'}
            </button>
            <button onClick={submitAnswer} disabled={loading || !answer.trim()} className="btn-primary">
              <Send className="w-4 h-4" /> {loading ? 'Evaluating...' : 'Evaluate Answer'}
            </button>
            {idx < interview.questions.length - 1 && (
              <button
                onClick={() => {
                  setIdx((i) => i + 1);
                  setAnswer('');
                  setEvaluation(null);
                }}
                className="btn-secondary ml-auto"
              >
                Next Question →
              </button>
            )}
          </div>
        </div>
      )}

      {evaluation && (
        <div className="card p-6 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold">Answer Evaluation</h2>
            <span className="text-xl font-bold text-brand-600">{evaluation.evaluation.score}/100</span>
          </div>
          <p className="text-sm text-slate-700 dark:text-slate-300">{evaluation.evaluation.feedback}</p>
          <div className="grid md:grid-cols-2 gap-4 text-sm pt-2">
            <div>
              <p className="font-medium text-emerald-600 mb-1">Strengths</p>
              <ul className="list-disc pl-5 text-xs space-y-1">{evaluation.evaluation.strengths.map((s: string, i: number) => <li key={i}>{s}</li>)}</ul>
            </div>
            <div>
              <p className="font-medium text-amber-600 mb-1">Improvements</p>
              <ul className="list-disc pl-5 text-xs space-y-1">{evaluation.evaluation.improvements.map((s: string, i: number) => <li key={i}>{s}</li>)}</ul>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
