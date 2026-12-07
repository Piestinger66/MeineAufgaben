// Ansicht „Meine Aufgaben“: offene Aufgaben aller Pläne nach Fälligkeit gruppieren – reine Logik.
import { PRIORITY_ORDER } from './tasks';
import type { Task } from './types';
import { weekRange } from './view';

export type DueGroup = 'overdue' | 'today' | 'this_week' | 'later' | 'no_date';
export const DUE_GROUPS: readonly DueGroup[] = ['overdue', 'today', 'this_week', 'later', 'no_date'];

export interface TaskGroup {
  group: DueGroup;
  tasks: Task[];
}

export interface GroupOptions {
  /** Hier abgehakt: bleiben (durchgestrichen) stehen, bis man die Ansicht verlässt. */
  keep?: readonly number[];
  /** Aufgabe im offenen Panel: zählt mit ihrem Datum beim Öffnen, damit sie beim Tippen
   *  nicht in eine andere Gruppe springt. */
  frozen?: { id: number; due: string | null } | null;
}

/** „Diese Woche“ heißt wie beim Filter: nach heute bis einschließlich Sonntag. ISO-Daten
 *  lassen sich als Text vergleichen. */
export function dueGroup(due: string | null, today: string): DueGroup {
  if (due === null) return 'no_date';
  if (due < today) return 'overdue';
  if (due === today) return 'today';
  return due <= weekRange(today).end ? 'this_week' : 'later';
}

function compareDue(a: string | null, b: string | null): number {
  if (a === b) return 0;
  if (a === null) return 1;
  if (b === null) return -1;
  return a < b ? -1 : 1;
}

export function groupByDue(
  tasks: readonly Task[],
  today: string,
  { keep = [], frozen = null }: GroupOptions = {},
): TaskGroup[] {
  const due = (task: Task) => (frozen?.id === task.id ? frozen.due : task.due_date);
  const compare = (a: Task, b: Task) =>
    compareDue(due(a), due(b)) ||
    PRIORITY_ORDER.indexOf(a.priority) - PRIORITY_ORDER.indexOf(b.priority) ||
    a.title.localeCompare(b.title, 'de-DE') ||
    a.id - b.id;

  const byGroup = new Map<DueGroup, Task[]>(DUE_GROUPS.map((group) => [group, []]));
  for (const task of tasks) {
    const shown = task.progress !== 'completed' || keep.includes(task.id) || frozen?.id === task.id;
    if (shown) byGroup.get(dueGroup(due(task), today))!.push(task);
  }
  return DUE_GROUPS.map((group) => ({ group, tasks: byGroup.get(group)!.sort(compare) })).filter(
    (entry) => entry.tasks.length > 0,
  );
}
