import React, { useState } from 'react';
import DateRangeBar from '../components/DateRangeBar';
import KpiCard from '../components/KpiCard';
import StatusBadge from '../components/StatusBadge';
import { ErrorBanner, LoadingState } from '../components/States';
import PerformanceTrendChart from '../charts/PerformanceTrendChart';
import RoasComparisonChart from '../charts/RoasComparisonChart';
import { useApi } from '../hooks/useApi';
import { api } from '../services/api';
import {
  buildDateQueryParams,
  formatCompactNumber,
  formatCurrency,
  formatPercent,
  formatRoas,
} from '../utils/formatters';

export default function CampaignAnalytics() {
  const [filter, setFilter] = useState({
    mode: 'preset',
    days: 90,
    startDate: '',
    endDate: '',
    platform: 'All',
  });

  const query = buildDateQueryParams(filter);
  const { data, loading, error, refetch } = useApi(async () => {
    const [overview, segmentation] = await Promise.all([
      api.getOverview(query),
      api.getSegmentation(query),
    ]);
    return { overview, segmentation };
  }, [query]);

  if (loading && !data) return <LoadingState />;
  if (error) return <ErrorBanner message={error} onRetry={refetch} />;

  const kpis = data.overview.kpis;
  const campaigns = data.segmentation.campaigns || [];
  const summary = data.segmentation.summary || {};

  return (
    <div className="space-y-6">
      <DateRangeBar filter={filter} onChange={setFilter} />

      {/* Complete 10-metric portfolio grid */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3.5">
        <KpiCard title="Total Campaigns" value={kpis.total_campaigns} accent="indigo" />
        <KpiCard title="Total Ad Spend" value={formatCurrency(kpis.total_ad_spend)} accent="blue" />
        <KpiCard title="Total Impressions" value={formatCompactNumber(kpis.total_impressions)} accent="purple" />
        <KpiCard title="Total Clicks" value={formatCompactNumber(kpis.total_clicks)} accent="indigo" />
        <KpiCard title="Total Conversions" value={kpis.total_conversions} accent="emerald" />
        <KpiCard title="Average CTR" value={formatPercent(kpis.avg_ctr)} accent="amber" />
        <KpiCard title="Average CPC" value={formatCurrency(kpis.avg_cpc)} accent="blue" />
        <KpiCard title="Average CPM" value={formatCurrency(kpis.avg_cpm)} accent="purple" />
        <KpiCard title="Average CPA" value={formatCurrency(kpis.avg_cpa)} accent="rose" />
        <KpiCard title="Overall ROAS" value={formatRoas(kpis.overall_roas)} accent="emerald" />
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <PerformanceTrendChart data={data.overview.daily_trends} />
        <RoasComparisonChart campaigns={campaigns} />
      </div>

      {/* Campaign Comparison Table */}
      <div className="card-surface overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
          <h3 className="text-sm font-bold text-slate-900">
            Campaign Performance Comparison Table
          </h3>
          <span className="text-xs text-slate-500">
            {data.overview.date_range.start} to {data.overview.date_range.end}
          </span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-600 uppercase text-[11px]">
              <tr>
                <th className="px-4 py-3">Campaign</th>
                <th className="px-4 py-3">Impressions</th>
                <th className="px-4 py-3">Clicks</th>
                <th className="px-4 py-3">CTR</th>
                <th className="px-4 py-3">CPC</th>
                <th className="px-4 py-3">CPM</th>
                <th className="px-4 py-3">Conv.</th>
                <th className="px-4 py-3">CPA</th>
                <th className="px-4 py-3">ROAS</th>
                <th className="px-4 py-3">Trend</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {campaigns.map((c) => (
                <tr key={c.campaign_id} className="hover:bg-slate-50/70">
                  <td className="px-4 py-3 font-semibold text-slate-900">
                    {c.campaign_name}
                    <div className="text-[11px] font-normal text-slate-500">
                      {c.platform} · {c.audience}
                    </div>
                  </td>
                  <td className="px-4 py-3">{c.total_impressions.toLocaleString('en-IN')}</td>
                  <td className="px-4 py-3">{c.total_clicks.toLocaleString('en-IN')}</td>
                  <td className="px-4 py-3 font-medium">{formatPercent(c.avg_ctr)}</td>
                  <td className="px-4 py-3">{formatCurrency(c.avg_cpc)}</td>
                  <td className="px-4 py-3">{formatCurrency(c.avg_cpm)}</td>
                  <td className="px-4 py-3 font-semibold">{c.total_conversions}</td>
                  <td className="px-4 py-3">{formatCurrency(c.avg_cpa)}</td>
                  <td className="px-4 py-3 font-bold text-slate-900">
                    {formatRoas(c.overall_roas)}
                  </td>
                  <td className="px-4 py-3">
                    <span
                      className={`font-semibold ${
                        c.conversion_trend_pct >= 0
                          ? 'text-emerald-600'
                          : 'text-rose-600'
                      }`}
                    >
                      {c.conversion_trend_pct > 0 ? '+' : ''}
                      {c.conversion_trend_pct}%
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Campaign Performance Segmentation */}
      <div className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-base font-bold text-slate-900">
              Campaign Performance Segmentation
            </h3>
            <p className="text-xs text-slate-500">
              Classified using CTR, CPA (median ₹{data.segmentation.median_cpa}), ROAS, and conversion momentum
            </p>
          </div>
          <div className="flex gap-2 text-xs">
            <span className="px-2.5 py-1 rounded-full bg-emerald-50 text-emerald-700 font-semibold border border-emerald-200">
              High: {summary['High Performing'] || 0}
            </span>
            <span className="px-2.5 py-1 rounded-full bg-amber-50 text-amber-700 font-semibold border border-amber-200">
              Moderate: {summary['Moderate Performing'] || 0}
            </span>
            <span className="px-2.5 py-1 rounded-full bg-rose-50 text-rose-700 font-semibold border border-rose-200">
              Underperforming: {summary['Underperforming'] || 0}
            </span>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
          {campaigns.map((c) => (
            <div key={c.campaign_id} className="card-surface p-5 space-y-3">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h4 className="text-sm font-bold text-slate-900">{c.campaign_name}</h4>
                  <p className="text-xs text-slate-500">
                    {c.platform} · {c.audience}
                  </p>
                </div>
                <StatusBadge label={c.segment} />
              </div>

              <div className="flex items-center justify-between text-xs bg-slate-50 px-3 py-2 rounded-xl">
                <span className="text-slate-600 font-medium">
                  Health: <b>{c.health_label}</b>
                </span>
                <span className="font-bold text-indigo-700">{c.health_score}/100</span>
              </div>

              <div>
                <p className="text-[11px] font-bold uppercase tracking-wider text-slate-500 mb-1.5">
                  Classification Reasons
                </p>
                <ul className="space-y-1.5 text-xs text-slate-700">
                  {c.reasons.map((reason, idx) => (
                    <li key={idx} className="flex items-start gap-2">
                      <span className="w-1.5 h-1.5 rounded-full bg-indigo-500 mt-1.5 shrink-0" />
                      <span>{reason}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
