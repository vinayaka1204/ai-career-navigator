import React, { useState } from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import {
  BarChart3,
  Bell,
  Bookmark,
  Bot,
  Briefcase,
  ClipboardList,
  Compass,
  FileCheck2,
  FileText,
  FileUp,
  LayoutDashboard,
  LogOut,
  Menu,
  Mic,
  Moon,
  Settings,
  ShieldCheck,
  Sparkles,
  Sun,
  Target,
  User,
  Wand2,
  X,
  MessageSquareCode,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';

const navGroups = [
  {
    label: 'Overview',
    items: [
      { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
      { to: '/recommendations', label: 'AI Matches', icon: Sparkles },
      { to: '/jobs', label: 'Job Search', icon: Briefcase },
      { to: '/saved-jobs', label: 'Saved Jobs', icon: Bookmark },
      { to: '/applications', label: 'Applications', icon: ClipboardList },
    ],
  },
  {
    label: 'Resume Studio',
    items: [
      { to: '/resumes/upload', label: 'Upload Resume', icon: FileUp },
      { to: '/resumes/analysis', label: 'Resume Analysis', icon: FileCheck2 },
      { to: '/resumes/improve', label: 'Improve & Compare', icon: Wand2 },
      { to: '/cover-letters', label: 'Cover Letters', icon: FileText },
    ],
  },
  {
    label: 'Career & Prep',
    items: [
      { to: '/career/roadmap', label: 'Career Roadmap', icon: Compass },
      { to: '/career/skill-gap', label: 'Skill Gap', icon: Target },
      { to: '/chatbot', label: 'AI Career Chat', icon: Bot },
      { to: '/interviews', label: 'Interview Prep', icon: MessageSquareCode },
      { to: '/mock-interview', label: 'Mock Interview', icon: Mic },
    ],
  },
  {
    label: 'Insights & Account',
    items: [
      { to: '/analytics', label: 'Job Analytics', icon: BarChart3 },
      { to: '/notifications', label: 'Notifications', icon: Bell },
      { to: '/profile', label: 'Profile', icon: User },
      { to: '/settings', label: 'Settings', icon: Settings },
    ],
  },
];

export const Layout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, logout } = useAuth();
  const { dark, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const sidebarContent = (
    <div className="flex flex-col h-full">
      <Link to="/dashboard" className="flex items-center gap-2.5 px-4 py-5 border-b border-slate-200 dark:border-slate-800">
        <div className="w-9 h-9 rounded-xl bg-brand-600 text-white flex items-center justify-center font-bold">
          <Compass className="w-5 h-5" />
        </div>
        <div>
          <span className="font-bold text-sm block leading-tight">AI Career Navigator</span>
          <span className="text-[11px] text-slate-500 dark:text-slate-400">Real Jobs • AI Resume</span>
        </div>
      </Link>

      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-5">
        {navGroups.map((group) => (
          <div key={group.label}>
            <p className="px-3 mb-1.5 text-[10px] font-semibold uppercase tracking-wider text-slate-400">
              {group.label}
            </p>
            <div className="space-y-0.5">
              {group.items.map((item) => {
                const Icon = item.icon;
                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    onClick={() => setMobileOpen(false)}
                    className={({ isActive }) =>
                      `flex items-center gap-2.5 px-3 py-2 rounded-xl text-sm font-medium transition ${
                        isActive
                          ? 'bg-brand-50 text-brand-700 dark:bg-brand-900/40 dark:text-brand-300'
                          : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'
                      }`
                    }
                  >
                    <Icon className="w-4 h-4 shrink-0" />
                    <span>{item.label}</span>
                  </NavLink>
                );
              })}
            </div>
          </div>
        ))}

        {user?.role === 'admin' && (
          <div>
            <p className="px-3 mb-1.5 text-[10px] font-semibold uppercase tracking-wider text-amber-500">
              Administration
            </p>
            <NavLink
              to="/admin"
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-2.5 px-3 py-2 rounded-xl text-sm font-medium transition ${
                  isActive
                    ? 'bg-amber-50 text-amber-700 dark:bg-amber-900/30 dark:text-amber-300'
                    : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'
                }`
              }
            >
              <ShieldCheck className="w-4 h-4" />
              <span>Admin Dashboard</span>
            </NavLink>
          </div>
        )}
      </nav>

      <div className="p-3 border-t border-slate-200 dark:border-slate-800 space-y-2">
        <div className="px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800/60">
          <p className="text-xs font-semibold truncate">{user?.full_name}</p>
          <p className="text-[11px] text-slate-500 dark:text-slate-400 truncate">{user?.email}</p>
        </div>
        <button onClick={handleLogout} className="w-full btn-secondary justify-start text-red-600 dark:text-red-400">
          <LogOut className="w-4 h-4" />
          Sign Out
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-slate-50 dark:bg-slate-950">
      <aside className="hidden lg:block w-64 shrink-0 border-r border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 sticky top-0 h-screen">
        {sidebarContent}
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="w-64 bg-white dark:bg-slate-900 h-full shadow-xl border-r border-slate-200 dark:border-slate-800">
            {sidebarContent}
          </div>
          <div className="flex-1 bg-black/40" onClick={() => setMobileOpen(false)} />
        </div>
      )}

      <div className="flex-1 min-w-0 flex flex-col">
        <header className="sticky top-0 z-30 h-14 bg-white/80 dark:bg-slate-900/80 backdrop-blur border-b border-slate-200 dark:border-slate-800 px-4 lg:px-8 flex items-center justify-between">
          <button
            onClick={() => setMobileOpen(!mobileOpen)}
            className="lg:hidden p-2 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800"
            aria-label="Toggle Menu"
          >
            {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
          <div className="hidden lg:block text-xs text-slate-500 dark:text-slate-400">
            Profile Mode: <span className="capitalize font-medium text-slate-700 dark:text-slate-200">{user?.profile_type}</span>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={toggleTheme}
              className="p-2 rounded-xl hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-600 dark:text-slate-300"
              aria-label="Toggle theme"
            >
              {dark ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
            </button>
            <Link to="/notifications" className="p-2 rounded-xl hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-600 dark:text-slate-300">
              <Bell className="w-4 h-4" />
            </Link>
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-8 max-w-7xl w-full mx-auto">{children}</main>
      </div>
    </div>
  );
};
