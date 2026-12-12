import React from 'react';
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

export default function PlatformComparisonChart({ platforms = [] }) {
  return (
    <div className="card-surface p-5">
      <div className="mb-4">
        <h3 className="text-sm font-bold text-slate-900">
          Platform Performance Comparison
        </h3>
        <p className="text-xs text-slate-500">
          Google Ads vs Meta Ads spend, revenue, and ROAS
        </p>
      </div>
      <div className="h-64">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={platforms}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis dataKey="platform" tick={{ fontSize: 12, fill: '#334155', fontWeight: 600 }} />
            <YAxis tick={{ fontSize: 11, fill: '#64748b' }} />
            <Tooltip
              contentStyle={{
                borderRadius: '12px',
                border: '1px solid #e2e8f0',
                fontSize: '12px',
              }}
            />
            <Legend wrapperStyle={{ fontSize: '12px' }} />
            <Bar dataKey="total_ad_spend" name="Ad Spend (₹)" fill="#2563eb" radius={[6, 6, 0, 0]} />
            <Bar dataKey="total_revenue" name="Revenue (₹)" fill="#7c3aed" radius={[6, 6, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
