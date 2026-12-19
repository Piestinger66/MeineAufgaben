import { describe, expect, it } from 'vitest';
import type { Bucket, Label, Task, TaskFilter } from './types';
import {
  DEFAULT_VIEW,
  activeFilter,
  filterCount,
  filterTasks,
  isFiltering,
  matchesFilter,
  matchesSearch,
  sortTasks,
  toggled,
  weekRange,
} from './view';

const TODAY = '2026-12-05'; // Samstag

function task(fields: Partial<Task> = {}): Task {
  return {
    id: 1, uid: 'u', plan_id: 1, bucket_id: 1, title: 'Aufgabe', notes: '',
    progress: 'not_started', priority: 'medium', start_date: null, due_date: null,
    sort_order: 0, completed_at: null, label_ids: [], checklist_items: [], links: [], recurrence: null,
    ...fields,
  };
}
const filter = (fields: Partial<TaskFilter> = {}): TaskFilter => ({
  ...DEFAULT_VIEW.filter,
  ...fields,
});

describe('weekRange', () => {
  it.each([
    ['2026-12-05', '2026-11-30', '2026-12-06'], // Samstag
    ['2026-12-06', '2026-11-30', '2026-12-06'], // Sonntag gehört noch dazu
    ['2026-12-07', '2026-12-07', '2026-12-13'], // Montag beginnt neu
    ['2027-01-01', '2026-12-28', '2027-01-03'], // über den Jahreswechsel
  ])('%s', (today, start, end) => {
    expect(weekRange(today)).toEqual({ start, end });
  });
});

describe('matchesFilter', () => {
  it('ohne Filter passt alles', () => {
    expect(matchesFilter(task(), filter(), TODAY)).toBe(true);
  });

  it.each([
    ['overdue', '2026-12-04', true],
    ['overdue', TODAY, false],
    ['today', TODAY, true],
    ['this_week', '2026-11-30', true],
    ['this_week', '2026-12-07', false],
    ['no_date', null, true],
    ['no_date', TODAY, false],
  ] as const)('Fälligkeit %s bei %s → %s', (due, date, expected) => {
    expect(matchesFilter(task({ due_date: date }), filter({ due: [due] }), TODAY)).toBe(expected);
  });

  it('erledigte sind nie überfällig', () => {
    const done = task({ due_date: '2026-12-01', progress: 'completed' });
    expect(matchesFilter(done, filter({ due: ['overdue'] }), TODAY)).toBe(false);
  });

  it('innerhalb einer Gruppe „oder“, zwischen Gruppen „und“', () => {
    const f = filter({ priority: ['urgent', 'important'], label_ids: [7] });
    expect(matchesFilter(task({ priority: 'important', label_ids: [7] }), f, TODAY)).toBe(true);
    expect(matchesFilter(task({ priority: 'important', label_ids: [8] }), f, TODAY)).toBe(false);
    expect(matchesFilter(task({ priority: 'low', label_ids: [7] }), f, TODAY)).toBe(false);
  });

  it('Fortschritt', () => {
    const f = filter({ progress: ['in_progress'] });
    expect(matchesFilter(task({ progress: 'in_progress' }), f, TODAY)).toBe(true);
    expect(matchesFilter(task(), f, TODAY)).toBe(false);
  });
});

describe('matchesSearch', () => {
  it('leer passt immer', () => {
    expect(matchesSearch(task(), '   ')).toBe(true);
  });
  it('Groß/Klein egal, Titel oder Notizen', () => {
    expect(matchesSearch(task({ title: 'Steuer' }), 'steu')).toBe(true);
    expect(matchesSearch(task({ notes: 'Beleg ÄRZTIN' }), 'ärztin')).toBe(true);
  });
  it('alle Wörter müssen vorkommen', () => {
    const t = task({ title: 'Auto Pickerl', notes: 'Werkstatt anrufen' });
    expect(matchesSearch(t, 'pickerl werkstatt')).toBe(true);
    expect(matchesSearch(t, 'pickerl reifen')).toBe(false);
  });
  it('Sonderzeichen sind normale Zeichen (kein Regex)', () => {
    expect(matchesSearch(task({ title: 'a.*b' }), '.*')).toBe(true);
    expect(matchesSearch(task({ title: 'ab' }), '.*')).toBe(false);
  });
});

describe('filterTasks', () => {
  const tasks = [task({ id: 1, title: 'Steuer' }), task({ id: 2, title: 'Garten' })];

  it('ohne Filter und Suche unverändert', () => {
    expect(filterTasks(tasks, filter(), '', TODAY)).toBe(tasks);
  });
  it('Suche blendet aus', () => {
    expect(filterTasks(tasks, filter(), 'steu', TODAY).map((t) => t.id)).toEqual([1]);
  });
  it('gemerkte Aufgaben bleiben sichtbar', () => {
    expect(filterTasks(tasks, filter(), 'steu', TODAY, [2]).map((t) => t.id)).toEqual([1, 2]);
  });
});

describe('Hilfen', () => {
  it('activeFilter wirft unbekannte Bezeichnungen hinaus', () => {
    const labels = [{ id: 3, name: 'A', color: 'blau' }] as Label[];
    expect(activeFilter(filter({ label_ids: [3, 9] }), labels).label_ids).toEqual([3]);
  });
  it('filterCount und isFiltering', () => {
    expect(filterCount(filter({ due: ['today'], priority: ['low', 'urgent'] }))).toBe(3);
    expect(isFiltering(filter(), '  ')).toBe(false);
    expect(isFiltering(filter(), 'x')).toBe(true);
    expect(isFiltering(filter({ progress: ['completed'] }), '')).toBe(true);
  });
  it('toggled', () => {
    expect(toggled([1, 2], 2)).toEqual([1]);
    expect(toggled([1], 2)).toEqual([1, 2]);
  });
});

describe('sortTasks', () => {
  const buckets: Bucket[] = [
    { id: 10, name: 'B1', sort_order: 0 },
    { id: 20, name: 'B2', sort_order: 1 },
  ];
  const tasks = [
    task({ id: 1, bucket_id: 20, sort_order: 0, title: 'b', priority: 'low', due_date: '2026-12-10' }),
    task({ id: 2, bucket_id: 10, sort_order: 1, title: 'Ä', priority: 'urgent', due_date: null }),
    task({ id: 3, bucket_id: 10, sort_order: 0, title: 'c', priority: 'medium', due_date: '2026-12-01' }),
  ];
  const ids = (column: Parameters<typeof sortTasks>[1]['column'], direction: 'asc' | 'desc') =>
    sortTasks(tasks, { column, direction }, buckets).map((t) => t.id);

  it('nach Bucket: Bucket-Reihenfolge, darin wie im Board', () => {
    expect(ids('bucket', 'asc')).toEqual([3, 2, 1]);
    expect(ids('bucket', 'desc')).toEqual([1, 3, 2]);
  });
  it('nach Titel deutsch (Ä bei A)', () => {
    expect(ids('title', 'asc')).toEqual([2, 1, 3]);
  });
  it('nach Priorität: dringend zuerst', () => {
    expect(ids('priority', 'asc')).toEqual([2, 3, 1]);
  });
  it('leere Daten immer unten, auch absteigend', () => {
    expect(ids('due_date', 'asc')).toEqual([3, 1, 2]);
    expect(ids('due_date', 'desc')).toEqual([1, 3, 2]);
  });
  it('ändert die Eingabe nicht', () => {
    const before = tasks.map((t) => t.id);
    sortTasks(tasks, { column: 'title', direction: 'asc' }, buckets);
    expect(tasks.map((t) => t.id)).toEqual(before);
  });
});
