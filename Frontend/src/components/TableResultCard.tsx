// src/components/TableResultCard.tsx
import { Accordion, Group, Text, Badge, Stack, Box, Divider } from '@mantine/core';
import { IconTable, IconCheck, IconAlertTriangle } from '@tabler/icons-react';
import type { TableResult } from '../types/api';
import { getTableStatusColor } from '../utils/status';
import { PriorityBadge } from './PriorityBadge';
import { CheckResultCard } from './CheckResultCard';
import { formatPercent } from '../utils/format';

export const TableResultCard = ({ result }: { result: TableResult }) => {
  const isError = result.status === 'ERROR';
  const isWarning = result.status === 'WARNING';

  return (
    <Accordion.Item value={result.table}>
      <Accordion.Control>
        <Group justify="space-between" wrap="nowrap">
          <Group gap="sm">
            <IconTable size={20} color="gray" />
            <Box>
              <Group gap="xs">
                <Text fw={600}>{result.display_name}</Text>
                <Badge size="xs" variant="outline" color="gray">{result.process}</Badge>
                <PriorityBadge priority={result.priority} />
              </Group>
              <Text size="xs" c="dimmed">{result.table}</Text>
            </Box>
          </Group>

          <Group gap="md">
            <Box ta="right">
              <Text size="xs" c="dimmed">Строк</Text>
              <Text size="sm" fw={500}>{result.rows_total}</Text>
            </Box>
            <Badge
              color={getTableStatusColor(result.status)}
              variant="filled"
              size="lg"
              leftSection={
                result.status === 'OK' ? <IconCheck size={12} /> :
                result.status === 'WARNING' ? <IconAlertTriangle size={12} /> :
                <IconAlertTriangle size={12} />
              }
            >
              {result.status}
            </Badge>
          </Group>
        </Group>
      </Accordion.Control>

      <Accordion.Panel>
        <Stack gap="md">
          {/* Инфо о файле и датах */}
          <Group gap="xl" wrap="wrap" p="sm" bg="gray.0" style={{ borderRadius: 8 }}>
            <Box>
              <Text size="xs" c="dimmed">Файл</Text>
              <Text size="sm" style={{ wordBreak: 'break-all' }}>{result.file || 'Не найден'}</Text>
            </Box>
            <Box>
              <Text size="xs" c="dimmed">Бизнес-дата (запрошено / факт)</Text>
              <Text size="sm">
                {result.requested_business_date} / <strong>{result.effective_business_date || '—'}</strong>
              </Text>
            </Box>
            <Box>
              <Text size="xs" c="dimmed">Отклонение строк</Text>
              <Text size="sm" fw={600} c={result.row_count_delta_pct && Math.abs(result.row_count_delta_pct) > 20 ? 'red' : 'dark'}>
                {formatPercent(result.row_count_delta_pct)}
              </Text>
            </Box>
            <Box>
              <Text size="xs" c="dimmed">Проверок (всего / провалено)</Text>
              <Text size="sm">{result.checks_total} / <strong>{result.checks_failed}</strong></Text>
            </Box>
          </Group>

          {/* Ошибки уровня таблицы (например, файл не найден) */}
          {result.error && (
            <Box p="md" bg="red.0" style={{ borderRadius: 8, border: '1px solid var(--mantine-color-red-3)' }}>
              <Group gap="xs" mb="xs">
                <IconAlertTriangle size={20} color="var(--mantine-color-red-6)" />
                <Text size="sm" fw={700} c="red.9">Критическая ошибка</Text>
              </Group>
              <Text size="sm" c="red.9" style={{ fontFamily: 'monospace' }}>
                {result.error}
              </Text>
            </Box>
          )}

          {/* Общие проверки таблицы */}
          {result.checks.filter(c => c.status === 'FAIL').length > 0 && (
            <Box>
              <Text size="sm" fw={600} mb="xs">Ошибки уровня таблицы:</Text>
              <Stack gap="sm">
                {result.checks.filter(c => c.status === 'FAIL').map((check, i) => (
                  <CheckResultCard key={i} check={check} />
                ))}
              </Stack>
            </Box>
          )}

          {/* Ошибки в колонках */}
          {result.columns.filter(c => c.status !== 'OK').length > 0 && (
            <>
              <Divider my="xs" label="Ошибки в колонках" labelPosition="left" />
              <Stack gap="md">
                {result.columns.filter(c => c.status !== 'OK').map((col) => (
                  <Box key={col.name}>
                    <Group gap="xs" mb="xs">
                      <Text fw={600} size="sm">{col.name}</Text>
                      <Badge size="xs" color="gray" variant="outline">{col.dtype}</Badge>
                      <Badge size="xs" color={getTableStatusColor(col.status)}>{col.status}</Badge>
                    </Group>
                    <Stack gap="xs" pl="md">
                      {col.checks.filter(c => c.status === 'FAIL').map((check, i) => (
                        <CheckResultCard key={i} check={check} />
                      ))}
                    </Stack>
                  </Box>
                ))}
              </Stack>
            </>
          )}

          {/* Если таблица OK, показываем зеленое сообщение */}
          {result.status === 'OK' && (
            <Box p="md" bg="green.0" style={{ borderRadius: 8, textAlign: 'center' }}>
              <IconCheck size={24} color="var(--mantine-color-green-6)" />
              <Text c="green.9" fw={500} mt="xs">Все проверки пройдены успешно</Text>
            </Box>
          )}
        </Stack>
      </Accordion.Panel>
    </Accordion.Item>
  );
};