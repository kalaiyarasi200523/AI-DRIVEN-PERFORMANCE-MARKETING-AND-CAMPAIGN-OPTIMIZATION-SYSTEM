import React from 'react';
import {
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
} from 'recharts';

const PIE_COLORS = ['#2563eb', '#7c3aed', '#f43f5e', '#10b981', '#f59e0b'];

export default function BudgetDistributionChart({
  campaigns = [],
  title = 'Current Budget Distribution',
  valueKey = 'budget',
}) {
  const data = campaigns.map((c) => ({
    name: c.campaign_name,
    value: Number(c[valueKey] || 0),
  }));

  return (
    <div className="card-surface p-5">
      <div className="mb-3">
        <h3 className="text-sm font-bold text-slate-900">{title}</h3>
        <p className="text-xs text-slate-500">
          Share of total marketing budget allocated per campaign
        </p>
      </div>
      <div className="h-64">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={data}
              dataKey="value"
              nameKey="name"
              innerRadius={52}
              outerRadius={84}
              paddingAngle={3}
            >
              {data.map((_, idx) => (
                <Cell key={idx} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
              ))}
            </Pie>
            <Tooltip
              formatter={(val) => [`₹${Number(val).toLocaleString('en-IN')}`, 'Budget']}
              contentStyle={{
                borderRadius: '12px',
                border: '1px solid #e2e8f0',
                fontSize: '12px',
              }}
            />
            <Legend wrapperStyle={{ fontSize: '11px' }} />
          </PieChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
