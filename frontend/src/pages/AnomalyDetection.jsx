import React, { useState } from 'react';
import { AlertTriangle, ShieldAlert } from 'lucide-react';
import DateRangeBar from '../components/DateRangeBar';
import KpiCard from '../components/KpiCard';
import StatusBadge from '../components/StatusBadge';
import { ErrorBanner, LoadingState } from '../components/States';
import AnomalyTimelineChart from '../charts/AnomalyTimelineChart';
import { useApi } from '../hooks/useApi';
import { api } from '../services/api';
import { buildDateQueryParams } from '../utils/formatters';

export default function AnomalyDetection() {
  const [filter, setFilter] = useState({
    mode: 'preset',
    days: 90,
    startDate: '',
    endDate: '',
    platform: 'All',
  });
  const [chartMetric, setChartMetric] = useState('ctr');

  const query = buildDateQueryParams(filter);
  const { data, loading, error, refetch } = useApi(
    () => api.getAnomalies(query),
    [query]
  );

  if (loading && !data) return <LoadingState message="Running Isolation Forest anomaly scan..." />;
  if (error) return <ErrorBanner message={error} onRetry={refetch} />;

  const alerts = data.alerts || [];
  const criticalCount = alerts.filter((a) => a.severity === 'Critical').length;

  return (
    <div className="space-y-6">
      <DateRangeBar filter={filter} onChange={setFilter} showPlatform={false} />

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <KpiCard
          title="Evaluated Campaign-Days"
          value={data.total_evaluated_points}
          subtitle="Isolation Forest input windows"
          icon={ShieldAlert}
          accent="indigo"
        />
        <KpiCard
          title="Anomalies Detected"
          value={data.anomalies_detected}
          subtitle={`${criticalCount} Critical severity alerts`}
          icon={AlertTriangle}
          accent="rose"
        />
        <div className="card-surface p-5">
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            Affected Metrics Breakdown
          </p>
          <div className="mt-2.5 flex flex-wrap gap-2">
            {Object.entries(data.summary_by_metric || {}).map(([m, count]) => (
              <span
                key={m}
                className="px-2.5 py-1 rounded-lg bg-slate-100 text-xs font-semibold text-slate-800"
              >
                {m}: {count}
              </span>
            ))}
          </div>
        </div>
      </div>

      {/* Interactive Chart Metric Selector */}
      <div className="space-y-3">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs font-semibold text-slate-600">Inspect Metric:</span>
          {['ctr', 'roas', 'cpc', 'cpa', 'conversions', 'ad_spend'].map((m) => (
            <button
              key={m}
              type="button"
              onClick={() => setChartMetric(m)}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold uppercase ${
                chartMetric === m
                  ? 'bg-indigo-600 text-white'
                  : 'bg-white border border-slate-200 text-slate-700 hover:bg-slate-50'
              }`}
            >
              {m.replace('_', ' ')}
            </button>
          ))}
        </div>
        <AnomalyTimelineChart timeline={data.timeline} metric={chartMetric} />
      </div>

      {/* Alert Cards */}
      <div className="space-y-3">
        <h3 className="text-base font-bold text-slate-900">
          Anomaly Alert Cards ({alerts.length})
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {alerts.map((alert, idx) => (
            <div
              key={idx}
              className="card-surface p-5 border-l-4 border-l-rose-500 space-y-2.5"
            >
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h4 className="text-sm font-bold text-slate-900">
                    {alert.campaign_name}
                  </h4>
                  <p className="text-xs text-slate-500">
                    {alert.date} · {alert.platform} · Metric:{' '}
                    <b className="text-slate-800">{alert.metric_affected}</b>
                  </p>
                </div>
                <StatusBadge label={alert.severity} />
              </div>

              <div className="grid grid-cols-3 gap-2 bg-slate-50 rounded-xl p-3 text-xs">
                <div>
                  <p className="text-slate-500">Previous (14d)</p>
                  <p className="font-bold text-slate-900">
                    {alert.previous_performance}
                  </p>
                </div>
                <div>
                  <p className="text-slate-500">Current</p>
                  <p className="font-bold text-slate-900">
                    {alert.current_performance}
                  </p>
                </div>
                <div>
                  <p className="text-slate-500">% Change</p>
                  <p
                    className={`font-bold ${
                      alert.percentage_change < 0 ? 'text-rose-600' : 'text-amber-600'
                    }`}
                  >
                    {alert.percentage_change > 0 ? '+' : ''}
                    {alert.percentage_change}%
                  </p>
                </div>
              </div>

              <p className="text-xs text-slate-700 leading-relaxed">
                <b className="text-slate-900">Possible Explanation:</b>{' '}
                {alert.possible_explanation}
              </p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
