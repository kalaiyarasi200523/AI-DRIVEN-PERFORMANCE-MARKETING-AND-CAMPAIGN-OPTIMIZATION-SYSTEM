import React, { useState } from 'react';
import { Lightbulb } from 'lucide-react';
import DisclaimerBanner from '../components/DisclaimerBanner';
import StatusBadge from '../components/StatusBadge';
import { ErrorBanner, LoadingState } from '../components/States';
import { useApi } from '../hooks/useApi';
import { api } from '../services/api';

export default function AiRecommendations() {
  const { data, loading, error, refetch } = useApi(
    () => api.getRecommendations('days=90'),
    []
  );
  const [selectedCampaign, setSelectedCampaign] = useState('All');

  if (loading && !data) return <LoadingState message="Generating AI campaign recommendations..." />;
  if (error) return <ErrorBanner message={error} onRetry={refetch} />;

  const recs = data.recommendations || [];
  const campaignNames = ['All', ...new Set(recs.map((r) => r.campaign_name))];
  const filtered =
    selectedCampaign === 'All'
      ? recs
      : recs.filter((r) => r.campaign_name === selectedCampaign);

  return (
    <div className="space-y-6">
      <DisclaimerBanner
        title="Recommendation Non-Guarantee Policy"
        text={data.disclaimer}
      />

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <Lightbulb className="w-5 h-5 text-indigo-600" />
          <h3 className="text-base font-bold text-slate-900">
            Actionable Campaign Recommendations ({filtered.length})
          </h3>
        </div>
        <select
          value={selectedCampaign}
          onChange={(e) => setSelectedCampaign(e.target.value)}
          className="px-3 py-2 text-xs font-semibold rounded-xl border border-slate-200 bg-white"
        >
          {campaignNames.map((name) => (
            <option key={name} value={name}>
              {name === 'All' ? 'All Campaigns' : name}
            </option>
          ))}
        </select>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {filtered.map((rec) => (
          <div key={rec.id} className="card-surface p-5 space-y-3.5">
            <div className="flex items-start justify-between gap-3">
              <div>
                <span className="text-[11px] font-bold uppercase tracking-wider text-indigo-600">
                  {rec.category} · {rec.platform}
                </span>
                <h4 className="text-sm font-bold text-slate-900 mt-0.5">
                  {rec.campaign_name}
                </h4>
              </div>
              <StatusBadge label={rec.priority} />
            </div>

            <div className="space-y-2 text-xs">
              <div className="p-3 rounded-xl bg-rose-50/70 border border-rose-200/70">
                <p className="font-bold text-rose-900">1. Identified Problem</p>
                <p className="text-rose-900/90 mt-0.5">{rec.identified_problem}</p>
              </div>

              <div className="p-3 rounded-xl bg-slate-50 border border-slate-200/80">
                <p className="font-bold text-slate-800 mb-1.5">2. Supporting Observed Metrics</p>
                <div className="flex flex-wrap gap-2">
                  {Object.entries(rec.supporting_metrics).map(([k, v]) => (
                    <span
                      key={k}
                      className="px-2 py-1 rounded-lg bg-white border border-slate-200 text-[11px] text-slate-700"
                    >
                      <span className="capitalize">{k.replace(/_/g, ' ')}:</span>{' '}
                      <b>{String(v)}</b>
                    </span>
                  ))}
                </div>
              </div>

              <div className="p-3 rounded-xl bg-indigo-50/70 border border-indigo-200/80">
                <p className="font-bold text-indigo-950">3. Recommended Action</p>
                <p className="text-indigo-900 mt-0.5">{rec.recommended_action}</p>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                <div className="p-3 rounded-xl bg-emerald-50/60 border border-emerald-200/70">
                  <p className="font-bold text-emerald-900">4. Expected Impact</p>
                  <p className="text-emerald-900/90 mt-0.5">{rec.expected_impact}</p>
                </div>
                <div className="p-3 rounded-xl bg-amber-50/60 border border-amber-200/70">
                  <p className="font-bold text-amber-900">5. Confidence &amp; Uncertainty</p>
                  <p className="text-amber-900/90 mt-0.5">{rec.confidence_level}</p>
                </div>
              </div>

              <p className="text-slate-600 pt-1">
                <b className="text-slate-800">Explanation:</b> {rec.explanation}
              </p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
