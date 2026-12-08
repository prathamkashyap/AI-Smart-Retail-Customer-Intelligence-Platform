import React from 'react';
import type { LucideIcon } from 'lucide-react';

export interface StatCardProps {
  title: string;
  value: string | number;
  change?: string;
  icon?: LucideIcon;
  color?: 'indigo' | 'emerald' | 'amber' | 'rose' | 'sky';
}

const colorMap: Record<NonNullable<StatCardProps['color']>, string> = {
  indigo: 'from-indigo-500/20 to-indigo-600/5 text-indigo-400 border-indigo-500/20',
  emerald: 'from-emerald-500/20 to-emerald-600/5 text-emerald-400 border-emerald-500/20',
  amber: 'from-amber-500/20 to-amber-600/5 text-amber-400 border-amber-500/20',
  rose: 'from-rose-500/20 to-rose-600/5 text-rose-400 border-rose-500/20',
  sky: 'from-sky-500/20 to-sky-600/5 text-sky-400 border-sky-500/20',
};

const iconBgMap: Record<NonNullable<StatCardProps['color']>, string> = {
  indigo: 'bg-indigo-500/10 text-indigo-400',
  emerald: 'bg-emerald-500/10 text-emerald-400',
  amber: 'bg-amber-500/10 text-amber-400',
  rose: 'bg-rose-500/10 text-rose-400',
  sky: 'bg-sky-500/10 text-sky-400',
};

const StatCard: React.FC<StatCardProps> = ({ title, value, change, icon: Icon, color = 'indigo' }) => {
  return (
    <div
      className={`p-5 rounded-2xl glass-panel bg-gradient-to-b ${colorMap[color]} transition-all duration-300 flex flex-col justify-between gap-3`}
    >
      <div className="flex items-center justify-between gap-2">
        <span className="text-[11px] font-semibold text-[var(--text-secondary)] uppercase tracking-wider leading-tight">
          {title}
        </span>
        {Icon && (
          <div className={`p-2 rounded-xl shrink-0 ${iconBgMap[color]}`}>
            <Icon className="w-4 h-4" />
          </div>
        )}
      </div>

      <div className="space-y-2">
        <h3 className="text-2xl lg:text-3xl font-extrabold text-[var(--text-primary)] tracking-tight whitespace-nowrap">
          {value}
        </h3>
        {change && (
          <span className="inline-block text-[11px] font-mono px-2.5 py-1 rounded-lg bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 leading-snug">
            {change}
          </span>
        )}
      </div>
    </div>
  );
};

export default StatCard;
