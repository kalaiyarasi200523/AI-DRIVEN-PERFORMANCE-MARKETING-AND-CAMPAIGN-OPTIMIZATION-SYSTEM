import React from 'react';
import { Calendar, Filter } from 'lucide-react';

const PRESETS = [
  { label: 'Last 7 Days', days: 7 },
  { label: 'Last 30 Days', days: 30 },
  { label: 'Last 90 Days', days: 90 },
];

export default function DateRangeBar({ filter, onChange, showPlatform = true }) {
  return (
    <div className="card-surface p-3.5 flex flex-wrap items-center justify-between gap-3">
      <div className="flex flex-wrap items-center gap-2">
        <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-600 mr-1">
          <Calendar className="w-4 h-4 text-indigo-600" />
          Date Window:
        </span>
        {PRESETS.map((p) => {
          const active = filter.mode === 'preset' && filter.days === p.days;
          return (
            <button
              key={p.days}
              type="button"
              onClick={() =>
                onChange({ ...filter, mode: 'preset', days: p.days })
              }
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition ${
                active
                  ? 'bg-indigo-600 text-white shadow-sm'
                  : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
              }`}
            >
              {p.label}
            </button>
          );
        })}
        <button
          type="button"
          onClick={() => onChange({ ...filter, mode: 'custom' })}
          className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition ${
            filter.mode === 'custom'
              ? 'bg-purple-600 text-white shadow-sm'
              : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
          }`}
        >
          Custom Range
        </button>

        {filter.mode === 'custom' && (
          <div className="flex items-center gap-2 ml-1">
            <input
              type="date"
              value={filter.startDate}
              onChange={(e) =>
                onChange({ ...filter, startDate: e.target.value })
              }
              className="px-2.5 py-1 text-xs rounded-lg border border-slate-300 bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
            <span className="text-xs text-slate-400">to</span>
            <input
              type="date"
              value={filter.endDate}
              onChange={(e) =>
                onChange({ ...filter, endDate: e.target.value })
              }
              className="px-2.5 py-1 text-xs rounded-lg border border-slate-300 bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>
        )}
      </div>

      {showPlatform && (
        <div className="flex items-center gap-2">
          <Filter className="w-4 h-4 text-slate-500" />
          <select
            value={filter.platform}
            onChange={(e) =>
              onChange({ ...filter, platform: e.target.value })
            }
            className="px-3 py-1.5 text-xs font-medium rounded-lg border border-slate-200 bg-white text-slate-700 focus:outline-none focus:ring-2 focus:ring-indigo-500"
          >
            <option value="All">All Platforms</option>
            <option value="Google Ads">Google Ads</option>
            <option value="Meta Ads">Meta Ads</option>
          </select>
        </div>
      )}
    </div>
  );
}
