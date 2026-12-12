import React from 'react';

const STYLE_MAP = {
  'High Performing': 'bg-emerald-50 text-emerald-700 border-emerald-200',
  'Moderate Performing': 'bg-amber-50 text-amber-700 border-amber-200',
  Underperforming: 'bg-rose-50 text-rose-700 border-rose-200',
  Critical: 'bg-rose-100 text-rose-800 border-rose-300',
  High: 'bg-amber-100 text-amber-800 border-amber-300',
  Medium: 'bg-blue-50 text-blue-700 border-blue-200',
  'Google Ads': 'bg-blue-50 text-blue-700 border-blue-200',
  'Meta Ads': 'bg-purple-50 text-purple-700 border-purple-200',
  'Observed (Historical)': 'bg-slate-100 text-slate-700 border-slate-300',
  'Predicted / Recommended (Uncertain)': 'bg-indigo-50 text-indigo-700 border-indigo-200',
};

export default function StatusBadge({ label, className = '' }) {
  const style =
    STYLE_MAP[label] || 'bg-slate-100 text-slate-700 border-slate-200';
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border ${style} ${className}`}
    >
      {label}
    </span>
  );
}
