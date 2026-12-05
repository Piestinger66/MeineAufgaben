// Filtern, Suchen und Sortieren der Aufgaben eines Plans – reine Logik, ohne Oberfläche.
// Läuft im Frontend: Alle Aufgaben des Plans sind ohnehin geladen.
import { dueState, PRIORITY_ORDER, PROGRESS_ORDER, todayIso } from './tasks';
import type { Bucket, DueFilter, Label, PlanView, Task, TaskFilter, TaskSort } from './types';

export const DUE_FILTERS: readonly DueFilter[] = ['overdue', 'today', 'this_week', 'no_date'];

export const DEFAULT_VIEW: PlanView = {
  view: 'board',
  sort: { column: 'bucket', direction: 'asc' },
  filter: { due: [], priority: [], progress: [], label_ids: [] },
};

/** Montag bis Sonntag der Woche von `today` (JJJJ-MM-TT, Ortszeit). */
export function weekRange(today: string): { start: string; end: string } {
  const [year, month, day] = today.split('-').map(Number);
  const sinceMonday = (new Date(year, month - 1, day).getDay() + 6) % 7;
  return {
    start: todayIso(new Date(year, month - 1, day - sinceMonday)),
    end: todayIso(new Date(year, month - 1, day - sinceMonday + 6)),
  };
}

function matchesDue(task: Task, due: DueFilter, today: string): boolean {
  switch (due) {
    case 'overdue':
      return dueState(task, today) === 'overdue';
    case 'today':
      return task.due_date === today;
    case 'this_week': {
      const { start, end } = weekRange(today);
      return task.due_date !== null && task.due_date >= start && task.due_date <= end;
    }
    case 'no_date':
      return task.due_date === null;
  }
}

/** Innerhalb einer Gruppe „oder“, zwischen den Gruppen „und“; leere Gruppe = egal. */
export function matchesFilter(task: Task, filter: TaskFilter, today: string): boolean {
  return (
    (filter.due.length === 0 || filter.due.some((due) => matchesDue(task, due, today))) &&
    (filter.priority.length === 0 || filter.priority.includes(task.priority)) &&
    (filter.progress.length === 0 || filter.progress.includes(task.progress)) &&
    (filter.label_ids.length === 0 || filter.label_ids.some((id) => task.label_ids.includes(id)))
  );
}

const normalize = (text: string) => text.toLocaleLowerCase('de-DE');

/** Alle Wörter der Suche müssen in Titel oder Notizen vorkommen. Kein Regex. */
export function matchesSearch(task: Task, query: string): boolean {
  const words = normalize(query).split(/\s+/).filter(Boolean);
  if (words.length === 0) return true;
  const text = normalize(`${task.title}\n${task.notes}`);
  return words.every((word) => text.includes(word));
}

export function filterCount(filter: TaskFilter): number {
  return filter.due.length + filter.priority.length + filter.progress.length + filter.label_ids.length;
}

export function isFiltering(filter: TaskFilter, query: string): boolean {
  return filterCount(filter) > 0 || query.trim() !== '';
}

/** Gemerkte Bezeichnungen, die es im Plan nicht mehr gibt, zählen nicht. */
export function activeFilter(filter: TaskFilter, labels: Label[]): TaskFilter {
  const known = new Set(labels.map((label) => label.id));
  return { ...filter, label_ids: filter.label_ids.filter((id) => known.has(id)) };
}

/** Sichtbare Aufgaben; `keep` bleibt trotz Filter sichtbar (neu angelegt, gerade geöffnet). */
export function filterTasks(
  tasks: Task[],
  filter: TaskFilter,
  query: string,
  today: string,
  keep: readonly number[] = [],
): Task[] {
  if (!isFiltering(filter, query)) return tasks;
  return tasks.filter(
    (task) =>
      keep.includes(task.id) || (matchesFilter(task, filter, today) && matchesSearch(task, query)),
  );
}

export function toggled<T>(list: readonly T[], value: T): T[] {
  return list.includes(value) ? list.filter((item) => item !== value) : [...list, value];
}

const collator = new Intl.Collator('de', { sensitivity: 'base', numeric: true });

/** Sortierte Kopie. Gleichstand und leere Daten: Reihenfolge wie im Board. */
export function sortTasks(tasks: Task[], sort: TaskSort, buckets: Bucket[]): Task[] {
  const bucketIndex = new Map(buckets.map((bucket, index) => [bucket.id, index]));
  const bucketOf = (task: Task) => bucketIndex.get(task.bucket_id) ?? buckets.length;
  const boardOrder = (a: Task, b: Task) =>
    bucketOf(a) - bucketOf(b) || a.sort_order - b.sort_order || a.id - b.id;
  const sign = sort.direction === 'asc' ? 1 : -1;
  const { column } = sort;

  const compare = (a: Task, b: Task): number => {
    switch (column) {
      case 'bucket':
        return sign * (bucketOf(a) - bucketOf(b));
      case 'title':
        return sign * collator.compare(a.title, b.title);
      case 'progress':
        return sign * (PROGRESS_ORDER.indexOf(a.progress) - PROGRESS_ORDER.indexOf(b.progress));
      case 'priority':
        return sign * (PRIORITY_ORDER.indexOf(a.priority) - PRIORITY_ORDER.indexOf(b.priority));
      case 'start_date':
      case 'due_date': {
        const x = a[column];
        const y = b[column];
        if (x === y) return 0;
        if (x === null) return 1; // leere Daten immer unten
        if (y === null) return -1;
        return sign * (x < y ? -1 : 1);
      }
    }
  };
  return [...tasks].sort((a, b) => compare(a, b) || boardOrder(a, b));
}
