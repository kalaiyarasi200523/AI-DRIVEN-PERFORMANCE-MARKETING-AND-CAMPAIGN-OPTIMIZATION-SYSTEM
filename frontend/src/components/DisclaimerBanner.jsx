import React from 'react';
import { Info } from 'lucide-react';

export default function DisclaimerBanner({ title = 'Transparency & Model Uncertainty Notice', text }) {
  return (
    <div className="rounded-xl border border-indigo-200/80 bg-indigo-50/70 px-4 py-3 flex items-start gap-3 text-xs text-indigo-950">
      <Info className="w-4 h-4 text-indigo-600 shrink-0 mt-0.5" />
      <div>
        <span className="font-semibold">{title}: </span>
        <span className="text-indigo-900/90">{text}</span>
      </div>
    </div>
  );
}
