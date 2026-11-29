import { Badge } from '@mantine/core';
import type { Priority } from '../types/api';
import { getPriorityColor } from '../utils/status';

export const PriorityBadge = ({ priority }: { priority: Priority }) => (
  <Badge color={getPriorityColor(priority)} variant="outline" size="sm">
    {priority}
  </Badge>
);