import React, { useState } from 'react';
import { Download, FileText, Plus } from 'lucide-react';
import { ErrorBanner, LoadingState } from '../components/States';
import { useApi } from '../hooks/useApi';
import { api } from '../services/api';

export default function Reports() {
  const { data, loading, error, refetch } = useApi(async () => {
    const [reportsRes, campaignsRes] = await Promise.all([
      api.getReports(),
      api.getCampaigns('days=90'),
    ]);
    return {
      reports: reportsRes.reports || [],
      campaigns: campaignsRes.campaigns || [],
    };
  }, []);

  const [title, setTitle] = useState('MarketMind AI Executive Performance Report');
  const [selectedIds, setSelectedIds] = useState([]);
  const [dateMode, setDateMode] = useState('90');
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [generating, setGenerating] = useState(false);
  const [statusMsg, setStatusMsg] = useState(null);
  const [genError, setGenError] = useState(null);

  function toggleCampaign(cid) {
    setSelectedIds((prev) =>
      prev.includes(cid) ? prev.filter((id) => id !== cid) : [...prev, cid]
    );
  }

  async function handleGenerate(e) {
    e.preventDefault();
    setGenerating(true);
    setGenError(null);
    setStatusMsg(null);
    try {
      const payload = {
        title,
        campaign_ids: selectedIds,
        days: dateMode === 'custom' ? null : Number(dateMode),
        start_date: dateMode === 'custom' ? startDate : null,
        end_date: dateMode === 'custom' ? endDate : null,
      };
      const res = await api.generateReport(payload);
      setStatusMsg(`Generated PDF report: ${res.report_name}`);
      await refetch();
    } catch (err) {
      setGenError(err.message);
    } finally {
      setGenerating(false);
    }
  }

  if (loading && !data) return <LoadingState message="Loading report archive..." />;
  if (error) return <ErrorBanner message={error} onRetry={refetch} />;

  return (
    <div className="space-y-6">
      {statusMsg && (
        <div className="rounded-xl bg-emerald-50 border border-emerald-200 px-4 py-3 text-xs font-medium text-emerald-900">
          {statusMsg}
        </div>
      )}
      {genError && <ErrorBanner message={genError} />}

      <form onSubmit={handleGenerate} className="card-surface p-5 space-y-4">
        <div className="flex items-center gap-2">
          <FileText className="w-5 h-5 text-indigo-600" />
          <h3 className="text-sm font-bold text-slate-900">
            Generate Automated PDF Campaign Report
          </h3>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
          <label className="space-y-1">
            <span className="font-semibold text-slate-700">Report Title</span>
            <input
              type="text"
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-200"
            />
          </label>

          <label className="space-y-1">
            <span className="font-semibold text-slate-700">Date Window</span>
            <select
              value={dateMode}
              onChange={(e) => setDateMode(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-200 bg-white"
            >
              <option value="7">Last 7 Days</option>
              <option value="30">Last 30 Days</option>
              <option value="90">Last 90 Days</option>
              <option value="custom">Custom Date Range</option>
            </select>
          </label>
        </div>

        {dateMode === 'custom' && (
          <div className="flex flex-wrap items-center gap-3 text-xs">
            <input
              type="date"
              required
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              className="px-3 py-2 rounded-xl border border-slate-200"
            />
            <span className="text-slate-400">to</span>
            <input
              type="date"
              required
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
              className="px-3 py-2 rounded-xl border border-slate-200"
            />
          </div>
        )}

        <div className="space-y-2">
          <p className="text-xs font-semibold text-slate-700">
            Select Campaigns (leave unchecked for all campaigns):
          </p>
          <div className="flex flex-wrap gap-2">
            {data.campaigns.map((c) => {
              const checked = selectedIds.includes(c.campaign_id);
              return (
                <label
                  key={c.campaign_id}
                  className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-xl border text-xs cursor-pointer ${
                    checked
                      ? 'bg-indigo-50 border-indigo-300 text-indigo-900 font-semibold'
                      : 'bg-slate-50 border-slate-200 text-slate-700'
                  }`}
                >
                  <input
                    type="checkbox"
                    checked={checked}
                    onChange={() => toggleCampaign(c.campaign_id)}
                  />
                  {c.campaign_name}
                </label>
              );
            })}
          </div>
        </div>

        <button
          type="submit"
          disabled={generating}
          className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-gradient-to-r from-blue-600 to-purple-600 text-white text-xs font-bold hover:opacity-95 disabled:opacity-50"
        >
          <Plus className="w-4 h-4" />
          {generating ? 'Building PDF...' : 'Generate PDF Report'}
        </button>
      </form>

      {/* Generated Reports Archive */}
      <div className="card-surface overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200">
          <h3 className="text-sm font-bold text-slate-900">
            Generated PDF Reports ({data.reports.length})
          </h3>
        </div>
        {data.reports.length === 0 ? (
          <p className="p-6 text-xs text-slate-500 text-center">
            No PDF reports generated yet. Use the builder above to generate your first report inside <code>reports/generated/</code>.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 text-slate-600 uppercase text-[11px]">
                <tr>
                  <th className="px-4 py-3">Report Filename</th>
                  <th className="px-4 py-3">Campaigns</th>
                  <th className="px-4 py-3">Date Range</th>
                  <th className="px-4 py-3">Created At</th>
                  <th className="px-4 py-3">Download</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.reports.map((r) => (
                  <tr key={r.id}>
                    <td className="px-4 py-3 font-semibold text-slate-900">
                      {r.report_name}
                    </td>
                    <td className="px-4 py-3">{r.campaigns_included}</td>
                    <td className="px-4 py-3">{r.date_range}</td>
                    <td className="px-4 py-3 text-slate-500">{r.created_at}</td>
                    <td className="px-4 py-3">
                      <a
                        href={`/api/reports/download/${encodeURIComponent(r.report_name)}`}
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-indigo-50 text-indigo-700 font-semibold hover:bg-indigo-100"
                      >
                        <Download className="w-3.5 h-3.5" />
                        Download PDF
                      </a>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
