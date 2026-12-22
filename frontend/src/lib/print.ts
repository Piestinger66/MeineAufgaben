// Drucken (Plan 15): Was steht in welcher Gliederung auf dem Papier? Reine Logik.
import { L } from './labels.de';
import { groupByDue } from './myTasks';
import { tasksOfBucket } from './tasks';
import type { Bucket, Task } from './types';

/** Was gerade auf dem Bildschirm steht. */
export interface PrintSource {
  kind: 'board' | 'list' | 'overview';
  title: string;
  /** JJJJ-MM-TT */
  today: string;
  /** sichtbare Aufgaben (nach Suche und Filter), bei der Liste schon sortiert */
  tasks: readonly Task[];
  /** ohne Suche und Filter, für „5 von 12“ */
  all: readonly Task[];
  filtering: boolean;
  /** Board und Liste */
  buckets: readonly Bucket[];
  /** Übersicht: Planname je Plan */
  planNames: ReadonlyMap<number, string>;
  labelNames: ReadonlyMap<number, string>;
}

export interface PrintRow {
  task: Task;
  /** Bucket (Liste) bzw. Plan (Übersicht); beim Board leer, dort ist er die Überschrift */
  place: string;
  labels: string;
}

export interface PrintSection {
  /** null = ohne Überschrift (Liste) */
  title: string | null;
  rows: PrintRow[];
}

export interface PrintDocument {
  title: string;
  /** Überschrift der Spalte `place`; null = keine Spalte */
  placeLabel: string | null;
  sections: PrintSection[];
  count: number;
  /** null = ungefiltert */
  filtered: { shown: number; total: number } | null;
}

/** Die Übersicht kennt nur offene Aufgaben: Dort gibt es keine erledigten zur Wahl. */
export const offersCompleted = (source: PrintSource): boolean => source.kind !== 'overview';

export function printDocument(source: PrintSource, withCompleted: boolean): PrintDocument {
  const completed = withCompleted && offersCompleted(source);
  const printed = (task: Task) => completed || task.progress !== 'completed';
  const tasks = source.tasks.filter(printed);
  const bucketNames = new Map(source.buckets.map((bucket) => [bucket.id, bucket.name]));

  const place = (task: Task): string => {
    if (source.kind === 'list') return bucketNames.get(task.bucket_id) ?? '';
    if (source.kind === 'overview') return source.planNames.get(task.plan_id) ?? '';
    return '';
  };
  const row = (task: Task): PrintRow => ({
    task,
    place: place(task),
    labels: task.label_ids.flatMap((id) => source.labelNames.get(id) ?? []).join(', '),
  });

  const sections = groups(source, tasks)
    .filter((group) => group.tasks.length > 0)
    .map((group) => ({ title: group.title, rows: group.tasks.map(row) }));
  const count = sections.reduce((sum, section) => sum + section.rows.length, 0);
  return {
    title: source.title,
    placeLabel: { board: null, list: L.bucket, overview: L.plan }[source.kind],
    sections,
    count,
    filtered: source.filtering ? { shown: count, total: source.all.filter(printed).length } : null,
  };
}

function groups(source: PrintSource, tasks: Task[]): { title: string | null; tasks: Task[] }[] {
  switch (source.kind) {
    case 'board':
      return source.buckets.map((bucket) => {
        const { open, done } = tasksOfBucket(tasks, bucket.id);
        return { title: bucket.name, tasks: [...open, ...done] };
      });
    case 'list':
      return [{ title: null, tasks }];
    case 'overview':
      return groupByDue(tasks, source.today).map((entry) => ({
        title: L.dueGroups[entry.group],
        tasks: entry.tasks,
      }));
  }
}
