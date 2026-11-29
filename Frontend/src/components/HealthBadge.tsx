import { Badge, Loader, Tooltip } from '@mantine/core';
import { useQuery } from '@tanstack/react-query';
import { getHealth } from '../api/health';

export const HealthBadge = () => {
  const { data, isLoading, isError } = useQuery({
    queryKey: ['health'],
    queryFn: getHealth,
    refetchInterval: 30_000, // Проверяем каждые 30 секунд
  });

  if (isLoading) return <Loader size="xs" />;

  if (isError) {
    return (
      <Tooltip label="Бэкенд недоступен">
        <Badge color="red" variant="dot">Offline</Badge>
      </Tooltip>
    );
  }

  const isOk = data?.status === 'ok';

  return (
    <Tooltip label={`БД: ${data?.database} | Таблиц: ${data?.tables}`}>
      <Badge color={isOk ? 'green' : 'yellow'} variant="dot">
        {isOk ? 'Online' : 'Degraded'}
      </Badge>
    </Tooltip>
  );
};