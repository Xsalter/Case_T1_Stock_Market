
import { useState, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import { useMutation } from '@tanstack/react-query';
import { createRun } from '../api/runs';
import type { RunCreate } from '../types/api';
import { notifications } from '@mantine/notifications';

export interface FormValues {
  scenario_code: string;
  business_date: string | null;
  tables: string[];
  require_t2: boolean;
}

export const useNewRunForm = () => {
  const navigate = useNavigate();
  
  const [values, setValues] = useState<FormValues>({
    scenario_code: 'full_check',
    business_date: null,
    tables: [],
    require_t2: false,
  });
  
  const [errors, setErrors] = useState<Record<string, string>>({});

  // Мутация для POST /api/runs
  const mutation = useMutation({
    mutationFn: (payload: RunCreate) => createRun(payload),
    onSuccess: (data) => {
      notifications.show({
        title: 'Проверка запущена',
        message: `Сценарий: ${data.scenario_title}`,
        color: 'green',
      });
      // Перекидываем на страницу результата
      navigate(`/runs/${data.run_id}`);
    },
    onError: (err: any) => {
      notifications.show({
        title: 'Ошибка запуска',
        message: err.detail || 'Не удалось запустить проверку',
        color: 'red',
      });
    },
  });

  // Валидация перед отправкой
  const validate = (isCustom: boolean): boolean => {
    const newErrors: Record<string, string> = {};
    
    if (!values.business_date) {
      newErrors.business_date = 'Выберите дату';
    } else {
      const today = new Date();
      today.setHours(0, 0, 0, 0);
      const selected = new Date(values.business_date);
      if (selected > today) {
        newErrors.business_date = 'Дата не может быть в будущем';
      }
    }

    if (isCustom && values.tables.length === 0) {
      newErrors.tables = 'Выберите хотя бы одну таблицу';
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = (isCustom: boolean) => {
    if (!validate(isCustom)) return;

    const payload: RunCreate = {
      scenario_code: values.scenario_code,
      business_date: values.business_date!,
      require_t2: values.require_t2,
    };

    if (isCustom) {
      payload.tables = values.tables;
    }

    mutation.mutate(payload);
  };

  return {
    values,
    setValues,
    errors,
    handleSubmit,
    isPending: mutation.isPending,
  };
};