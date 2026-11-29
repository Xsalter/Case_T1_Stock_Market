
import {
  Paper, Title, Text, Select, Button, Group, Stack, Switch, MultiSelect,
  Alert, TextInput, Box, Divider, rem
} from '@mantine/core';
import { DatePickerInput } from '@mantine/dates';
import { IconAlertCircle, IconPlayerPlay, IconCalendar } from '@tabler/icons-react';
import { useScenarios, useTables } from '../hooks/useCatalog';
import { useNewRunForm } from '../hooks/useNewRunForm';

export const NewRunPage = () => {
  const { data: scenarios, isLoading: isLoadingScenarios } = useScenarios();
  const { data: tables, isLoading: isLoadingTables } = useTables();
  
  const { values, setValues, errors, handleSubmit, isPending } = useNewRunForm();

  // Находим текущий сценарий, чтобы понять, разрешен ли custom
  const currentScenario = scenarios?.find(s => s.code === values.scenario_code);
  const isCustom = currentScenario?.allow_custom_tables || false;

  if (isLoadingScenarios) return <Text>Загрузка сценариев...</Text>;

  return (
    <Box maw={800} mx="auto">
      <Title order={2} mb="xs">Запуск проверки</Title>
      <Text c="dimmed" mb="xl">
        Выберите сценарий, дату и таблицы для проверки данных.
      </Text>

      <Paper shadow="md" radius="lg" p="xl" withBorder>
        <Stack gap="lg">
          
          {/* Сценарий */}
          <Select
            label="Сценарий проверки"
            description="Набор таблиц, которые будут проверены"
            data={scenarios?.map(s => ({ value: s.code, label: s.title })) || []}
            value={values.scenario_code}
            onChange={(val) => setValues(v => ({ ...v, scenario_code: val || 'full_check' }))}
            allowDeselect={false}
            size="md"
          />

          {/* Описание сценария */}
          {currentScenario && (
            <Alert color="blue" variant="light" title={currentScenario.title} icon={<IconAlertCircle size={16} />}>
              {currentScenario.description}
            </Alert>
          )}

          <Divider my="xs" />

          {/* Дата */}
          <DatePickerInput
            label="Бизнес-дата (t)"
            placeholder="Выберите дату"
            value={values.business_date}
            onChange={(date) => setValues(v => ({ ...v, business_date: date }))}
            leftSection={<IconCalendar size={16} />}
            maxDate={new Date()} // Запрет будущих дат
            error={errors.business_date}
            size="md"
            valueFormat="YYYY-MM-DD"
          />

          {/* Чекбокс t-2 */}
          <Switch
            label="Требовать наличие данных за t-2"
            description="Убедиться, что выгрузка была не только сегодня"
            checked={values.require_t2}
            // Безопасный обработчик: проверяем, что пришло — событие или boolean
            onChange={(eventOrChecked) => {
              const isChecked = typeof eventOrChecked === 'boolean' 
                ? eventOrChecked 
                : eventOrChecked?.currentTarget?.checked;
                
              setValues(v => ({ ...v, require_t2: !!isChecked }));
            }}
            size="md"
            styles={{ track: { cursor: 'pointer' }, label: { cursor: 'pointer' } }}
          />

          {/* Динамический блок для custom */}
          {isCustom && (
            <Box>
              <MultiSelect
                label="Таблицы для проверки"
                description="Выберите конкретные таблицы (только для сценария custom)"
                placeholder="Начните вводить название..."
                data={tables?.map(t => ({ value: t.name, label: `${t.title} (${t.name})` })) || []}
                value={values.tables}
                onChange={(val) => setValues(v => ({ ...v, tables: val }))}
                searchable
                clearable
                error={errors.tables}
                size="md"
                maxDropdownHeight={300}
              />
            </Box>
          )}

          <Divider my="xs" />

          {/* Кнопка */}
          <Group justify="flex-end">
            <Button
              size="lg"
              radius="md"
              leftSection={<IconPlayerPlay size={18} />}
              onClick={() => handleSubmit(isCustom)}
              loading={isPending}
              color="blue"
              style={{ boxShadow: '0 4px 14px rgba(59, 91, 219, 0.3)', cursor: 'pointer' }}
            >
              Запустить проверку
            </Button>
          </Group>
        </Stack>
      </Paper>
    </Box>
  );
};