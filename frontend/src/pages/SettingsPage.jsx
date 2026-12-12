import React, { useEffect, useState } from 'react';
import { CheckCircle2, RefreshCw, Save, Settings as SettingsIcon } from 'lucide-react';
import { ErrorBanner, LoadingState } from '../components/States';
import { api } from '../services/api';

export default function SettingsPage() {
  const [form, setForm] = useState({
    currency_symbol: '₹',
    default_date_window: '90',
    anomaly_contamination: '0.06',
    min_budget_share: '0.10',
    max_budget_share: '0.60',
  });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    (async () => {
      try {
        const res = await api.getSettings();
        if (res.settings) {
          setForm((prev) => ({ ...prev, ...res.settings }));
        }
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  async function handleSave(e) {
    e.preventDefault();
    setSaving(true);
    setMsg(null);
    setError(null);
    try {
      await api.updateSettings(form);
      setMsg('Settings saved to SQLite database.');
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  async function handleSystemReset() {
    setSaving(true);
    setMsg(null);
    setError(null);
    try {
      const res = await api.generateDataset({ days: 90, seed: 42, reset_existing: true });
      setMsg(`Reset 90-day synthetic dataset (${res.rows_generated} rows) and retrained ML model.`);
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  if (loading) return <LoadingState message="Loading settings..." />;

  return (
    <div className="space-y-6 max-w-3xl">
      {msg && (
        <div className="rounded-xl bg-emerald-50 border border-emerald-200 px-4 py-3 text-xs font-medium text-emerald-900 flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 text-emerald-600" />
          {msg}
        </div>
      )}
      {error && <ErrorBanner message={error} />}

      <form onSubmit={handleSave} className="card-surface p-6 space-y-4">
        <div className="flex items-center gap-2 pb-2 border-b border-slate-100">
          <SettingsIcon className="w-5 h-5 text-indigo-600" />
          <h3 className="text-sm font-bold text-slate-900">
            Platform Configuration (Persisted in SQLite)
          </h3>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
          <label className="space-y-1">
            <span className="font-semibold text-slate-700">Currency Symbol</span>
            <input
              type="text"
              value={form.currency_symbol}
              onChange={(e) => setForm({ ...form, currency_symbol: e.target.value })}
              className="w-full px-3 py-2 rounded-xl border border-slate-200"
            />
          </label>
          <label className="space-y-1">
            <span className="font-semibold text-slate-700">Default Date Window (Days)</span>
            <select
              value={form.default_date_window}
              onChange={(e) =>
                setForm({ ...form, default_date_window: e.target.value })
              }
              className="w-full px-3 py-2 rounded-xl border border-slate-200 bg-white"
            >
              <option value="7">7 Days</option>
              <option value="30">30 Days</option>
              <option value="90">90 Days</option>
            </select>
          </label>
          <label className="space-y-1">
            <span className="font-semibold text-slate-700">
              Isolation Forest Contamination (0.02–0.20)
            </span>
            <input
              type="number"
              step="0.01"
              min="0.02"
              max="0.20"
              value={form.anomaly_contamination}
              onChange={(e) =>
                setForm({ ...form, anomaly_contamination: e.target.value })
              }
              className="w-full px-3 py-2 rounded-xl border border-slate-200"
            />
          </label>
          <label className="space-y-1">
            <span className="font-semibold text-slate-700">
              Default Min Budget Share (0.05–0.30)
            </span>
            <input
              type="number"
              step="0.05"
              min="0.05"
              max="0.30"
              value={form.min_budget_share}
              onChange={(e) =>
                setForm({ ...form, min_budget_share: e.target.value })
              }
              className="w-full px-3 py-2 rounded-xl border border-slate-200"
            />
          </label>
          <label className="space-y-1">
            <span className="font-semibold text-slate-700">
              Default Max Budget Share (0.40–0.85)
            </span>
            <input
              type="number"
              step="0.05"
              min="0.40"
              max="0.85"
              value={form.max_budget_share}
              onChange={(e) =>
                setForm({ ...form, max_budget_share: e.target.value })
              }
              className="w-full px-3 py-2 rounded-xl border border-slate-200"
            />
          </label>
        </div>

        <div className="flex flex-wrap gap-3 pt-2">
          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-indigo-600 text-white text-xs font-semibold hover:bg-indigo-700 disabled:opacity-50"
          >
            <Save className="w-4 h-4" />
            Save Settings
          </button>
          <button
            type="button"
            disabled={saving}
            onClick={handleSystemReset}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl border border-slate-200 bg-white text-slate-700 text-xs font-semibold hover:bg-slate-50"
          >
            <RefreshCw className="w-4 h-4" />
            Reset 90-Day Demo Data &amp; Retrain ML
          </button>
        </div>
      </form>
    </div>
  );
}
