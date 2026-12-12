export function formatCurrency(value, symbol = '₹') {
  const num = Number(value ?? 0);
  if (Number.isNaN(num)) return `${symbol}0`;
  return `${symbol}${num.toLocaleString('en-IN', {
    minimumFractionDigits: 0,
    maximumFractionDigits: 2,
  })}`;
}

export function formatCompactNumber(value) {
  const num = Number(value ?? 0);
  if (Number.isNaN(num)) return '0';
  if (num >= 1_000_000) return `${(num / 1_000_000).toFixed(2)}M`;
  if (num >= 1_000) return `${(num / 1_000).toFixed(1)}K`;
  return num.toLocaleString('en-IN');
}

export function formatPercent(value, decimals = 2) {
  const num = Number(value ?? 0);
  if (Number.isNaN(num)) return '0.00%';
  return `${num.toFixed(decimals)}%`;
}

export function formatRoas(value) {
  const num = Number(value ?? 0);
  if (Number.isNaN(num)) return '0.00x';
  return `${num.toFixed(2)}x`;
}

export function buildDateQueryParams(filterState) {
  const params = new URLSearchParams();
  if (!filterState) return '';
  if (filterState.mode === 'custom' && filterState.startDate && filterState.endDate) {
    params.set('start_date', filterState.startDate);
    params.set('end_date', filterState.endDate);
  } else if (filterState.days) {
    params.set('days', String(filterState.days));
  }
  if (filterState.platform && filterState.platform !== 'All') {
    params.set('platform', filterState.platform);
  }
  if (filterState.campaignId && filterState.campaignId !== 'All') {
    params.set('campaign_id', filterState.campaignId);
  }
  return params.toString();
}
