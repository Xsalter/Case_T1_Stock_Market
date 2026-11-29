import type { RunStatus, TableStatus, Severity, Priority } from '../types/api';

export const getRunStatusColor = (status: RunStatus) => {
  switch (status) {
    case 'SUCCESS': return 'green';
    case 'WARNING': return 'yellow';
    case 'ERROR': return 'red';
    case 'RUNNING': return 'blue';
    default: return 'gray';
  }
};

export const getTableStatusColor = (status: TableStatus) => {
  switch (status) {
    case 'OK': return 'green';
    case 'WARNING': return 'yellow';
    case 'ERROR': return 'red';
    default: return 'gray';
  }
};

export const getSeverityColor = (severity: Severity) => {
  switch (severity) {
    case 'ERROR': return 'red';
    case 'WARNING': return 'orange';
    case 'INFO': return 'blue';
    default: return 'gray';
  }
};

export const getPriorityColor = (priority: Priority) => {
  return priority === 'P0' ? 'red' : 'gray';
};