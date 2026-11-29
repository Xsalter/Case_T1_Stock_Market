
import { useQuery } from '@tanstack/react-query';
import { listScenarios, listTables } from '../api/catalog';

export const useScenarios = () => {
  return useQuery({
    queryKey: ['scenarios'],
    queryFn: listScenarios,
    staleTime: 5 * 60 * 1000,
  });
};

export const useTables = () => {
  return useQuery({
    queryKey: ['tables'],
    queryFn: listTables,
    staleTime: 5 * 60 * 1000,
  });
};