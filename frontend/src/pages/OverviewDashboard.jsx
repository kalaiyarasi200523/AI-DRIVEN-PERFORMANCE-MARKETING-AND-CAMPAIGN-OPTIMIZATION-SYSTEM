import React, { useState } from 'react';
import {
  AlertTriangle,
  ArrowRight,
  Award,
  DollarSign,
  Eye,
  Lightbulb,
  MousePointerClick,
  Percent,
  ShoppingCart,
  TrendingDown,
  TrendingUp,
} from 'lucide-react';
import DateRangeBar from '../components/DateRangeBar';
import KpiCard from '../components/KpiCard';
import StatusBadge from '../components/StatusBadge';
import DisclaimerBanner from '../components/DisclaimerBanner';
import { ErrorBanner, LoadingState } from '../components/States';
import PerformanceTrendChart from '../charts/PerformanceTrendChart';
import ConversionTrendChart from '../charts/ConversionTrendChart';
import RoasComparisonChart from '../charts/RoasComparisonChart';
import BudgetDistributionChart from '../charts/BudgetDistributionChart';
import PlatformComparisonChart from '../charts/PlatformComparisonChart';
import { useApi } from '../hooks/useApi';
import { api } from '../services/api';
import {
  buildDateQueryParams,
  formatCompactNumber,
  formatCurrency,
  formatPercent,
  formatRoas,
} from '../utils/formatters';

