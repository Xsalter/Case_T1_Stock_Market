// src/pages/HistoryPage.tsx
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Title, Table, Badge, Group, Text, Loader, Center, Alert,
  Select, Button, Pagination, Box, ActionIcon, Tooltip, Paper
} from '@mantine/core';
import { IconTrash, IconEye, IconRefresh } from '@tabler/icons-react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { listRuns, deleteRun } from '../api/runs';
import { useScenarios } from '../hooks/useCatalog';
import { StatusBadge } from '../components/StatusBadge';
import { formatDate, formatDuration } from '../utils/format';
import { notifications } from '@mantine/notifications';
import type { RunListItem, RunStatus } from '../types/api';

const PAGE_SIZE = 20;

export const HistoryPage = () => {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { data: scenarios } = useScenarios();

  const [page, setPage] = useState(1);
  const [statusFilter, setStatusFilter] = useState<RunStatus | null>(null);
  const [scenarioFilter, setScenarioFilter] = useState<string | null>(null);

  const { data: runs, isLoading, isError, error, refetch } = useQuery({
    queryKey: ['runs', statusFilter, scenarioFilter],
    queryFn: () => listRuns({
      limit: 100, // берем больше, пагинируем на клиенте
      status: statusFilter ?? undefined,
      scenario_code: scenarioFilter ?? undefined,
    }),
  });

  const deleteMutation = useMutation({
    mutationFn: deleteRun,
    onSuccess: () => {
      notifications.show({ title: 'Удалено', message: 'Запуск удален', color: 'green' });
      queryClient.invalidateQueries({ queryKey: ['runs'] });
    },
    onError: (err: any) => {
      notifications.show({ title: 'Ошибка', message: err.detail || 'Не удалось удалить', color: 'red' });
    },
  });

  if (isLoading) return <Center h={400}><Loader size="xl" /></Center>;
  if (isError) return <Alert color="red" title="Ошибка">{error.message}</Alert>;

  const allRuns = runs || [];
  const paginatedRuns = allRuns.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);
  const totalPages = Math.ceil(allRuns.length / PAGE_SIZE);

  return (
    <Box>
      <Group justify="space-between" mb="lg">
        <Title order={2}>История запусков</Title>
        <Button variant="light" leftSection={<IconRefresh size={16} />} onClick={() => refetch()}>
          Обновить
        </Button>
      </Group>

      {/* Фильтры */}
      <Paper p="md" withBorder mb="md" radius="md">
        <Group gap="md">
          <Select
            placeholder="Все статусы"
            data={[
              { value: 'SUCCESS', label: 'SUCCESS' },
              { value: 'WARNING', label: 'WARNING' },
              { value: 'ERROR', label: 'ERROR' },
              { value: 'RUNNING', label: 'RUNNING' },
            ]}
            value={statusFilter}
            onChange={(v) => { setStatusFilter(v as RunStatus | null); setPage(1); }}
            clearable
            w={200}
          />
          <Select
            placeholder="Все сценарии"
            data={scenarios?.map(s => ({ value: s.code, label: s.title })) || []}
            value={scenarioFilter}
            onChange={(v) => { setScenarioFilter(v); setPage(1); }}
            clearable
            w={250}
          />
          <Text size="sm" c="dimmed">Найдено: {allRuns.length}</Text>
        </Group>
      </Paper>

      {/* Таблица */}
      <Table striped highlightOnHover withTableBorder>
        <Table.Thead>
          <Table.Tr>
            <Table.Th>Дата</Table.Th>
            <Table.Th>Сценарий</Table.Th>
            <Table.Th>Бизнес-дата</Table.Th>
            <Table.Th>Статус</Table.Th>
            <Table.Th>Длительность</Table.Th>
            <Table.Th ta="right">Действия</Table.Th>
          </Table.Tr>
        </Table.Thead>
        <Table.Tbody>
          {paginatedRuns.map((run: RunListItem) => (
            <Table.Tr key={run.run_id}>
              <Table.Td>{formatDate(run.created_at)}</Table.Td>
              <Table.Td>{run.scenario_title}</Table.Td>
              <Table.Td>{run.business_date}</Table.Td>
              <Table.Td><StatusBadge status={run.status} /></Table.Td>
              <Table.Td>{formatDuration(run.summary.duration_ms)}</Table.Td>
              <Table.Td>
                <Group gap="xs" justify="flex-end">
                  <Tooltip label="Открыть">
                    <ActionIcon variant="subtle" onClick={() => navigate(`/runs/${run.run_id}`)}>
                      <IconEye size={18} />
                    </ActionIcon>
                  </Tooltip>
                  <Tooltip label="Удалить">
                    <ActionIcon
                      variant="subtle"
                      color="red"
                      loading={deleteMutation.isPending && deleteMutation.variables === run.run_id}
                      onClick={() => {
                        if (window.confirm('Удалить этот запуск?')) {
                          deleteMutation.mutate(run.run_id);
                        }
                      }}
                    >
                      <IconTrash size={18} />
                    </ActionIcon>
                  </Tooltip>
                </Group>
              </Table.Td>
            </Table.Tr>
          ))}
        </Table.Tbody>
      </Table>

      {totalPages > 1 && (
        <Group justify="center" mt="md">
          <Pagination total={totalPages} value={page} onChange={setPage} />
        </Group>
      )}

      {allRuns.length === 0 && (
        <Text ta="center" c="dimmed" mt="xl">Запусков пока нет</Text>
      )}
    </Box>
  );
};