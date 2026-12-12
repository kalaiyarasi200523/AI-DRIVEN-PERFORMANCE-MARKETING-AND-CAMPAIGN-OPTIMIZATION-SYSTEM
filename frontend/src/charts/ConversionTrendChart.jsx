import React from 'react';
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

export default function ConversionTrendChart({ data = [] }) {
  return (
    <div className="card-surface p-5">
      <div className="mb-4">
        <h3 className="text-sm font-bold text-slate-900">
          Conversion &amp; CTR Trends
        </h3>
        <p className="text-xs text-slate-500">
          Daily conversion volume alongside click-through rate (%)
        </p>
      </div>
      <div className="h-72">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis dataKey="date" tick={{ fontSize: 11, fill: '#64748b' }} minTickGap={22} />
            <YAxis yAxisId="left" tick={{ fontSize: 11, fill: '#64748b' }} />
            <YAxis
              yAxisId="right"
              orientation="right"
              tick={{ fontSize: 11, fill: '#64748b' }}
            />
            <Tooltip
              contentStyle={{
                borderRadius: '12px',
                border: '1px solid #e2e8f0',
                fontSize: '12px',
              }}
            />
            <Legend wrapperStyle={{ fontSize: '12px' }} />
            <Line
              yAxisId="left"
              type="monotone"
              dataKey="conversions"
              name="Conversions"
              stroke="#7c3aed"
              strokeWidth={2.2}
              dot={false}
            />
            <Line
              yAxisId="right"
              type="monotone"
              dataKey="ctr"
              name="Avg CTR (%)"
              stroke="#10b981"
              strokeWidth={2}
              dot={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
