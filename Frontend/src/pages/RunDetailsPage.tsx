// src/pages/RunDetailsPage.tsx
import { useParams, useNavigate } from 'react-router-dom';
import {
  Title, Text, Group, Paper, SimpleGrid, Button, Accordion, Loader, Center, Alert, Badge, Stack, Box
} from '@mantine/core';
import { IconArrowLeft, IconFileText, IconDownload, IconClock, IconTable, IconCheck, IconAlertTriangle, IconX } from '@tabler/icons-react';
import { useQuery } from '@tanstack/react-query';
import { getRun, getRunReportCsvBlob, getRunReportText } from '../api/runs';
import { StatusBadge } from '../components/StatusBadge';
import { TableResultCard } from '../components/TableResultCard';
import { formatDate, formatDuration } from '../utils/format';
import { notifications } from '@mantine/notifications';

export const RunDetailsPage = () => {
  const { runId } = useParams<{ runId: string }>();
  const navigate = useNavigate();

  const { data: run, isLoading, isError, error } = useQuery({
    queryKey: ['run', runId],
    queryFn: () => getRun(runId!),
    enabled: !!runId,
  });

  const handleDownloadCsv = async () => {
    try {
      const blob = await getRunReportCsvBlob(runId!);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `run_${runId}.csv`;
      a.click();
      window.URL.revokeObjectURL(url);
    } catch (e: any) {
      notifications.show({ title: 'Ошибка', message: e.detail || 'Не удалось скачать CSV', color: 'red' });
    }
  };

  const handleOpenTextReport = async () => {
    try {
      const text = await getRunReportText(runId!);
      const blob = new Blob([text], { type: 'text/plain;charset=utf-8' });
      const url = window.URL.createObjectURL(blob);
      window.open(url, '_blank');
    } catch (e: any) {
      notifications.show({ title: 'Ошибка', message: e.detail || 'Не удалось открыть отчет', color: 'red' });
    }
  };

  if (isLoading) return <Center h={400}><Loader size="xl" /></Center>;
  if (isError) return <Alert color="red" title="Ошибка">{error.message}</Alert>;
  if (!run) return null;

  return (
    <Stack gap="xl">
      {/* Шапка запуска */}
      <Paper p="xl" radius="lg" withBorder shadow="sm">
        <Group justify="space-between" align="flex-start">
          <Box>
            <Button variant="subtle" leftSection={<IconArrowLeft size={16} />} onClick={() => navigate('/runs')} mb="md" size="xs">
              К истории
            </Button>
            <Title order={2} mb="xs">{run.scenario_title}</Title>
            <Group gap="md">
              <Text c="dimmed" size="sm">Бизнес-дата: <strong>{run.business_date}</strong></Text>
              <Text c="dimmed" size="sm">Запущен: {formatDate(run.created_at)}</Text>
              <Text c="dimmed" size="sm">Длительность: {formatDuration(run.summary.duration_ms)}</Text>
            </Group>
          </Box>

          <Group gap="sm">
            <Button variant="outline" leftSection={<IconFileText size={16} />} onClick={handleOpenTextReport}>
              Текстовый отчет
            </Button>
            <Button variant="filled" color="teal" leftSection={<IconDownload size={16} />} onClick={handleDownloadCsv}>
              Скачать CSV
            </Button>
          </Group>
        </Group>
      </Paper>

      {/* Сводка (Карточки) */}
      <SimpleGrid cols={{ base: 2, sm: 4 }} spacing="md">
        <Paper p="md" radius="md" withBorder>
          <Text size="xs" c="dimmed" tt="uppercase" fw={700}>Общий статус</Text>
          <Group mt="xs"><StatusBadge status={run.status} /></Group>
        </Paper>
        <Paper p="md" radius="md" withBorder>
          <Text size="xs" c="dimmed" tt="uppercase" fw={700}>Таблицы</Text>
          <Group gap="xs" mt="xs">
            <Text fw={700} size="xl">{run.summary.tables_total}</Text>
            <Text size="sm" c="green.7" fw={500}>({run.summary.tables_ok} OK)</Text>
            <Text size="sm" c="red.7" fw={500}>({run.summary.tables_error} ERR)</Text>
          </Group>
        </Paper>
        <Paper p="md" radius="md" withBorder>
          <Text size="xs" c="dimmed" tt="uppercase" fw={700}>Проверки</Text>
          <Group gap="xs" mt="xs">
            <Text fw={700} size="xl">{run.summary.checks_total}</Text>
            <Text size="sm" c="red.7" fw={500}>({run.summary.checks_failed} провалено)</Text>
          </Group>
        </Paper>
        <Paper p="md" radius="md" withBorder>
          <Text size="xs" c="dimmed" tt="uppercase" fw={700}>Ошибки / Предупреждения</Text>
          <Group gap="md" mt="xs">
            <Badge color="red" size="lg" variant="light" leftSection={<IconX size={12}/>}>{run.summary.errors}</Badge>
            <Badge color="orange" size="lg" variant="light" leftSection={<IconAlertTriangle size={12}/>}>{run.summary.warnings}</Badge>
          </Group>
        </Paper>
      </SimpleGrid>

      {/* Аккордеон с таблицами */}
      <Box>
        <Title order={3} mb="md">Детализация по таблицам</Title>
        <Accordion 
          variant="separated" 
          radius="md" 
          multiple // <-- Разрешаем открывать несколько таблиц одновременно
          defaultValue={run.results.filter(r => r.status === 'ERROR').map(r => r.table)} // <-- Теперь тип string[]
        >
          {run.results.map((result) => (
            <TableResultCard key={result.table} result={result} />
          ))}
        </Accordion>
      </Box>
    </Stack>
  );
};