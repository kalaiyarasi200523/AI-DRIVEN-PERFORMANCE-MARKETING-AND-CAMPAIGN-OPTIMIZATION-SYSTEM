import React, { useState } from 'react';
import {
  Database,
  Download,
  FileSpreadsheet,
  PlusCircle,
  RefreshCw,
  Upload,
} from 'lucide-react';
import StatusBadge from '../components/StatusBadge';
import { ErrorBanner, LoadingState } from '../components/States';
import { useApi } from '../hooks/useApi';
import { api } from '../services/api';
import { formatCurrency, formatPercent, formatRoas } from '../utils/formatters';

export default function CampaignManagement() {
  const { data, loading, error, refetch } = useApi(async () => {
    const [campaignsRes, logsRes] = await Promise.all([
      api.getCampaigns('days=90'),
      api.getIngestionLogs(),
    ]);
    return { campaigns: campaignsRes.campaigns || [], logs: logsRes.logs || [] };
  }, []);

  const [selectedDetail, setSelectedDetail] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);

  const [csvFile, setCsvFile] = useState(null);
  const [csvPlatform, setCsvPlatform] = useState('');
  const [actionMessage, setActionMessage] = useState(null);
  const [actionError, setActionError] = useState(null);
  const [busy, setBusy] = useState(false);

  const [newCamp, setNewCamp] = useState({
    campaign_name: '',
    platform: 'Google Ads',
    audience: '',
    campaign_type: 'Conversion / Sales',
    budget: '40000',
  });

  async function inspectCampaign(campaignId) {
    setDetailLoading(true);
    try {
      const detail = await api.getCampaignDetail(campaignId, 90);
      setSelectedDetail(detail);
    } catch (err) {
      setActionError(err.message);
    } finally {
      setDetailLoading(false);
    }
  }

  async function handleGenerateSynthetic() {
    setBusy(true);
    setActionError(null);
    setActionMessage(null);
    try {
      const res = await api.generateDataset({ days: 90, seed: 42, reset_existing: true });
      setActionMessage(
        `Generated ${res.rows_generated} rows across ${res.days} days (${res.date_range.start} to ${res.date_range.end}) and retrained ML model.`
      );
      await refetch();
    } catch (err) {
      setActionError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function handleCsvUpload(e) {
    e.preventDefault();
    if (!csvFile) {
      setActionError('Please choose a CSV file before uploading.');
      return;
    }
    setBusy(true);
    setActionError(null);
    setActionMessage(null);
    try {
      const res = await api.uploadCsv(csvFile, csvPlatform);
      setActionMessage(
        `Ingested ${res.rows_inserted} new rows from ${res.filename} (${res.platform_detected}). Skipped ${res.duplicates_skipped} duplicates, filled ${res.missing_values_filled} missing values.`
      );
      setCsvFile(null);
      await refetch();
    } catch (err) {
      setActionError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function handleCreateCampaign(e) {
    e.preventDefault();
    setBusy(true);
    setActionError(null);
    setActionMessage(null);
    try {
      const res = await api.createCampaign({
        ...newCamp,
        budget: Number(newCamp.budget),
      });
      setActionMessage(`Created campaign ${res.campaign_id}.`);
      setNewCamp({
        campaign_name: '',
        platform: 'Google Ads',
        audience: '',
        campaign_type: 'Conversion / Sales',
        budget: '40000',
      });
      await refetch();
    } catch (err) {
      setActionError(err.message);
    } finally {
      setBusy(false);
    }
  }

  if (loading && !data) return <LoadingState />;
  if (error) return <ErrorBanner message={error} onRetry={refetch} />;

  return (
    <div className="space-y-6">
      {actionMessage && (
        <div className="rounded-xl bg-emerald-50 border border-emerald-200 px-4 py-3 text-xs font-medium text-emerald-900">
          {actionMessage}
        </div>
      )}
      {actionError && <ErrorBanner message={actionError} />}

      {/* Data Ingestion & Synthetic Controls */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="card-surface p-5 space-y-4">
          <div className="flex items-center gap-2">
            <Database className="w-5 h-5 text-indigo-600" />
            <h3 className="text-sm font-bold text-slate-900">
              90-Day Synthetic Dataset Engine
            </h3>
          </div>
          <p className="text-xs text-slate-600 leading-relaxed">
            Regenerate the 3 mandatory demonstration campaigns (Brand Awareness, Lead Generation, Product Sales) with 90 days of mathematically consistent Google &amp; Meta Ads data.
          </p>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              disabled={busy}
              onClick={handleGenerateSynthetic}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-indigo-600 text-white text-xs font-semibold hover:bg-indigo-700 disabled:opacity-50"
            >
              <RefreshCw className={`w-4 h-4 ${busy ? 'animate-spin' : ''}`} />
              Regenerate 90-Day Data
            </button>
            <a
              href="/api/ingestion/export-synthetic"
              className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl border border-slate-200 bg-white text-slate-700 text-xs font-semibold hover:bg-slate-50"
            >
              <Download className="w-4 h-4" />
              Download CSV
            </a>
          </div>
        </div>

        <form onSubmit={handleCsvUpload} className="card-surface p-5 space-y-3">
          <div className="flex items-center gap-2">
            <Upload className="w-5 h-5 text-blue-600" />
            <h3 className="text-sm font-bold text-slate-900">
              Unified CSV Ingestion (Google / Meta Ads)
            </h3>
          </div>
          <input
            type="file"
            accept=".csv"
            onChange={(e) => setCsvFile(e.target.files?.[0] || null)}
            className="block w-full text-xs text-slate-600 file:mr-3 file:py-1.5 file:px-3 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100"
          />
          <div className="flex items-center gap-2">
            <select
              value={csvPlatform}
              onChange={(e) => setCsvPlatform(e.target.value)}
              className="flex-1 px-3 py-2 text-xs rounded-xl border border-slate-200 bg-white"
            >
              <option value="">Auto-detect Platform</option>
              <option value="Google Ads">Google Ads</option>
              <option value="Meta Ads">Meta Ads</option>
            </select>
            <button
              type="submit"
              disabled={busy}
              className="px-4 py-2 rounded-xl bg-blue-600 text-white text-xs font-semibold hover:bg-blue-700 disabled:opacity-50"
            >
              Upload &amp; Validate
            </button>
          </div>
        </form>

        <form onSubmit={handleCreateCampaign} className="card-surface p-5 space-y-3">
          <div className="flex items-center gap-2">
            <PlusCircle className="w-5 h-5 text-purple-600" />
            <h3 className="text-sm font-bold text-slate-900">Add Campaign</h3>
          </div>
          <div className="grid grid-cols-2 gap-2">
            <input
              type="text"
              required
              placeholder="Campaign Name"
              value={newCamp.campaign_name}
              onChange={(e) =>
                setNewCamp({ ...newCamp, campaign_name: e.target.value })
              }
              className="col-span-2 px-3 py-1.5 text-xs rounded-lg border border-slate-200"
            />
            <select
              value={newCamp.platform}
              onChange={(e) => setNewCamp({ ...newCamp, platform: e.target.value })}
              className="px-3 py-1.5 text-xs rounded-lg border border-slate-200 bg-white"
            >
              <option value="Google Ads">Google Ads</option>
              <option value="Meta Ads">Meta Ads</option>
            </select>
            <input
              type="number"
              required
              min="1000"
              placeholder="Budget (₹)"
              value={newCamp.budget}
              onChange={(e) => setNewCamp({ ...newCamp, budget: e.target.value })}
              className="px-3 py-1.5 text-xs rounded-lg border border-slate-200"
            />
            <input
              type="text"
              required
              placeholder="Target Audience"
              value={newCamp.audience}
              onChange={(e) => setNewCamp({ ...newCamp, audience: e.target.value })}
              className="col-span-2 px-3 py-1.5 text-xs rounded-lg border border-slate-200"
            />
          </div>
          <button
            type="submit"
            disabled={busy}
            className="w-full py-2 rounded-xl bg-purple-600 text-white text-xs font-semibold hover:bg-purple-700 disabled:opacity-50"
          >
            Create Campaign
          </button>
        </form>
      </div>

      {/* Campaigns Table */}
      <div className="card-surface overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
          <h3 className="text-sm font-bold text-slate-900">
            Active Campaigns ({data.campaigns.length})
          </h3>
          <span className="text-xs text-slate-500">
            Click &ldquo;Inspect&rdquo; to view campaign creatives &amp; daily diagnostics
          </span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-600 uppercase text-[11px]">
              <tr>
                <th className="px-4 py-3">Campaign</th>
                <th className="px-4 py-3">Platform</th>
                <th className="px-4 py-3">Audience</th>
                <th className="px-4 py-3">Budget</th>
                <th className="px-4 py-3">Ad Spend</th>
                <th className="px-4 py-3">CTR</th>
                <th className="px-4 py-3">ROAS</th>
                <th className="px-4 py-3">Segment</th>
                <th className="px-4 py-3">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.campaigns.map((c) => (
                <tr key={c.campaign_id} className="hover:bg-slate-50/80">
                  <td className="px-4 py-3 font-semibold text-slate-900">
                    {c.campaign_name}
                    <div className="text-[11px] font-normal text-slate-400">
                      {c.campaign_id} · {c.campaign_type}
                    </div>
                  </td>
                  <td className="px-4 py-3">
                    <StatusBadge label={c.platform} />
                  </td>
                  <td className="px-4 py-3 text-slate-700">{c.audience}</td>
                  <td className="px-4 py-3 font-semibold">
                    {formatCurrency(c.budget)}
                  </td>
                  <td className="px-4 py-3">{formatCurrency(c.total_ad_spend)}</td>
                  <td className="px-4 py-3">{formatPercent(c.avg_ctr)}</td>
                  <td className="px-4 py-3 font-bold text-slate-900">
                    {formatRoas(c.overall_roas)}
                  </td>
                  <td className="px-4 py-3">
                    <StatusBadge label={c.segment} />
                  </td>
                  <td className="px-4 py-3">
                    <button
                      type="button"
                      onClick={() => inspectCampaign(c.campaign_id)}
                      className="px-3 py-1 rounded-lg bg-indigo-50 text-indigo-700 font-semibold hover:bg-indigo-100"
                    >
                      Inspect
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Campaign Detail Inspector */}
      {detailLoading && <LoadingState message="Loading campaign details..." />}
      {selectedDetail && !detailLoading && (
        <div className="card-surface p-5 space-y-4 border-2 border-indigo-200">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-base font-bold text-slate-900">
                {selectedDetail.campaign.campaign_name} — Deep Inspection
              </h3>
              <p className="text-xs text-slate-500">
                {selectedDetail.campaign.platform} · {selectedDetail.campaign.audience} ·{' '}
                {selectedDetail.daily_history.length} days recorded
              </p>
            </div>
            <button
              type="button"
              onClick={() => setSelectedDetail(null)}
              className="text-xs font-semibold text-slate-500 hover:text-slate-800"
            >
              Close
            </button>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <h4 className="text-xs font-bold uppercase text-slate-500 mb-2">
                Creative Variants
              </h4>
              <div className="space-y-2">
                {selectedDetail.creatives.map((cr, idx) => (
                  <div key={idx} className="p-3 rounded-xl bg-slate-50 border border-slate-200 text-xs">
                    <p className="font-semibold text-slate-900">{cr.creative_text}</p>
                    <p className="text-slate-500 mt-1">
                      {cr.creative_type} · CTR {cr.ctr}% · ROAS {cr.roas}x · Conv. {cr.conversions}
                    </p>
                  </div>
                ))}
              </div>
            </div>
            <div>
              <h4 className="text-xs font-bold uppercase text-slate-500 mb-2">
                Flagged Anomalies ({selectedDetail.anomalies.length})
              </h4>
              <div className="space-y-2 max-h-48 overflow-y-auto">
                {selectedDetail.anomalies.length === 0 ? (
                  <p className="text-xs text-slate-500">No anomalies detected.</p>
                ) : (
                  selectedDetail.anomalies.map((a, idx) => (
                    <div key={idx} className="p-2.5 rounded-xl bg-rose-50 border border-rose-200 text-xs">
                      <span className="font-bold text-rose-900">
                        {a.date} · {a.metric_affected} ({a.percentage_change > 0 ? '+' : ''}
                        {a.percentage_change}%)
                      </span>
                      <p className="text-rose-800 mt-0.5">{a.possible_explanation}</p>
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Ingestion Logs */}
      <div className="card-surface p-5">
        <div className="flex items-center gap-2 mb-3">
          <FileSpreadsheet className="w-4 h-4 text-slate-600" />
          <h3 className="text-sm font-bold text-slate-900">Recent Ingestion Logs</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-500">
              <tr>
                <th className="px-3 py-2">File</th>
                <th className="px-3 py-2">Platform</th>
                <th className="px-3 py-2">Processed</th>
                <th className="px-3 py-2">Inserted</th>
                <th className="px-3 py-2">Duplicates Skipped</th>
                <th className="px-3 py-2">Missing Filled</th>
                <th className="px-3 py-2">Timestamp</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.logs.map((log) => (
                <tr key={log.id}>
                  <td className="px-3 py-2 font-medium text-slate-900">{log.filename}</td>
                  <td className="px-3 py-2">{log.platform}</td>
                  <td className="px-3 py-2">{log.rows_processed}</td>
                  <td className="px-3 py-2 text-emerald-700 font-semibold">{log.rows_inserted}</td>
                  <td className="px-3 py-2">{log.duplicates_skipped}</td>
                  <td className="px-3 py-2">{log.missing_values_filled}</td>
                  <td className="px-3 py-2 text-slate-500">{log.created_at}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
