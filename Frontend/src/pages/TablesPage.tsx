// src/pages/TablesPage.tsx
import { useState } from 'react';
import {
  Title, Text, Accordion, Group, Badge, Table, Loader, Center, Alert, Box, Code, Stack
} from '@mantine/core';
import { IconTable, IconSearch } from '@tabler/icons-react';
import { useTables } from '../hooks/useCatalog';
import { PriorityBadge } from '../components/PriorityBadge';
import type { TableInfo } from '../types/api';

export const TablesPage = () => {
  const { data: tables, isLoading, isError, error } = useTables();

  if (isLoading) return <Center h={400}><Loader size="xl" /></Center>;
  if (isError) return <Alert color="red" title="Ошибка">{error.message}</Alert>;
  if (!tables) return null;

  return (
    <Box>
      <Title order={2} mb="xs">Каталог таблиц</Title>
      <Text c="dimmed" mb="xl">
        Список логических таблиц и правил, которые к ним применяются.
      </Text>

      <Accordion variant="separated" radius="md">
        {tables.map((table: TableInfo) => (
          <Accordion.Item key={table.name} value={table.name}>
            <Accordion.Control>
              <Group justify="space-between" wrap="nowrap">
                <Group gap="sm">
                  <IconTable size={20} color="gray" />
                  <Box>
                    <Text fw={600}>{table.title}</Text>
                    <Text size="xs" c="dimmed">{table.name}</Text>
                  </Box>
                </Group>
                <Group gap="xs">
                  <Badge variant="outline" color="blue">{table.process}</Badge>
                  <PriorityBadge priority={table.priority} />
                  <Badge variant="light" color="gray">{table.columns_total} колонок</Badge>
                </Group>
              </Group>
            </Accordion.Control>

            <Accordion.Panel>
              <Stack gap="md">
                {/* Инфо о файле и датах */}
                <Group gap="xl" p="sm" bg="gray.0" style={{ borderRadius: 8 }}>
                  <Box>
                    <Text size="xs" c="dimmed">Маска файла</Text>
                    <Code>{table.file_glob}</Code>
                  </Box>
                  <Box>
                    <Text size="xs" c="dimmed">Бизнес-дата</Text>
                    <Text size="sm">{table.business_date_column} ({table.business_date_mode})</Text>
                  </Box>
                  <Box>
                    <Text size="xs" c="dimmed">Ключи</Text>
                    <Text size="sm">{table.key_columns.join(', ') || '—'}</Text>
                  </Box>
                </Group>

                {/* Таблица с колонками */}
                <Table striped withTableBorder>
                  <Table.Thead>
                    <Table.Tr>
                      <Table.Th>Колонка</Table.Th>
                      <Table.Th>Тип</Table.Th>
                      <Table.Th>Обяз.</Table.Th>
                      <Table.Th>Проверки</Table.Th>
                    </Table.Tr>
                  </Table.Thead>
                  <Table.Tbody>
                    {table.columns.map((col) => (
                      <Table.Tr key={col.name}>
                        <Table.Td><Text size="sm" fw={500}>{col.name}</Text></Table.Td>
                        <Table.Td><Code>{col.dtype}</Code></Table.Td>
                        <Table.Td>
                          {col.required ? (
                            <Badge color="red" variant="light" size="sm">Да</Badge>
                          ) : (
                            <Text size="sm" c="dimmed">—</Text>
                          )}
                        </Table.Td>
                        <Table.Td>
                          {col.checks.length > 0 ? (
                            <Group gap={4}>
                              {col.checks.map((check, idx) => (
                                <Badge key={idx} color="gray" variant="outline" size="xs">
                                  {check.code}
                                </Badge>
                              ))}
                            </Group>
                          ) : (
                            <Text size="sm" c="dimmed">—</Text>
                          )}
                        </Table.Td>
                      </Table.Tr>
                    ))}
                  </Table.Tbody>
                </Table>
              </Stack>
            </Accordion.Panel>
          </Accordion.Item>
        ))}
      </Accordion>
    </Box>
  );
};