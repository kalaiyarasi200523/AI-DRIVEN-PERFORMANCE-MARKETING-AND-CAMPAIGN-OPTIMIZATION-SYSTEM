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

export default function AnomalyTimelineChart({ timeline = [], metric = 'ctr' }) {
  // Pivot by date and campaign_name for selected metric
  const byDate = {};
  const campaignNames = new Set();
  const anomalyPoints = [];

  for (const row of timeline) {
    campaignNames.add(row.campaign_name);
    if (!byDate[row.date]) {
      byDate[row.date] = { date: row.date };
    }
    byDate[row.date][row.campaign_name] = row[metric];
    if (row.is_anomaly) {
      anomalyPoints.push(row);
    }
  }

  const chartData = Object.values(byDate);
  const colors = ['#2563eb', '#7c3aed', '#f43f5e', '#10b981'];

  return (
    <div className="card-surface p-5">
      <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
        <div>
          <h3 className="text-sm font-bold text-slate-900">
            Interactive Anomaly Timeline ({metric.toUpperCase()})
          </h3>
          <p className="text-xs text-slate-500">
            Campaign trajectories monitored by Isolation Forest ({anomalyPoints.length} flagged points)
          </p>
        </div>
      </div>
      <div className="h-72">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={chartData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis dataKey="date" tick={{ fontSize: 11, fill: '#64748b' }} minTickGap={22} />
            <YAxis tick={{ fontSize: 11, fill: '#64748b' }} />
            <Tooltip
              contentStyle={{
                borderRadius: '12px',
                border: '1px solid #e2e8f0',
                fontSize: '12px',
              }}
            />
            <Legend wrapperStyle={{ fontSize: '12px' }} />
            {[...campaignNames].map((cname, idx) => (
              <Line
                key={cname}
                type="monotone"
                dataKey={cname}
                stroke={colors[idx % colors.length]}
                strokeWidth={2}
                dot={(props) => {
                  const { cx, cy, payload } = props;
                  const match = anomalyPoints.find(
                    (a) => a.date === payload.date && a.campaign_name === cname
                  );
                  if (!match) return null;
                  return (
                    <circle
                      key={`${cname}-${payload.date}`}
                      cx={cx}
                      cy={cy}
                      r={5}
                      fill="#e11d48"
                      stroke="#ffffff"
                      strokeWidth={1.5}
                    />
                  );
                }}
              />
            ))}
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
