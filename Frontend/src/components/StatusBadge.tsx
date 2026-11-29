
import { Badge } from '@mantine/core';
import type { RunStatus } from '../types/api';
import { getRunStatusColor } from '../utils/status';

export const StatusBadge = ({ status }: { status: RunStatus }) => (
  <Badge color={getRunStatusColor(status)} variant="filled">
    {status}
  </Badge>
);