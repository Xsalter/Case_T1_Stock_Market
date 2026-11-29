// src/utils/format.ts
import dayjs from 'dayjs';

export const formatDate = (isoString: string | null) => {
  if (!isoString) return '—';
  return dayjs(isoString).format('DD.MM.YYYY HH:mm:ss');
};

export const formatDuration = (ms: number) => {
  if (ms < 1000) return `${ms} мс`;
  return `${(ms / 1000).toFixed(2)} сек`;
};

export const formatPercent = (val: number | null) => {
  if (val === null) return '—';
  return `${val > 0 ? '+' : ''}${val.toFixed(1)}%`;
};