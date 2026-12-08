// API für Aufgaben und Checklisten.
import type { ChecklistChanges, Task, TaskChanges, TaskUpdateResult } from '../types';
import { request } from './client';

export const listTasks = (planId: number): Promise<Task[]> =>
  request('GET', `/plans/${planId}/tasks`);
export const createTask = (bucketId: number, title: string): Promise<Task> =>
  request('POST', `/buckets/${bucketId}/tasks`, { title });
export const updateTask = (id: number, changes: TaskChanges): Promise<TaskUpdateResult> =>
  request('PATCH', `/tasks/${id}`, changes);
/** keepalive: Das verzögerte Löschen (Rückgängig) wird oft erst beim Schließen abgeschickt. */
export const deleteTask = (id: number): Promise<void> =>
  request('DELETE', `/tasks/${id}`, undefined, { keepalive: true });
/** ids: vollständige neue Reihenfolge des Buckets, auch Aufgaben aus anderen Buckets. */
export const orderBucket = (bucketId: number, ids: number[]): Promise<Task[]> =>
  request('PUT', `/buckets/${bucketId}/task-order`, { ids });

export const addChecklistItem = (taskId: number, text: string): Promise<Task> =>
  request('POST', `/tasks/${taskId}/checklist`, { text });
export const updateChecklistItem = (id: number, changes: ChecklistChanges): Promise<Task> =>
  request('PATCH', `/checklist/${id}`, changes);
export const deleteChecklistItem = (id: number): Promise<Task> =>
  request('DELETE', `/checklist/${id}`);
