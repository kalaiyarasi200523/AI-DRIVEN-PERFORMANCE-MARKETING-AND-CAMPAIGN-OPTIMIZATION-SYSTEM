import React from 'react';
import { AlertTriangle, Loader2 } from 'lucide-react';

export function LoadingState({ message = 'Loading analytics from backend...' }) {
  return (
    <div className="card-surface p-10 flex flex-col items-center justify-center text-center gap-3">
      <Loader2 className="w-8 h-8 text-indigo-600 animate-spin" />
      <p className="text-sm font-medium text-slate-600">{message}</p>
    </div>
  );
}

export function ErrorBanner({ message, onRetry }) {
  return (
    <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 flex items-center justify-between gap-4">
      <div className="flex items-center gap-3 text-rose-800">
        <AlertTriangle className="w-5 h-5 shrink-0" />
        <p className="text-sm font-medium">{message}</p>
      </div>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="px-3 py-1.5 rounded-lg bg-rose-600 text-white text-xs font-semibold hover:bg-rose-700"
        >
          Retry
        </button>
      )}
    </div>
  );
}
