import React, { useState } from 'react';
import {
  AlertCircle,
  BrainCircuit,
  CheckCircle2,
  RefreshCw,
  Sparkles,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import KpiCard from '../components/KpiCard';
import DisclaimerBanner from '../components/DisclaimerBanner';
import { ErrorBanner, LoadingState } from '../components/States';
import { useApi } from '../hooks/useApi';
import { api } from '../services/api';

export default function AiPredictions() {
  const { data, loading, error, refetch, setData } = useApi(
    () => api.getMlEvaluation(false),
    []
  );
  const [training, setTraining] = useState(false);
  const [predicting, setPredicting] = useState(false);
  const [predictionResult, setPredictionResult] = useState(null);
  const [predictError, setPredictError] = useState(null);

  const [form, setForm] = useState({
    impressions: 12000,
    clicks: 360,
    ad_spend: 2600,
    audience: 'Working Professionals',
    platform: 'Meta Ads',
    campaign_type: 'Lead Generation',
    historical_conversions: 14,
  });

  async function handleRetrain() {
    setTraining(true);
    try {
      const updated = await api.retrainMl();
      setData(updated);
    } catch (err) {
      setPredictError(err.message);
    } finally {
      setTraining(false);
    }
  }

  async function handlePredict(e) {
    e.preventDefault();
    setPredicting(true);
    setPredictError(null);
    try {
      const res = await api.predictConversion({
        impressions: Number(form.impressions),
        clicks: Number(form.clicks),
        ad_spend: Number(form.ad_spend),
        audience: form.audience,
        platform: form.platform,
        campaign_type: form.campaign_type,
        historical_conversions: Number(form.historical_conversions),
      });
      setPredictionResult(res);
    } catch (err) {
      setPredictError(err.message);
    } finally {
      setPredicting(false);
    }
  }

  if (loading && !data) return <LoadingState message="Loading ML evaluation report..." />;
  if (error) return <ErrorBanner message={error} onRetry={refetch} />;

  const m = data.metrics;
  const cm = data.confusion_matrix.matrix;

  return (
    <div className="space-y-6">
      <DisclaimerBanner
        title="Synthetic Model Evaluation Notice"
        text="Metrics below are measured on a chronological holdout split of synthetic/historical data (zero future leakage). They do NOT represent proven real-world advertising network accuracy."
      />

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-base font-bold text-slate-900">
            Random Forest Conversion Probability Model
          </h3>
          <p className="text-xs text-slate-500">
            {data.split_strategy} · Train: {data.train_samples} rows · Test: {data.test_samples} rows
          </p>
        </div>
        <button
          type="button"
          disabled={training}
          onClick={handleRetrain}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-indigo-600 text-white text-xs font-semibold hover:bg-indigo-700 disabled:opacity-50"
        >
          <RefreshCw className={`w-4 h-4 ${training ? 'animate-spin' : ''}`} />
          {training ? 'Retraining...' : 'Retrain Model'}
        </button>
      </div>

      {/* Model Evaluation KPIs */}
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
        <KpiCard
          title="Accuracy"
          value={`${(m.accuracy * 100).toFixed(1)}%`}
          subtitle="Holdout test accuracy"
          icon={CheckCircle2}
          accent="indigo"
        />
        <KpiCard
          title="Precision"
          value={`${(m.precision * 100).toFixed(1)}%`}
          subtitle="Positive predictive value"
          icon={BrainCircuit}
          accent="blue"
        />
        <KpiCard
          title="Recall"
          value={`${(m.recall * 100).toFixed(1)}%`}
          subtitle="True positive sensitivity"
          icon={Sparkles}
          accent="purple"
        />
        <KpiCard
          title="F1-Score"
          value={`${(m.f1_score * 100).toFixed(1)}%`}
          subtitle="Precision-recall harmonic mean"
          accent="emerald"
        />
        <KpiCard
          title="ROC-AUC"
          value={m.roc_auc !== null ? `${(m.roc_auc * 100).toFixed(1)}%` : 'N/A'}
          subtitle="Ranking discrimination"
          accent="amber"
        />
      </div>

      {/* Confusion Matrix + Feature Importances */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card-surface p-5 space-y-4">
          <div>
            <h4 className="text-sm font-bold text-slate-900">Confusion Matrix (Test Split)</h4>
            <p className="text-xs text-slate-500">{data.target_definition}</p>
          </div>
          <div className="grid grid-cols-3 gap-2 text-center text-xs">
            <div />
            <div className="font-bold text-slate-600 py-1">Pred: Standard (0)</div>
            <div className="font-bold text-slate-600 py-1">Pred: High Conv (1)</div>

            <div className="font-bold text-slate-600 flex items-center justify-end pr-2">
              Actual: Standard (0)
            </div>
            <div className="p-4 rounded-xl bg-emerald-50 border border-emerald-200">
              <p className="text-[11px] text-emerald-700 font-semibold">True Negative</p>
              <p className="text-2xl font-bold text-emerald-900 mt-1">{cm[0][0]}</p>
            </div>
            <div className="p-4 rounded-xl bg-rose-50 border border-rose-200">
              <p className="text-[11px] text-rose-700 font-semibold">False Positive</p>
              <p className="text-2xl font-bold text-rose-900 mt-1">{cm[0][1]}</p>
            </div>

            <div className="font-bold text-slate-600 flex items-center justify-end pr-2">
              Actual: High Conv (1)
            </div>
            <div className="p-4 rounded-xl bg-amber-50 border border-amber-200">
              <p className="text-[11px] text-amber-700 font-semibold">False Negative</p>
              <p className="text-2xl font-bold text-amber-900 mt-1">{cm[1][0]}</p>
            </div>
            <div className="p-4 rounded-xl bg-indigo-50 border border-indigo-200">
              <p className="text-[11px] text-indigo-700 font-semibold">True Positive</p>
              <p className="text-2xl font-bold text-indigo-900 mt-1">{cm[1][1]}</p>
            </div>
          </div>
        </div>

        <div className="card-surface p-5">
          <h4 className="text-sm font-bold text-slate-900 mb-1">
            Top Feature Importances
          </h4>
          <p className="text-xs text-slate-500 mb-3">
            Relative contribution of lagged &amp; campaign features
          </p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={data.feature_importances.slice(0, 7)}
                layout="vertical"
                margin={{ left: 20, right: 20 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" tick={{ fontSize: 11 }} />
                <YAxis
                  type="category"
                  dataKey="feature"
                  width={150}
                  tick={{ fontSize: 10, fill: '#334155' }}
                />
                <Tooltip />
                <Bar dataKey="importance" fill="#6366f1" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Campaign-level Predictions + Interactive Simulator */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card-surface p-5">
          <h4 className="text-sm font-bold text-slate-900 mb-3">
            Campaign Conversion Probability Forecasts (Recent 7d Inputs)
          </h4>
          <div className="space-y-3">
            {data.campaign_predictions.map((cp) => (
              <div
                key={cp.campaign_id}
                className="p-3.5 rounded-xl bg-slate-50 border border-slate-200/80 space-y-2"
              >
                <div className="flex items-center justify-between gap-2">
                  <div>
                    <p className="text-xs font-bold text-slate-900">{cp.campaign_name}</p>
                    <p className="text-[11px] text-slate-500">
                      {cp.platform} · {cp.audience} · Avg Conv {cp.recent_avg_conversions}/row
                    </p>
                  </div>
                  <span className="text-sm font-bold text-indigo-700">
                    {cp.predicted_high_conversion_prob}%
                  </span>
                </div>
                <div className="h-2 rounded-full bg-slate-200 overflow-hidden">
                  <div
                    className="h-full rounded-full bg-gradient-to-r from-blue-600 to-purple-600"
                    style={{ width: `${cp.predicted_high_conversion_prob}%` }}
                  />
                </div>
                <p className="text-[11px] font-medium text-slate-600">{cp.predicted_label}</p>
              </div>
            ))}
          </div>
        </div>

        <div className="card-surface p-5 space-y-4">
          <div>
            <h4 className="text-sm font-bold text-slate-900">
              Interactive Conversion Probability Predictor
            </h4>
            <p className="text-xs text-slate-500">
              Simulate expected conversion likelihood for a campaign scenario
            </p>
          </div>
          <form onSubmit={handlePredict} className="grid grid-cols-2 gap-3 text-xs">
            <label className="space-y-1">
              <span className="font-semibold text-slate-700">Impressions</span>
              <input
                type="number"
                min="100"
                value={form.impressions}
                onChange={(e) => setForm({ ...form, impressions: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-200"
              />
            </label>
            <label className="space-y-1">
              <span className="font-semibold text-slate-700">Clicks</span>
              <input
                type="number"
                min="0"
                value={form.clicks}
                onChange={(e) => setForm({ ...form, clicks: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-200"
              />
            </label>
            <label className="space-y-1">
              <span className="font-semibold text-slate-700">Ad Spend (₹)</span>
              <input
                type="number"
                min="10"
                value={form.ad_spend}
                onChange={(e) => setForm({ ...form, ad_spend: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-200"
              />
            </label>
            <label className="space-y-1">
              <span className="font-semibold text-slate-700">Historical Conv. (7d Avg)</span>
              <input
                type="number"
                min="0"
                value={form.historical_conversions}
                onChange={(e) =>
                  setForm({ ...form, historical_conversions: e.target.value })
                }
                className="w-full px-3 py-2 rounded-lg border border-slate-200"
              />
            </label>
            <label className="space-y-1">
              <span className="font-semibold text-slate-700">Platform</span>
              <select
                value={form.platform}
                onChange={(e) => setForm({ ...form, platform: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-200 bg-white"
              >
                <option value="Google Ads">Google Ads</option>
                <option value="Meta Ads">Meta Ads</option>
              </select>
            </label>
            <label className="space-y-1">
              <span className="font-semibold text-slate-700">Audience</span>
              <select
                value={form.audience}
                onChange={(e) => setForm({ ...form, audience: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-200 bg-white"
              >
                <option value="Working Professionals">Working Professionals</option>
                <option value="Young Adults">Young Adults</option>
                <option value="Online Shoppers">Online Shoppers</option>
              </select>
            </label>
            <label className="col-span-2 space-y-1">
              <span className="font-semibold text-slate-700">Campaign Type</span>
              <select
                value={form.campaign_type}
                onChange={(e) => setForm({ ...form, campaign_type: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-200 bg-white"
              >
                <option value="Lead Generation">Lead Generation</option>
                <option value="Brand Awareness">Brand Awareness</option>
                <option value="Conversion / Sales">Conversion / Sales</option>
              </select>
            </label>
            <button
              type="submit"
              disabled={predicting}
              className="col-span-2 py-2.5 rounded-xl bg-gradient-to-r from-blue-600 to-purple-600 text-white font-semibold hover:opacity-95 disabled:opacity-50"
            >
              {predicting ? 'Predicting...' : 'Predict Conversion Probability'}
            </button>
          </form>

          {predictError && <ErrorBanner message={predictError} />}
          {predictionResult && (
            <div className="p-4 rounded-xl bg-indigo-50 border border-indigo-200 space-y-1.5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-indigo-900">
                  {predictionResult.predicted_tier}
                </span>
                <span className="text-xl font-bold text-indigo-700">
                  {predictionResult.conversion_probability_pct}%
                </span>
              </div>
              <p className="text-xs text-indigo-900">
                Derived CTR: {predictionResult.derived_inputs.ctr}% · CPC: ₹
                {predictionResult.derived_inputs.cpc} · Estimated range:{' '}
                {predictionResult.estimated_conversion_range.low}–
                {predictionResult.estimated_conversion_range.high} conversions
              </p>
              <p className="text-[11px] text-indigo-800/80">{predictionResult.disclaimer}</p>
            </div>
          )}
        </div>
      </div>

      {/* Model Limitations */}
      <div className="card-surface p-5">
        <h4 className="text-sm font-bold text-slate-900 flex items-center gap-2 mb-3">
          <AlertCircle className="w-4 h-4 text-amber-600" />
          Model Assumptions &amp; Limitations
        </h4>
        <ul className="grid grid-cols-1 md:grid-cols-2 gap-2.5 text-xs text-slate-700">
          {data.limitations.map((lim, idx) => (
            <li key={idx} className="p-3 rounded-xl bg-amber-50/60 border border-amber-200/80">
              {lim}
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
