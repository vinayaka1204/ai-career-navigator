import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { FileUp } from 'lucide-react';
import { api, getApiError } from '../lib/api';

export const ResumeUploadPage: React.FC = () => {
  const navigate = useNavigate();
  const [file, setFile] = useState<File | null>(null);
  const [title, setTitle] = useState('');
  const [targetRole, setTargetRole] = useState('');
  const [jobDesc, setJobDesc] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) {
      setError('Please select a PDF or DOCX resume file.');
      return;
    }
    setError('');
    setLoading(true);
    try {
      const formData = new FormData();
      formData.append('file', file);
      if (title) formData.append('title', title);
      if (targetRole) formData.append('target_role', targetRole);
      if (jobDesc) formData.append('job_description', jobDesc);
      const res = await api.post('/resumes/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      navigate(`/resumes/analysis?id=${res.data.resume.id}`);
    } catch (err) {
      setError(getApiError(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Upload Resume</h1>
        <p className="text-sm text-slate-500">Upload a text-based PDF or DOCX file (max 10 MB) for parsing and ATS analysis.</p>
      </div>

      {error && <div className="p-3 rounded-xl bg-red-50 dark:bg-red-900/30 text-red-700 dark:text-red-300 text-sm">{error}</div>}

      <form onSubmit={handleSubmit} className="card p-6 space-y-4">
        <label className="block border-2 border-dashed border-slate-300 dark:border-slate-700 rounded-2xl p-10 text-center cursor-pointer hover:border-brand-500 transition">
          <FileUp className="w-10 h-10 mx-auto text-brand-600 mb-3" />
          <p className="font-medium text-sm">{file ? file.name : 'Click to choose a PDF or DOCX resume'}</p>
          <p className="text-xs text-slate-500 mt-1">Automatically extracts contact info, skills, education, projects & experience</p>
          <input type="file" accept=".pdf,.docx,.doc" className="hidden" onChange={(e) => setFile(e.target.files?.[0] || null)} />
        </label>

        <div className="grid md:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-medium mb-1">Resume Title (optional)</label>
            <input className="input" placeholder="e.g. Backend Engineer v1" value={title} onChange={(e) => setTitle(e.target.value)} />
          </div>
          <div>
            <label className="block text-xs font-medium mb-1">Target Role (optional)</label>
            <input className="input" placeholder="e.g. Python Developer" value={targetRole} onChange={(e) => setTargetRole(e.target.value)} />
          </div>
        </div>

        <div>
          <label className="block text-xs font-medium mb-1">Job Description for Matching (optional)</label>
          <textarea className="input min-h-[120px]" placeholder="Paste a target job description to detect matching and missing keywords..." value={jobDesc} onChange={(e) => setJobDesc(e.target.value)} />
        </div>

        <button type="submit" disabled={loading} className="btn-primary">
          {loading ? 'Parsing & Analyzing...' : 'Upload & Analyze Resume'}
        </button>
      </form>
    </div>
  );
};
