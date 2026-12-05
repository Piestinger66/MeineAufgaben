// Reine Logik rund um Aufgaben – ohne Oberfläche, gut testbar.
import type { Priority, Progress, Task } from './types';

export const PROGRESS_ORDER: readonly Progress[] = ['not_started', 'in_progress', 'completed'];
export const PRIORITY_ORDER: readonly Priority[] = ['urgent', 'important', 'medium', 'low'];

const byOrder = (a: Task, b: Task) => a.sort_order - b.sort_order || a.id - b.id;

/** Aufgaben eines Buckets: offene (ziehbar) und erledigte (eingeklappt), je sortiert. */
export function tasksOfBucket(tasks: Task[], bucketId: number): { open: Task[]; done: Task[] } {
  const inBucket = tasks.filter((t) => t.bucket_id === bucketId).sort(byOrder);
  return {
    open: inBucket.filter((t) => t.progress !== 'completed'),
    done: inBucket.filter((t) => t.progress === 'completed'),
  };
}

/** Vorwegnahme von PUT /buckets/{id}/task-order (optimistische Aktualisierung). */
export function applyBucketOrder(tasks: Task[], bucketId: number, ids: number[]): Task[] {
  const position = new Map(ids.map((id, index) => [id, index]));
  return tasks.map((t) => {
    const index = position.get(t.id);
    return index === undefined ? t : { ...t, bucket_id: bucketId, sort_order: index };
  });
}

/** Neue Reihenfolge des Ziel-Buckets, wenn eine Aufgabe oben hineinwandert (Panel). */
export function orderWithTaskOnTop(tasks: Task[], bucketId: number, taskId: number): number[] {
  const { open, done } = tasksOfBucket(tasks, bucketId);
  return [taskId, ...[...open, ...done].map((t) => t.id).filter((id) => id !== taskId)];
}

/** Reihenfolge nach Drag & Drop: neue Folge der offenen, die erledigten dahinter. */
export function orderAfterDrop(openIds: number[], done: Task[]): number[] {
  return [...openIds, ...done.map((t) => t.id).filter((id) => !openIds.includes(id))];
}

/** Heute als JJJJ-MM-TT in Ortszeit (toISOString wäre UTC und kippt nachts). */
export function todayIso(now = new Date()): string {
  const pad = (n: number) => String(n).padStart(2, '0');
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
}

export type DueState = 'overdue' | 'today' | null;

/** ISO-Daten lassen sich als Text vergleichen. Erledigte sind nie überfällig. */
export function dueState(task: Pick<Task, 'due_date' | 'progress'>, today: string): DueState {
  if (!task.due_date || task.progress === 'completed') return null;
  if (task.due_date < today) return 'overdue';
  return task.due_date === today ? 'today' : null;
}

/** „2026-12-24“ → „24.12.2026“ */
export function formatDate(iso: string): string {
  const [year, month, day] = iso.split('-');
  return `${day}.${month}.${year}`;
}

/** „2026-12-24“ → „24.12.“ (Karte) */
export function formatShortDate(iso: string): string {
  const [, month, day] = iso.split('-');
  return `${day}.${month}.`;
}

export function checklistCount(task: Pick<Task, 'checklist_items'>): { done: number; total: number } {
  return {
    done: task.checklist_items.filter((item) => item.done).length,
    total: task.checklist_items.length,
  };
}

/** Kreis auf der Karte: erledigt ↔ nicht begonnen. */
export function toggleCompleted(progress: Progress): Progress {
  return progress === 'completed' ? 'not_started' : 'completed';
}
