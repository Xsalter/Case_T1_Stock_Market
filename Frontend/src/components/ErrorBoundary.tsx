import { Component } from 'react';
import type { ErrorInfo, ReactNode } from 'react';
import { Alert, Container, Title, Text, Button } from '@mantine/core';

interface Props { children: ReactNode; }
interface State { hasError: boolean; error: Error | null; }

export class ErrorBoundary extends Component<Props, State> {
  public state: State = { hasError: false, error: null };

  public static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error };
  }

  public componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    console.error('Uncaught error:', error, errorInfo);
  }

  public render() {
    if (this.state.hasError) {
      return (
        <Container size="sm" mt="xl">
          <Alert color="red" title="Что-то пошло не так!" icon={<span>💥</span>}>
            <Title order={4} mb="sm">Ошибка рендера компонента</Title>
            <Text style={{ fontFamily: 'monospace' }} mb="md">
              {this.state.error?.message}
            </Text>
            <Button onClick={() => window.location.reload()}>Обновить страницу</Button>
          </Alert>
        </Container>
      );
    }
    return this.props.children;
  }
}