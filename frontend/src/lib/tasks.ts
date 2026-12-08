// Reine Logik rund um Aufgaben – ohne Oberfläche, gut testbar.
import { L } from './labels.de';
import type { Priority, Progress, Task, TaskUpdateResult } from './types';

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

/** „2026-12-14“ → „Mo, 14.12.“ (Meldung „Nächste Aufgabe am …“) */
export function formatWeekdayDate(iso: string): string {
  const day = (new Date(`${iso}T00:00:00`).getDay() + 6) % 7;
  return `${L.weekdaysShort[day]}, ${formatShortDate(iso)}`;
}

/** PATCH-Antwort übernehmen: Aufgabe ersetzen, Nachfolgerin anhängen bzw. entfernen und die
 *  passende Meldung liefern. before = Stand vor der Änderung (für „Wiederholung entfernt“). */
export function applyUpdate(
  tasks: Task[],
  result: TaskUpdateResult,
  before: Task | undefined,
): { tasks: Task[]; message: string | null } {
  const { next_task, removed_task_id, series_ended, next_task_skipped, ...task } = result;
  let list = tasks
    .filter((t) => t.id !== removed_task_id)
    .map((t) => (t.id === task.id ? task : t));
  if (next_task && !list.some((t) => t.id === next_task.id)) list = [...list, next_task];
  let message: string | null = null;
  if (next_task?.due_date) message = L.nextTaskCreated(formatWeekdayDate(next_task.due_date));
  else if (series_ended) message = L.seriesEnded;
  else if (next_task_skipped) message = L.nextTaskSkipped;
  else if (before?.recurrence && !task.recurrence && before.due_date && !task.due_date) {
    // Fälligkeit gelöscht → das Backend hat die Wiederholung mit entfernt
    message = L.recurrenceRemoved;
  }
  return { tasks: list, message };
}
