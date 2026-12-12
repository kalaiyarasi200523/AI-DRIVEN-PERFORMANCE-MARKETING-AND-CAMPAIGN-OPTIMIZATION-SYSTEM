import React, { useState } from 'react';
import { Image as ImageIcon, Palette, Sparkles, Upload } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import DisclaimerBanner from '../components/DisclaimerBanner';
import { ErrorBanner, LoadingState } from '../components/States';
import { useApi } from '../hooks/useApi';
import { api } from '../services/api';
import { formatPercent, formatRoas } from '../utils/formatters';

export default function CreativeAnalysis() {
  const { data, loading, error, refetch } = useApi(async () => {
    const [textRes, imagesRes, campaignsRes] = await Promise.all([
      api.getCreativeTextAnalysis('days=90'),
      api.getCreativeImages(),
      api.getCampaigns('days=90'),
    ]);
    return {
      text: textRes,
      images: imagesRes.images || [],
      campaigns: campaignsRes.campaigns || [],
    };
  }, []);

  const [imgFile, setImgFile] = useState(null);
  const [selectedCamp, setSelectedCamp] = useState('');
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState(null);

  async function handleImageUpload(e) {
    e.preventDefault();
    if (!imgFile) {
      setUploadError('Please choose an image file (.png, .jpg, .webp).');
      return;
    }
    setUploading(true);
    setUploadError(null);
    try {
      await api.uploadCreativeImage(imgFile, selectedCamp);
      setImgFile(null);
      await refetch();
    } catch (err) {
      setUploadError(err.message);
    } finally {
      setUploading(false);
    }
  }

  if (loading && !data) return <LoadingState message="Analyzing creative copy and visual assets..." />;
  if (error) return <ErrorBanner message={error} onRetry={refetch} />;

  const { creatives, best_performing, low_performing, keyword_frequency, creative_type_comparison, suggestions } =
    data.text;

  return (
    <div className="space-y-6">
      <DisclaimerBanner
        title="Creative Analysis Scope"
        text="Text metrics reflect observed CTR, conversions, and CTA/keyword frequency. Image analysis extracts technical dimensions, format, file size, and descriptive brightness/contrast — not a scientifically validated visual effectiveness score."
      />

      {/* Best vs Low Performing Creatives */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card-surface p-5 border-t-4 border-t-emerald-500 space-y-3">
          <h3 className="text-sm font-bold text-slate-900">
            Best Performing Creatives
          </h3>
          {best_performing.map((c, idx) => (
            <div key={idx} className="p-3.5 rounded-xl bg-emerald-50/60 border border-emerald-200/80 text-xs space-y-1">
              <div className="flex justify-between gap-2">
                <span className="font-bold text-slate-900">{c.headline}</span>
                <span className="font-bold text-emerald-700">{formatPercent(c.ctr)} CTR</span>
              </div>
              <p className="text-slate-600">{c.description}</p>
              <p className="text-slate-500">
                {c.campaign_name} · {c.creative_type} · ROAS {formatRoas(c.roas)} · CTAs:{' '}
                {c.ctas_detected.join(', ') || 'None'}
              </p>
            </div>
          ))}
        </div>

        <div className="card-surface p-5 border-t-4 border-t-rose-500 space-y-3">
          <h3 className="text-sm font-bold text-slate-900">
            Low Performing Creatives
          </h3>
          {low_performing.map((c, idx) => (
            <div key={idx} className="p-3.5 rounded-xl bg-rose-50/60 border border-rose-200/80 text-xs space-y-1">
              <div className="flex justify-between gap-2">
                <span className="font-bold text-slate-900">{c.headline}</span>
                <span className="font-bold text-rose-700">{formatPercent(c.ctr)} CTR</span>
              </div>
              <p className="text-slate-600">{c.description}</p>
              <p className="text-slate-500">
                {c.campaign_name} · {c.creative_type} · ROAS {formatRoas(c.roas)} · Length:{' '}
                {c.char_length} chars
              </p>
            </div>
          ))}
        </div>
      </div>

      {/* Format CTR Comparison + Keyword Frequency */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card-surface p-5">
          <h3 className="text-sm font-bold text-slate-900 mb-3">
            Creative Format CTR Comparison
          </h3>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={creative_type_comparison}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="creative_type" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="ctr" name="CTR (%)" fill="#7c3aed" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card-surface p-5 space-y-4">
          <h3 className="text-sm font-bold text-slate-900 flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-indigo-600" />
            Keyword Frequency &amp; Copy Suggestions
          </h3>
          <div className="flex flex-wrap gap-2">
            {keyword_frequency.map((k) => (
              <span
                key={k.keyword}
                className="px-2.5 py-1 rounded-full bg-indigo-50 text-indigo-800 border border-indigo-200 text-xs font-semibold"
              >
                {k.keyword} ({k.count})
              </span>
            ))}
          </div>
          <ul className="space-y-2 text-xs text-slate-700 pt-2 border-t border-slate-100">
            {suggestions.map((s, idx) => (
              <li key={idx} className="flex items-start gap-2">
                <span className="w-1.5 h-1.5 rounded-full bg-purple-600 mt-1.5 shrink-0" />
                <span>{s}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>

      {/* Full Creative Comparison Table */}
      <div className="card-surface overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200">
          <h3 className="text-sm font-bold text-slate-900">
            All Creative Copy Comparison ({creatives.length})
          </h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-600 uppercase text-[11px]">
              <tr>
                <th className="px-4 py-3">Creative Copy</th>
                <th className="px-4 py-3">Type</th>
                <th className="px-4 py-3">Length</th>
                <th className="px-4 py-3">CTAs</th>
                <th className="px-4 py-3">CTR</th>
                <th className="px-4 py-3">Conv.</th>
                <th className="px-4 py-3">ROAS</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {creatives.map((c, idx) => (
                <tr key={idx}>
                  <td className="px-4 py-3 max-w-xs">
                    <p className="font-semibold text-slate-900">{c.creative_text}</p>
                    <p className="text-[11px] text-slate-500">{c.campaign_name}</p>
                  </td>
                  <td className="px-4 py-3">{c.creative_type}</td>
                  <td className="px-4 py-3">
                    {c.word_count}w / {c.char_length}c
                  </td>
                  <td className="px-4 py-3">{c.ctas_detected.join(', ') || '—'}</td>
                  <td className="px-4 py-3 font-bold">{formatPercent(c.ctr)}</td>
                  <td className="px-4 py-3">{c.conversions}</td>
                  <td className="px-4 py-3 font-semibold">{formatRoas(c.roas)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Image Upload & Feature Extraction */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <form onSubmit={handleImageUpload} className="card-surface p-5 space-y-3">
          <div className="flex items-center gap-2">
            <Upload className="w-5 h-5 text-indigo-600" />
            <h3 className="text-sm font-bold text-slate-900">
              Upload Advertisement Image
            </h3>
          </div>
          <input
            type="file"
            accept="image/*"
            onChange={(e) => setImgFile(e.target.files?.[0] || null)}
            className="block w-full text-xs text-slate-600 file:mr-3 file:py-1.5 file:px-3 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-indigo-50 file:text-indigo-700"
          />
          <select
            value={selectedCamp}
            onChange={(e) => setSelectedCamp(e.target.value)}
            className="w-full px-3 py-2 text-xs rounded-xl border border-slate-200 bg-white"
          >
            <option value="">Optional: Link to Campaign</option>
            {data.campaigns.map((c) => (
              <option key={c.campaign_id} value={c.campaign_id}>
                {c.campaign_name}
              </option>
            ))}
          </select>
          <button
            type="submit"
            disabled={uploading}
            className="w-full py-2 rounded-xl bg-indigo-600 text-white text-xs font-semibold hover:bg-indigo-700 disabled:opacity-50"
          >
            {uploading ? 'Analyzing Image...' : 'Analyze Ad Image'}
          </button>
          {uploadError && <ErrorBanner message={uploadError} />}
        </form>

        <div className="card-surface p-5 lg:col-span-2 space-y-3">
          <div className="flex items-center gap-2">
            <ImageIcon className="w-5 h-5 text-purple-600" />
            <h3 className="text-sm font-bold text-slate-900">
              Analyzed Image Assets ({data.images.length})
            </h3>
          </div>
          {data.images.length === 0 ? (
            <p className="text-xs text-slate-500 py-6 text-center">
              No advertisement images uploaded yet. Upload a PNG/JPG banner to inspect dimensions, format, file size, brightness, and contrast.
            </p>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              {data.images.map((img) => (
                <div
                  key={img.id}
                  className="p-3.5 rounded-xl bg-slate-50 border border-slate-200 space-y-2 text-xs"
                >
                  <div className="flex items-center gap-3">
                    <img
                      src={`/api/creatives/images/file/${encodeURIComponent(img.filename)}`}
                      alt={img.filename}
                      className="w-16 h-16 object-cover rounded-lg border border-slate-200 bg-white"
                    />
                    <div className="min-w-0">
                      <p className="font-bold text-slate-900 truncate">{img.filename}</p>
                      <p className="text-slate-600">
                        {img.width}×{img.height}px ({img.aspect_ratio}) · {img.image_format}
                      </p>
                      <p className="text-slate-500">
                        Size: {img.file_size_kb} KB · {img.dominant_tone}
                      </p>
                    </div>
                  </div>
                  <div className="flex gap-3 text-[11px] text-slate-600">
                    <span>Brightness: <b>{img.mean_brightness}</b></span>
                    <span>Contrast: <b>{img.color_contrast}</b></span>
                  </div>
                  <ul className="space-y-1 text-[11px] text-slate-600">
                    {img.observations_list.map((o, i) => (
                      <li key={i}>• {o}</li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
