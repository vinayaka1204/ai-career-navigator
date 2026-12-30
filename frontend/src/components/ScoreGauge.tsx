import React from 'react';

export const ScoreGauge: React.FC<{ score: number; label: string; size?: number }> = ({ score, label, size = 110 }) => {
  const clamped = Math.max(0, Math.min(100, score));
  const stroke = 10;
  const radius = (size - stroke) / 2;
  const circ = 2 * Math.PI * radius;
  const offset = circ - (clamped / 100) * circ;
  const color = clamped >= 75 ? '#10b981' : clamped >= 50 ? '#f59e0b' : '#ef4444';

  return (
    <div className="flex flex-col items-center">
      <svg width={size} height={size} className="-rotate-90">
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="currentColor"
          className="text-slate-200 dark:text-slate-800"
          strokeWidth={stroke}
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth={stroke}
          strokeDasharray={circ}
          strokeDashoffset={offset}
          strokeLinecap="round"
        />
      </svg>
      <div className="-mt-[74px] mb-10 text-center">
        <span className="text-2xl font-bold">{clamped}</span>
        <span className="text-xs text-slate-400 block">/100</span>
      </div>
      <p className="text-xs font-medium text-slate-600 dark:text-slate-300 mt-1">{label}</p>
    </div>
  );
};
