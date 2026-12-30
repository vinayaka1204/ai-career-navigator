import React from 'react';
import { Loader2 } from 'lucide-react';

export const LoadingSpinner: React.FC<{ label?: string }> = ({ label = 'Loading...' }) => (
  <div className="flex flex-col items-center justify-center py-16 text-slate-500 dark:text-slate-400">
    <Loader2 className="w-8 h-8 animate-spin text-brand-600 mb-3" />
    <p className="text-sm">{label}</p>
  </div>
);
