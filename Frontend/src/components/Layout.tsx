import { AppShell, Group, Title, Button, Container, Text, Box } from '@mantine/core';
import { NavLink, Outlet, useLocation } from 'react-router-dom';
import { HealthBadge } from './HealthBadge';

const navItems = [
  { label: 'Новая проверка', path: '/new' },
  { label: 'История', path: '/runs' },
  { label: 'Каталог таблиц', path: '/tables' },
];

export const Layout = () => {
  const location = useLocation();

  return (
    <AppShell header={{ height: 70 }} padding="md" bg="gray.0">
      <AppShell.Header
        style={{
          background: 'linear-gradient(135deg, #1a1b1e 0%, #2c2e33 100%)',
          borderBottom: 'none',
          boxShadow: '0 4px 20px rgba(0,0,0,0.1)',
        }}
      >
        <Group h="100%" px="xl" justify="space-between" wrap="nowrap">
          
          {/* Логотип и статус */}
          <Group gap="md">
            <Box
              style={{
                background: 'linear-gradient(135deg, #4dabf7, #3b5bdb)',
                width: 40, height: 40, borderRadius: 10,
                display: 'flex', alignItems: 'center', justifyContent: 'center',
                color: 'white', fontWeight: 900, fontSize: 20,
                boxShadow: '0 4px 12px rgba(59, 91, 219, 0.4)'
              }}
            >
              R
            </Box>
            <div>
              <Title order={3} c="white" lh={1} style={{ letterSpacing: '0.5px' }}>
                Risk Validation
              </Title>
              <Text size="xs" c="gray.5">Проверка выгрузок RR & KRS</Text>
            </div>
            <Box ml="md">
              <HealthBadge />
            </Box>
          </Group>
          
          {/* Навигация */}
          <Group gap="lg" h="100%" align="stretch">
            {navItems.map((item) => {
              const isActive = location.pathname.startsWith(item.path);
              
              return (
                <Button
                  key={item.path}
                  component={NavLink}
                  to={item.path}
                  variant="transparent" // Убираем серый фон Mantine
                  h="100%"
                  px="md"
                  styles={{
                    root: {
                      position: 'relative',
                      color: isActive ? 'white' : '#909296', // Белый если активен, серый если нет
                      fontWeight: isActive ? 600 : 500,
                      fontSize: '15px',
                      borderBottom: isActive ? '3px solid #4dabf7' : '3px solid transparent', // Подсветка снизу
                      borderRadius: 0, // Убираем скругления, чтобы линия была ровной
                      transition: 'all 0.2s ease',
                      '&:hover': {
                        color: 'white', // Текст становится белым
                        backgroundColor: 'rgba(255, 255, 255, 0.05)', // Едва заметный фон при ховере
                      },
                    },
                  }}
                >
                  {item.label}
                </Button>
              );
            })}
          </Group>

        </Group>
      </AppShell.Header>
      
      <AppShell.Main>
        <Container size="lg" py="xl">
          <Outlet />
        </Container>
      </AppShell.Main>
    </AppShell>
  );
};