export default function OverviewDashboard({ onNavigate }) {
  const [filter, setFilter] = useState({
    mode: 'preset',
    days: 90,
    startDate: '',
    endDate: '',
    platform: 'All',
  });

  const query = buildDateQueryParams(filter);
  const { data, loading, error, refetch } = useApi(async () => {
    const [overview, segmentation, anomalies, recommendations] = await Promise.all([
      api.getOverview(query),
      api.getSegmentation(query),
      api.getAnomalies(query),
      api.getRecommendations(query),
    ]);
    return { overview, segmentation, anomalies, recommendations };
  }, [query]);

  if (loading && !data) return <LoadingState />;
  if (error) return <ErrorBanner message={error} onRetry={refetch} />;

  const kpis = data.overview.kpis;
  const campaigns = data.segmentation.campaigns || [];
  const sortedByRoas = [...campaigns].sort((a, b) => b.overall_roas - a.overall_roas);
  const topCampaign = sortedByRoas[0];
  const underCampaign =
    campaigns.find((c) => c.segment === 'Underperforming') ||
    sortedByRoas[sortedByRoas.length - 1];
  const recentAnomalies = (data.anomalies.alerts || []).slice(0, 4);
  const topRecommendations = (data.recommendations.recommendations || []).slice(0, 3);

  return (
    <div className="space-y-6">
      <DateRangeBar filter={filter} onChange={setFilter} />

      <DisclaimerBanner
        title="Observed vs AI Guidance"
        text="KPIs below reflect observed database totals. Anomaly alerts and AI recommendations are analytical decision aids and do not guarantee conversions or revenue."
      />

      {/* 6 Required Dashboard KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-4">
        <KpiCard
          title="Total Ad Spend"
          value={formatCurrency(kpis.total_ad_spend)}
          subtitle={`Across ${kpis.total_campaigns} active campaigns`}
          badge={`Budget: ${formatCurrency(kpis.total_budget)}`}
          icon={DollarSign}
          accent="blue"
        />
        <KpiCard
          title="Total Impressions"
          value={formatCompactNumber(kpis.total_impressions)}
          subtitle={`Avg CPM: ${formatCurrency(kpis.avg_cpm)}`}
          icon={Eye}
          accent="indigo"
        />
        <KpiCard
          title="Total Clicks"
          value={formatCompactNumber(kpis.total_clicks)}
          subtitle={`Avg CPC: ${formatCurrency(kpis.avg_cpc)}`}
          icon={MousePointerClick}
          accent="purple"
        />
        <KpiCard
          title="Total Conversions"
          value={kpis.total_conversions.toLocaleString('en-IN')}
          subtitle={`Avg CPA: ${formatCurrency(kpis.avg_cpa)}`}
          icon={ShoppingCart}
          accent="emerald"
        />
        <KpiCard
          title="Average CTR"
          value={formatPercent(kpis.avg_ctr)}
          subtitle="Clicks / Impressions × 100"
          icon={Percent}
          accent="amber"
        />
        <KpiCard
          title="Overall ROAS"
          value={formatRoas(kpis.overall_roas)}
          subtitle={`Revenue: ${formatCurrency(kpis.total_revenue)}`}
          icon={TrendingUp}
          accent="indigo"
        />
      </div>

      {/* Primary Charts Grid */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <PerformanceTrendChart data={data.overview.daily_trends} />
        <ConversionTrendChart data={data.overview.daily_trends} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <RoasComparisonChart campaigns={campaigns} />
        <BudgetDistributionChart campaigns={campaigns} />
        <PlatformComparisonChart platforms={data.overview.platform_comparison} />
      </div>

      {/* Top & Underperforming Highlights + Campaign Health Overview */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {topCampaign && (
          <div className="card-surface p-5 border-l-4 border-l-emerald-500">
            <div className="flex items-center justify-between mb-3">
              <span className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-emerald-700">
                <Award className="w-4 h-4" /> Top Performing Campaign
              </span>
              <StatusBadge label={topCampaign.segment} />
            </div>
            <h4 className="text-base font-bold text-slate-900">
              {topCampaign.campaign_name}
            </h4>
            <p className="text-xs text-slate-500 mt-0.5">
              {topCampaign.platform} · {topCampaign.audience}
            </p>
            <div className="grid grid-cols-3 gap-2 mt-4 pt-3 border-t border-slate-100 text-xs">
              <div>
                <p className="text-slate-500">ROAS</p>
                <p className="font-bold text-emerald-700 text-sm">
                  {formatRoas(topCampaign.overall_roas)}
                </p>
              </div>
              <div>
                <p className="text-slate-500">CTR</p>
                <p className="font-bold text-slate-900 text-sm">
                  {formatPercent(topCampaign.avg_ctr)}
                </p>
              </div>
              <div>
                <p className="text-slate-500">Conversions</p>
                <p className="font-bold text-slate-900 text-sm">
                  {topCampaign.total_conversions}
                </p>
              </div>
            </div>
          </div>
        )}

        {underCampaign && (
          <div className="card-surface p-5 border-l-4 border-l-rose-500">
            <div className="flex items-center justify-between mb-3">
              <span className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-rose-700">
                <TrendingDown className="w-4 h-4" /> Underperforming Campaign
              </span>
              <StatusBadge label={underCampaign.segment} />
            </div>
            <h4 className="text-base font-bold text-slate-900">
              {underCampaign.campaign_name}
            </h4>
            <p className="text-xs text-slate-500 mt-0.5">
              {underCampaign.platform} · {underCampaign.audience}
            </p>
            <div className="grid grid-cols-3 gap-2 mt-4 pt-3 border-t border-slate-100 text-xs">
              <div>
                <p className="text-slate-500">Recent ROAS</p>
                <p className="font-bold text-rose-700 text-sm">
                  {formatRoas(underCampaign.recent_roas)}
                </p>
              </div>
              <div>
                <p className="text-slate-500">Conv. Trend</p>
                <p className="font-bold text-rose-700 text-sm">
                  {underCampaign.conversion_trend_pct > 0 ? '+' : ''}
                  {underCampaign.conversion_trend_pct}%
                </p>
              </div>
              <div>
                <p className="text-slate-500">Avg CPA</p>
                <p className="font-bold text-slate-900 text-sm">
                  {formatCurrency(underCampaign.avg_cpa)}
                </p>
              </div>
            </div>
          </div>
        )}

        {/* Campaign Health Overview */}
        <div className="card-surface p-5">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-bold text-slate-900">
              Campaign Health Overview
            </h3>
            <button
              type="button"
              onClick={() => onNavigate('strategy')}
              className="text-xs font-semibold text-indigo-600 hover:text-indigo-800 inline-flex items-center gap-1"
            >
              View Strategy <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>
          <div className="space-y-3">
            {campaigns.map((c) => (
              <div key={c.campaign_id} className="space-y-1">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-semibold text-slate-800 truncate pr-2">
                    {c.campaign_name}
                  </span>
                  <span className="font-bold text-slate-700">
                    {c.health_score}/100
                  </span>
                </div>
                <div className="h-2 rounded-full bg-slate-100 overflow-hidden">
                  <div
                    className={`h-full rounded-full ${
                      c.segment === 'High Performing'
                        ? 'bg-emerald-500'
                        : c.segment === 'Underperforming'
                        ? 'bg-rose-500'
                        : 'bg-amber-500'
                    }`}
                    style={{ width: `${c.health_score}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Recent Anomalies + AI Recommendations */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card-surface p-5">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-rose-500" />
              Recent Anomalies
            </h3>
            <button
              type="button"
              onClick={() => onNavigate('anomalies')}
              className="text-xs font-semibold text-indigo-600 hover:text-indigo-800"
            >
              View All ({data.anomalies.anomalies_detected})
            </button>
          </div>
          <div className="space-y-2.5">
            {recentAnomalies.length === 0 ? (
              <p className="text-xs text-slate-500">No anomalies flagged in this range.</p>
            ) : (
              recentAnomalies.map((a, idx) => (
                <div
                  key={idx}
                  className="p-3 rounded-xl bg-slate-50 border border-slate-200/70 flex items-center justify-between gap-3"
                >
                  <div className="min-w-0">
                    <p className="text-xs font-bold text-slate-900 truncate">
                      {a.campaign_name} · {a.metric_affected}
                    </p>
                    <p className="text-[11px] text-slate-500">
                      {a.date} · Prev {a.previous_performance} → Curr {a.current_performance} (
                      {a.percentage_change > 0 ? '+' : ''}
                      {a.percentage_change}%)
                    </p>
                  </div>
                  <StatusBadge label={a.severity} />
                </div>
              ))
            )}
          </div>
        </div>

        <div className="card-surface p-5">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <Lightbulb className="w-4 h-4 text-indigo-600" />
              AI Recommendations
            </h3>
            <button
              type="button"
              onClick={() => onNavigate('recommendations')}
              className="text-xs font-semibold text-indigo-600 hover:text-indigo-800"
            >
              View All ({data.recommendations.total_count})
            </button>
          </div>
          <div className="space-y-2.5">
            {topRecommendations.map((r) => (
              <div
                key={r.id}
                className="p-3 rounded-xl bg-slate-50 border border-slate-200/70"
              >
                <div className="flex items-center justify-between gap-2 mb-1">
                  <span className="text-xs font-bold text-slate-900">
                    {r.campaign_name} — {r.category}
                  </span>
                  <StatusBadge label={r.priority} />
                </div>
                <p className="text-xs text-slate-600 line-clamp-2">
                  {r.recommended_action}
                </p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
