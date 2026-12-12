import React, { useEffect, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { DollarSign, SlidersHorizontal, TrendingUp } from 'lucide-react';
import DisclaimerBanner from '../components/DisclaimerBanner';
import StatusBadge from '../components/StatusBadge';
import { ErrorBanner, LoadingState } from '../components/States';
import { api } from '../services/api';
import { formatCurrency, formatRoas } from '../utils/formatters';

export default function BudgetOptimization() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [optimizing, setOptimizing] = useState(false);
  const [error, setError] = useState(null);

  const [totalBudget, setTotalBudget] = useState('160000');
  const [minPct, setMinPct] = useState('10');
  const [maxPct, setMaxPct] = useState('60');

  useEffect(() => {
    (async () => {
      try {
        const res = await api.getBudgetPreview(90);
        setData(res);
        setTotalBudget(String(res.total_budget || 160000));
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  async function handleOptimize(e) {
    e.preventDefault();
    setOptimizing(true);
    setError(null);
    try {
      const res = await api.optimizeBudget({
        total_budget: Number(totalBudget),
        min_allocation_pct: Number(minPct) / 100,
        max_allocation_pct: Number(maxPct) / 100,
        days: 90,
      });
      setData(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setOptimizing(false);
    }
  }

  if (loading && !data) return <LoadingState message="Calculating budget optimization..." />;
  if (error && !data) return <ErrorBanner message={error} />;

  const chartData = (data?.allocations || []).map((a) => ({
    name: a.campaign_name.replace(' Campaign', ''),
    existing: a.existing_budget,
    recommended: a.recommended_budget,
  }));

  return (
    <div className="space-y-6">
      <DisclaimerBanner
        title="Budget Optimization Uncertainty Notice"
        text={data.disclaimer}
      />

      {/* Interactive Optimizer Form */}
      <form
        onSubmit={handleOptimize}
        className="card-surface p-5 grid grid-cols-1 md:grid-cols-4 gap-4 items-end"
      >
        <label className="space-y-1 text-xs">
          <span className="font-semibold text-slate-700 flex items-center gap-1.5">
            <DollarSign className="w-3.5 h-3.5 text-indigo-600" />
            Total Marketing Budget (₹)
          </span>
          <input
            type="number"
            min="1000"
            step="500"
            required
            value={totalBudget}
            onChange={(e) => setTotalBudget(e.target.value)}
            className="w-full px-3 py-2 rounded-xl border border-slate-200 font-semibold text-slate-900"
          />
        </label>

        <label className="space-y-1 text-xs">
          <span className="font-semibold text-slate-700 flex items-center gap-1.5">
            <SlidersHorizontal className="w-3.5 h-3.5 text-indigo-600" />
            Min Allocation Per Campaign (%)
          </span>
          <input
            type="number"
            min="0"
            max="30"
            value={minPct}
            onChange={(e) => setMinPct(e.target.value)}
            className="w-full px-3 py-2 rounded-xl border border-slate-200"
          />
        </label>

        <label className="space-y-1 text-xs">
          <span className="font-semibold text-slate-700">
            Max Allocation Per Campaign (%)
          </span>
          <input
            type="number"
            min="35"
            max="90"
            value={maxPct}
            onChange={(e) => setMaxPct(e.target.value)}
            className="w-full px-3 py-2 rounded-xl border border-slate-200"
          />
        </label>

        <button
          type="submit"
          disabled={optimizing}
          className="py-2.5 px-5 rounded-xl bg-gradient-to-r from-blue-600 to-purple-600 text-white text-xs font-bold shadow-sm hover:opacity-95 disabled:opacity-50"
        >
          {optimizing ? 'Optimizing...' : 'Optimize Budget'}
        </button>
      </form>

      {error && <ErrorBanner message={error} />}

      {/* Portfolio Summary & Comparison Chart */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="card-surface p-5 space-y-4">
          <div className="flex items-center gap-2">
            <TrendingUp className="w-5 h-5 text-indigo-600" />
            <h3 className="text-sm font-bold text-slate-900">
              Portfolio Optimization Summary
            </h3>
          </div>
          <div className="space-y-3 text-xs">
            <div className="flex justify-between py-2 border-b border-slate-100">
              <span className="text-slate-500">Current Portfolio Budget</span>
              <span className="font-bold text-slate-900">
                {formatCurrency(data.current_total_budget)}
              </span>
            </div>
            <div className="flex justify-between py-2 border-b border-slate-100">
              <span className="text-slate-500">Optimized Total Allocated</span>
              <span className="font-bold text-indigo-700">
                {formatCurrency(data.total_budget)}
              </span>
            </div>
            <div className="flex justify-between py-2 border-b border-slate-100">
              <span className="text-slate-500">Baseline Weighted ROAS</span>
              <span className="font-bold text-slate-900">
                {formatRoas(data.portfolio_summary.baseline_weighted_roas)}
              </span>
            </div>
            <div className="flex justify-between py-2">
              <span className="text-slate-500">Projected ROAS Range (Uncertain)</span>
              <span className="font-bold text-emerald-700">
                {data.portfolio_summary.projected_roas_range.low}x –{' '}
                {data.portfolio_summary.projected_roas_range.high}x (Mid:{' '}
                {data.portfolio_summary.projected_roas_range.mid}x)
              </span>
            </div>
          </div>
        </div>

        <div className="card-surface p-5 lg:col-span-2">
          <h3 className="text-sm font-bold text-slate-900 mb-1">
            Existing vs. Recommended Budget Comparison
          </h3>
          <p className="text-xs text-slate-500 mb-4">
            Constrained reallocation avoiding single-campaign concentration
          </p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip
                  formatter={(v) => formatCurrency(v)}
                  contentStyle={{ borderRadius: '12px', fontSize: '12px' }}
                />
                <Legend wrapperStyle={{ fontSize: '12px' }} />
                <Bar dataKey="existing" name="Existing Budget (₹)" fill="#94a3b8" radius={[6, 6, 0, 0]} />
                <Bar dataKey="recommended" name="Recommended Budget (₹)" fill="#6366f1" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Allocation Table */}
      <div className="card-surface overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200">
          <h3 className="text-sm font-bold text-slate-900">
            Campaign Budget Redistribution Plan
          </h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-600 uppercase text-[11px]">
              <tr>
                <th className="px-4 py-3">Campaign</th>
                <th className="px-4 py-3">Existing Budget</th>
                <th className="px-4 py-3">Recommended Budget</th>
                <th className="px-4 py-3">Increase</th>
                <th className="px-4 py-3">Decrease</th>
                <th className="px-4 py-3">Current ROAS</th>
                <th className="px-4 py-3">Expected Impact &amp; Explanation</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.allocations.map((a) => (
                <tr key={a.campaign_id} className="align-top">
                  <td className="px-4 py-3">
                    <p className="font-bold text-slate-900">{a.campaign_name}</p>
                    <div className="mt-1">
                      <StatusBadge label={a.segment} />
                    </div>
                  </td>
                  <td className="px-4 py-3 font-medium">
                    {formatCurrency(a.existing_budget)}
                  </td>
                  <td className="px-4 py-3 font-bold text-indigo-700">
                    {formatCurrency(a.recommended_budget)}
                    <div className="text-[11px] font-normal text-slate-500">
                      {a.recommended_share_pct}% share
                    </div>
                  </td>
                  <td className="px-4 py-3 font-semibold text-emerald-700">
                    {a.budget_increase > 0 ? `+${formatCurrency(a.budget_increase)}` : '—'}
                  </td>
                  <td className="px-4 py-3 font-semibold text-rose-600">
                    {a.budget_decrease > 0 ? `-${formatCurrency(a.budget_decrease)}` : '—'}
                  </td>
                  <td className="px-4 py-3 font-bold">{formatRoas(a.current_roas)}</td>
                  <td className="px-4 py-3 max-w-md space-y-1">
                    <p className="text-slate-800 font-medium">{a.optimization_explanation}</p>
                    <p className="text-slate-500">{a.expected_impact}</p>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
