// API für Aufgaben, Checklisten und Links.
import type {
  ChecklistChanges,
  LinkInput,
  Task,
  TaskChanges,
  TaskUpdateResult,
  TransferTarget,
} from '../types';
import { request } from './client';

export const listTasks = (planId: number): Promise<Task[]> =>
  request('GET', `/plans/${planId}/tasks`);
export const createTask = (bucketId: number, title: string): Promise<Task> =>
  request('POST', `/buckets/${bucketId}/tasks`, { title });
/** Schnellerfassung: erster Bucket des Plans, ganz oben; merkt den Plan als Vorauswahl. */
export const createTaskInPlan = (
  planId: number,
  title: string,
  dueDate: string | null,
): Promise<Task> => request('POST', `/plans/${planId}/tasks`, { title, due_date: dueDate });
export const updateTask = (id: number, changes: TaskChanges): Promise<TaskUpdateResult> =>
  request('PATCH', `/tasks/${id}`, changes);
/** keepalive: Das verzögerte Löschen (Rückgängig) wird oft erst beim Schließen abgeschickt. */
export const deleteTask = (id: number): Promise<void> =>
  request('DELETE', `/tasks/${id}`, undefined, { keepalive: true });
/** Alle erledigten Aufgaben des Plans, unabhängig von Filter und Suche. */
export const deleteCompletedTasks = (planId: number): Promise<void> =>
  request('DELETE', `/plans/${planId}/completed-tasks`);
/** ids: vollständige neue Reihenfolge des Buckets, auch Aufgaben aus anderen Buckets. */
export const orderBucket = (bucketId: number, ids: number[]): Promise<Task[]> =>
  request('PUT', `/buckets/${bucketId}/task-order`, { ids });

export const addChecklistItem = (taskId: number, text: string): Promise<Task> =>
  request('POST', `/tasks/${taskId}/checklist`, { text });
export const updateChecklistItem = (id: number, changes: ChecklistChanges): Promise<Task> =>
  request('PATCH', `/checklist/${id}`, changes);
export const deleteChecklistItem = (id: number): Promise<Task> =>
  request('DELETE', `/checklist/${id}`);

export const addLink = (taskId: number, input: LinkInput): Promise<Task> =>
  request('POST', `/tasks/${taskId}/links`, input);
export const updateLink = (id: number, input: LinkInput): Promise<Task> =>
  request('PATCH', `/links/${id}`, input);
export const deleteLink = (id: number): Promise<Task> => request('DELETE', `/links/${id}`);
/** Öffnet den gespeicherten Link auf diesem PC; der Server prüft das Ziel vorher. */
export const openLink = (id: number): Promise<void> => request('POST', `/links/${id}/open`);
export const moveTask = (id: number, target: TransferTarget): Promise<Task> =>
  request('POST', `/tasks/${id}/move`, target);
/** Offene Kopie; antwortet mit der neuen Aufgabe. */
export const copyTask = (id: number, target: TransferTarget): Promise<Task> =>
  request('POST', `/tasks/${id}/copy`, target);
