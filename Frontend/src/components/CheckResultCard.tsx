// src/components/CheckResultCard.tsx
import { Paper, Text, Group, Badge, Code, Stack, Box } from '@mantine/core';
import { IconAlertTriangle, IconCheck, IconX } from '@tabler/icons-react';
import type { CheckResult } from '../types/api';
import { getSeverityColor } from '../utils/status';

export const CheckResultCard = ({ check }: { check: CheckResult }) => {
  const isFail = check.status === 'FAIL';
  
  if (!isFail) return null; // Показываем только упавшие проверки

  return (
    <Paper
      p="sm"
      radius="md"
      withBorder
      bg={check.severity === 'ERROR' ? 'red.0' : 'orange.0'}
      style={{ borderLeft: `4px solid var(--mantine-color-${getSeverityColor(check.severity)}-6)` }}
    >
      <Group justify="space-between" mb="xs">
        <Group gap="xs">
          <IconX size={16} color={`var(--mantine-color-${getSeverityColor(check.severity)}-6)`} />
          <Text fw={600} size="sm">{check.message}</Text>
        </Group>
        <Badge color={getSeverityColor(check.severity)} variant="filled" size="sm">
          {check.code}
        </Badge>
      </Group>

      <Text size="xs" c="dimmed" mb="xs">
        Провалено строк: <strong>{check.failed_rows}</strong>
      </Text>

      {check.examples.length > 0 && (
        <Box mt="xs">
          <Text size="xs" fw={600} mb={4}>Примеры плохих строк:</Text>
          <Stack gap={4}>
            {check.examples.map((ex, idx) => (
              <Code key={idx} block style={{ fontSize: '11px', whiteSpace: 'pre-wrap' }}>
                {ex}
              </Code>
            ))}
          </Stack>
        </Box>
      )}
    </Paper>
  );
};