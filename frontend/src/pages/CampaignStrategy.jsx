import React from 'react';
import { AlertOctagon, ArrowRightLeft, Compass, ShieldCheck } from 'lucide-react';
import DisclaimerBanner from '../components/DisclaimerBanner';
import StatusBadge from '../components/StatusBadge';
import { ErrorBanner, LoadingState } from '../components/States';
import { useApi } from '../hooks/useApi';
import { api } from '../services/api';
import { formatCurrency, formatPercent, formatRoas } from '../utils/formatters';

export default function CampaignStrategy() {
  const { data, loading, error, refetch } = useApi(
    () => api.getStrategy(90),
    []
  );

  if (loading && !data) return <LoadingState message="Synthesizing revised campaign strategy..." />;
  if (error) return <ErrorBanner message={error} onRetry={refetch} />;

  const summary = data.executive_summary;

  return (
    <div className="space-y-6">
      <DisclaimerBanner
        title="Observed Metrics vs. Predicted Strategy Notice"
        text={data.disclaimer}
      />

      {/* Executive Summary Banner */}
      <div className="navy-glass text-white rounded-2xl p-6 shadow-md grid grid-cols-1 md:grid-cols-4 gap-4">
        <div>
          <p className="text-xs text-indigo-200 uppercase font-semibold">Top Performer</p>
          <p className="text-base font-bold mt-1">{summary.top_campaign}</p>
        </div>
        <div>
          <p className="text-xs text-rose-200 uppercase font-semibold">
            Underperforming Flagged
          </p>
          <p className="text-base font-bold mt-1 text-rose-300">
            {summary.underperforming_campaigns.join(', ') || 'None'}
          </p>
        </div>
        <div>
          <p className="text-xs text-indigo-200 uppercase font-semibold">
            Portfolio Budget Pool
          </p>
          <p className="text-base font-bold mt-1">
            {formatCurrency(summary.current_total_budget)}
          </p>
        </div>
        <div>
          <p className="text-xs text-indigo-200 uppercase font-semibold">
            Projected Portfolio ROAS Band
          </p>
          <p className="text-base font-bold mt-1 text-emerald-300">
            {summary.projected_portfolio_roas_range.low}x –{' '}
            {summary.projected_portfolio_roas_range.high}x (Uncertain)
          </p>
        </div>
      </div>

      {/* Decline Root Cause Diagnostics */}
      {data.decline_root_causes.length > 0 && (
        <div className="card-surface p-5 border-l-4 border-l-rose-500 space-y-3">
          <div className="flex items-center gap-2">
            <AlertOctagon className="w-5 h-5 text-rose-600" />
            <h3 className="text-sm font-bold text-slate-900">
              Detected Root Causes of Performance Decline
            </h3>
          </div>
          {data.decline_root_causes.map((rc) => (
            <div key={rc.campaign_id} className="p-4 rounded-xl bg-rose-50/60 border border-rose-200 space-y-2">
              <p className="text-xs font-bold text-rose-950">
                {rc.campaign_name} ({rc.platform} · {rc.audience})
              </p>
              <ul className="space-y-1 text-xs text-rose-900">
                {rc.causes.map((cause, idx) => (
                  <li key={idx}>• {cause}</li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      )}

      {/* Per-Campaign Current vs Revised Strategy */}
      <div className="space-y-4">
        <div className="flex items-center gap-2">
          <Compass className="w-5 h-5 text-indigo-600" />
          <h3 className="text-base font-bold text-slate-900">
            Current vs. Revised Campaign Strategies
          </h3>
        </div>

        <div className="space-y-5">
          {data.campaign_strategies.map((st) => (
            <div key={st.campaign_id} className="card-surface p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-100">
                <div>
                  <h4 className="text-base font-bold text-slate-900">
                    {st.campaign_name}
                  </h4>
                  <p className="text-xs text-slate-500">
                    {st.platform} · {st.current_strategy.audience} · {st.current_strategy.focus}
                  </p>
                </div>
                <StatusBadge label={st.segment} />
              </div>

              {/* Explicit Observed vs Predicted Split */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-2.5">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold text-slate-800 flex items-center gap-1.5">
                      <ShieldCheck className="w-4 h-4 text-slate-600" />
                      Observed Historical Metrics
                    </span>
                    <StatusBadge label={st.observed_metrics.data_type} />
                  </div>
                  <div className="grid grid-cols-3 gap-2 text-xs">
                    <div>
                      <p className="text-slate-500">Current Budget</p>
                      <p className="font-bold">{formatCurrency(st.observed_metrics.budget)}</p>
                    </div>
                    <div>
                      <p className="text-slate-500">Observed ROAS</p>
                      <p className="font-bold">{formatRoas(st.observed_metrics.roas)}</p>
                    </div>
                    <div>
                      <p className="text-slate-500">Recent ROAS</p>
                      <p className="font-bold">{formatRoas(st.observed_metrics.recent_roas)}</p>
                    </div>
                    <div>
                      <p className="text-slate-500">Avg CTR</p>
                      <p className="font-bold">{formatPercent(st.observed_metrics.ctr)}</p>
                    </div>
                    <div>
                      <p className="text-slate-500">Avg CPA</p>
                      <p className="font-bold">{formatCurrency(st.observed_metrics.cpa)}</p>
                    </div>
                    <div>
                      <p className="text-slate-500">Conversions</p>
                      <p className="font-bold">{st.observed_metrics.conversions}</p>
                    </div>
                  </div>
                </div>

                <div className="p-4 rounded-xl bg-indigo-50/70 border border-indigo-200 space-y-2.5">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold text-indigo-950 flex items-center gap-1.5">
                      <ArrowRightLeft className="w-4 h-4 text-indigo-600" />
                      Predicted &amp; Recommended Outcomes
                    </span>
                    <StatusBadge label={st.predicted_and_recommended.data_type} />
                  </div>
                  <div className="grid grid-cols-3 gap-2 text-xs">
                    <div>
                      <p className="text-indigo-700">Recommended Budget</p>
                      <p className="font-bold text-indigo-950">
                        {formatCurrency(st.predicted_and_recommended.recommended_budget)}
                      </p>
                    </div>
                    <div>
                      <p className="text-indigo-700">ML Conv. Prob.</p>
                      <p className="font-bold text-indigo-950">
                        {st.predicted_and_recommended.ml_conversion_probability_pct}%
                      </p>
                    </div>
                    <div>
                      <p className="text-indigo-700">Uncertainty Band</p>
                      <p className="font-bold text-indigo-950">
                        ±{st.predicted_and_recommended.uncertainty_pct}%
                      </p>
                    </div>
                  </div>
                  <p className="text-[11px] text-indigo-900">
                    {st.predicted_and_recommended.expected_impact}
                  </p>
                </div>
              </div>

              {/* Current vs Revised Strategy Comparison */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                <div className="p-3.5 rounded-xl border border-slate-200 bg-white space-y-1">
                  <p className="font-bold text-slate-700 uppercase text-[11px]">
                    Current Strategy
                  </p>
                  <p><b>Audience:</b> {st.current_strategy.audience}</p>
                  <p><b>Budget:</b> {st.current_strategy.budget}</p>
                  <p><b>Health Status:</b> {st.current_strategy.status}</p>
                </div>
                <div className="p-3.5 rounded-xl border border-emerald-200 bg-emerald-50/40 space-y-1">
                  <p className="font-bold text-emerald-800 uppercase text-[11px]">
                    Revised AI Strategy
                  </p>
                  <p><b>Audience:</b> {st.revised_strategy.audience_adjustment}</p>
                  <p><b>Creative:</b> {st.revised_strategy.creative_adjustment}</p>
                  <p><b>Budget &amp; Bidding:</b> {st.revised_strategy.budget_and_bidding}</p>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
