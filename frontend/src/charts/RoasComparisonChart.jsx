import React from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

const COLORS = ['#2563eb', '#7c3aed', '#f43f5e', '#10b981', '#f59e0b'];

export default function RoasComparisonChart({ campaigns = [] }) {
  const chartData = campaigns.map((c) => ({
    name: c.campaign_name.replace(' Campaign', ''),
    roas: Number(c.overall_roas || 0),
    recentRoas: Number(c.recent_roas || 0),
  }));

  return (
    <div className="card-surface p-5">
      <div className="mb-4">
        <h3 className="text-sm font-bold text-slate-900">
          ROAS Comparison by Campaign
        </h3>
        <p className="text-xs text-slate-500">
          Observed Return on Ad Spend across active campaigns
        </p>
      </div>
      <div className="h-64">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={chartData} layout="vertical" margin={{ left: 10, right: 20 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis type="number" tick={{ fontSize: 11, fill: '#64748b' }} />
            <YAxis
              type="category"
              dataKey="name"
              width={130}
              tick={{ fontSize: 11, fill: '#334155', fontWeight: 600 }}
            />
            <Tooltip
              formatter={(val) => [`${Number(val).toFixed(2)}x`, 'ROAS']}
              contentStyle={{
                borderRadius: '12px',
                border: '1px solid #e2e8f0',
                fontSize: '12px',
              }}
            />
            <Bar dataKey="roas" name="Overall ROAS" radius={[0, 8, 8, 0]} barSize={24}>
              {chartData.map((_, idx) => (
                <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
