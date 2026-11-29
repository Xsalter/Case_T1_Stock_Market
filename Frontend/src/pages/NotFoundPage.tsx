import { Title, Text, Button, Container, Group, rem } from '@mantine/core';
import { useNavigate } from 'react-router-dom';
import { IconArrowLeft } from '@tabler/icons-react';

export const NotFoundPage = () => {
  const navigate = useNavigate();

  return (
    <Container size="md" py={rem(80)} ta="center">
      <Title
        order={1}
        size={120}
        fw={900}
        lh={1}
        style={{
          background: 'linear-gradient(90deg, var(--mantine-color-blue-6), var(--mantine-color-cyan-6))',
          WebkitBackgroundClip: 'text',
          WebkitTextFillColor: 'transparent',
        }}
      >
        404
      </Title>
      <Title order={2} mt="md" mb="xs">Страница не найдена</Title>
      <Text c="dimmed" size="lg" mb="xl">
        Возможно, она была удалена или вы ошиблись с адресом.
      </Text>
      <Group justify="center">
        <Button
          variant="light"
          size="md"
          leftSection={<IconArrowLeft size={18} />}
          onClick={() => navigate('/new')}
        >
          Вернуться на главную
        </Button>
      </Group>
    </Container>
  );
};