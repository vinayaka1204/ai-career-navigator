import React from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  BarChart3,
  Bot,
  Briefcase,
  CheckCircle2,
  Compass,
  FileCheck2,
  Mic,
  ShieldCheck,
  Sparkles,
} from 'lucide-react';
import { useTheme } from '../context/ThemeContext';

const features = [
  { icon: FileCheck2, title: 'AI Resume Analyzer', desc: 'Upload PDF or DOCX to extract skills, check ATS compatibility, spot typos, and export an improved PDF.' },
  { icon: Briefcase, title: 'Real-Time Job Feeds', desc: 'Live postings synced from Greenhouse, Lever, Ashby, and Adzuna APIs — zero fake or fabricated jobs.' },
  { icon: Sparkles, title: 'Intelligent Job Matching', desc: 'Weighted matching across skills (40%), experience (20%), education (15%), title (15%), and location (10%).' },
  { icon: Bot, title: 'AI Career Assistant', desc: 'Contextual RAG chatbot grounded in your resume and real stored job vacancies.' },
  { icon: Mic, title: 'Mock Interviews', desc: 'Role-specific technical, HR, and coding prep with voice input and answer evaluation.' },
  { icon: BarChart3, title: 'Job Market Analytics', desc: 'Live hiring trends, top skills, locations, and remote ratios built strictly from synced listings.' },
];

export const LandingPage: React.FC = () => {
  const { dark, toggleTheme } = useTheme();
  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100">
      <header className="max-w-7xl mx-auto px-6 py-5 flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <div className="w-9 h-9 rounded-xl bg-brand-600 text-white flex items-center justify-center">
            <Compass className="w-5 h-5" />
          </div>
          <span className="font-bold text-lg">AI Career Navigator</span>
        </div>
        <div className="flex items-center gap-3">
          <button onClick={toggleTheme} className="btn-secondary py-2 px-3 text-xs">
            {dark ? 'Light' : 'Dark'}
          </button>
          <Link to="/login" className="btn-secondary">Sign In</Link>
          <Link to="/signup" className="btn-primary">Get Started</Link>
        </div>
      </header>

      <section className="max-w-7xl mx-auto px-6 pt-14 pb-20 text-center">
        <span className="badge bg-brand-50 text-brand-700 dark:bg-brand-900/40 dark:text-brand-300 mb-5 px-3 py-1">
          Powered by Real Public Job Feeds & AI Resume Analysis
        </span>
        <h1 className="text-4xl md:text-6xl font-extrabold tracking-tight max-w-4xl mx-auto leading-tight">
          Navigate Your Career with <span className="text-brand-600 dark:text-brand-400">Real Jobs</span> and Smart AI Insights
        </h1>
        <p className="mt-6 text-lg text-slate-600 dark:text-slate-400 max-w-2xl mx-auto">
          Built for students, freshers, and experienced professionals. Analyze your resume, discover live vacancies,
          generate tailored cover letters, practice mock interviews, and track every application in one place.
        </p>
        <div className="mt-8 flex flex-wrap items-center justify-center gap-4">
          <Link to="/signup" className="btn-primary px-6 py-3 text-base">
            Create Free Account <ArrowRight className="w-4 h-4" />
          </Link>
          <Link to="/jobs" className="btn-secondary px-6 py-3 text-base">
            Explore Live Jobs
          </Link>
        </div>

        <div className="mt-10 flex flex-wrap items-center justify-center gap-6 text-xs text-slate-500 dark:text-slate-400">
          {['Zero Fake Job Listings', 'Honest Direct vs External Apply', 'ATS PDF Export', 'Role-Based Admin Panel'].map((item) => (
            <span key={item} className="inline-flex items-center gap-1.5">
              <CheckCircle2 className="w-4 h-4 text-emerald-500" /> {item}
            </span>
          ))}
        </div>
      </section>

      <section className="max-w-7xl mx-auto px-6 pb-20">
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
          {features.map((f) => {
            const Icon = f.icon;
            return (
              <div key={f.title} className="card p-6 hover:border-brand-400 transition">
                <div className="w-11 h-11 rounded-xl bg-brand-50 dark:bg-brand-900/30 text-brand-600 dark:text-brand-400 flex items-center justify-center mb-4">
                  <Icon className="w-5 h-5" />
                </div>
                <h3 className="font-semibold text-base mb-1.5">{f.title}</h3>
                <p className="text-sm text-slate-600 dark:text-slate-400">{f.desc}</p>
              </div>
            );
          })}
        </div>
      </section>

      <section className="max-w-5xl mx-auto px-6 pb-20">
        <div className="card p-8 md:p-10 bg-gradient-to-br from-brand-600 to-indigo-700 text-white border-0 flex flex-col md:flex-row items-center justify-between gap-6">
          <div>
            <h2 className="text-2xl font-bold flex items-center gap-2">
              <ShieldCheck className="w-6 h-6" /> Transparent & Production-Ready
            </h2>
            <p className="text-indigo-100 text-sm mt-2 max-w-xl">
              Every job source reports its real integration status. External applications always send you to the official
              employer page instead of pretending submission happened automatically.
            </p>
          </div>
          <Link to="/signup" className="px-6 py-3 rounded-xl bg-white text-brand-700 font-semibold text-sm hover:bg-indigo-50 transition shrink-0">
            Start Building Now
          </Link>
        </div>
      </section>

      <footer className="border-t border-slate-200 dark:border-slate-800 py-8 text-center text-xs text-slate-500">
        AI Career Navigator — Full-Stack Career Intelligence Platform
      </footer>
    </div>
  );
};
