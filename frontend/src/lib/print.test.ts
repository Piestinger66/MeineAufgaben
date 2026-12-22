import { describe, expect, it } from 'vitest';
import { offersCompleted, printDocument, type PrintSource } from './print';
import type { Task } from './types';

const task = (id: number, fields: Partial<Task> = {}) =>
  ({
    id, plan_id: 1, bucket_id: 1, title: `A${id}`, progress: 'not_started', priority: 'medium',
    due_date: null, sort_order: id, label_ids: [], ...fields,
  }) as Task;

const source = (fields: Partial<PrintSource> = {}): PrintSource => {
  const tasks = fields.tasks ?? [];
  return {
    kind: 'board', title: 'Haushalt', today: '2026-12-22', tasks, all: tasks, filtering: false,
    buckets: [
      { id: 1, name: 'Zu erledigen', sort_order: 0 },
      { id: 2, name: 'Leer', sort_order: 1 },
      { id: 3, name: 'In Arbeit', sort_order: 2 },
    ],
    planNames: new Map([[1, 'Haushalt'], [2, 'Garten']]),
    labelNames: new Map([[7, 'Steuer'], [8, 'Amt']]),
    ...fields,
  };
};

const outline = (s: PrintSource, completed = false) =>
  printDocument(s, completed).sections.map((x) => [x.title, x.rows.map((r) => r.task.id)]);

describe('Board', () => {
  const tasks = [
    task(1, { sort_order: 1 }),
    task(2, { sort_order: 0 }),
    task(3, { bucket_id: 3 }),
    task(4, { progress: 'completed', sort_order: 0 }),
  ];
  it('gliedert nach Buckets, ohne leere und ohne erledigte', () => {
    expect(outline(source({ tasks }))).toEqual([['Zu erledigen', [2, 1]], ['In Arbeit', [3]]]);
  });
  it('stellt erledigte ans Ende ihres Buckets', () => {
    expect(outline(source({ tasks }), true)).toEqual([
      ['Zu erledigen', [2, 1, 4]], ['In Arbeit', [3]],
    ]);
  });
  it('braucht keine Spalte für den Bucket', () => {
    expect(printDocument(source({ tasks }), false).placeLabel).toBeNull();
  });
});

describe('Liste', () => {
  it('behält die Sortierung und nennt den Bucket', () => {
    const tasks = [task(5, { bucket_id: 3 }), task(1)];
    const doc = printDocument(source({ kind: 'list', tasks }), false);
    expect(doc.placeLabel).toBe('Bucket');
    expect(doc.sections).toHaveLength(1);
    expect(doc.sections[0].title).toBeNull();
    expect(doc.sections[0].rows.map((r) => [r.task.id, r.place])).toEqual([
      [5, 'In Arbeit'], [1, 'Zu erledigen'],
    ]);
  });
});

describe('Übersicht', () => {
  const tasks = [
    task(1), task(2, { due_date: '2026-12-01', plan_id: 2 }),
    task(3, { due_date: '2026-12-22', progress: 'completed' }),
  ];
  const overview = source({ kind: 'overview', tasks, buckets: [] });
  it('gliedert nach Fälligkeit und nennt den Plan', () => {
    expect(outline(overview)).toEqual([['Überfällig', [2]], ['Ohne Datum', [1]]]);
    expect(printDocument(overview, false).sections[0].rows[0].place).toBe('Garten');
  });
  it('druckt nie erledigte, auch nicht hier abgehakte', () => {
    expect(offersCompleted(overview)).toBe(false);
    expect(printDocument(overview, true).count).toBe(2);
  });
});

it('nennt Bezeichnungen als Text, unbekannte nicht', () => {
  const doc = printDocument(source({ tasks: [task(1, { label_ids: [7, 99, 8] })] }), false);
  expect(doc.sections[0].rows[0].labels).toBe('Steuer, Amt');
});

describe('Anzahl', () => {
  const all = [task(1), task(2), task(3, { progress: 'completed' })];
  it('zählt gefiltert nur, was die Häkchen zulassen', () => {
    const s = source({ tasks: [all[0], all[2]], all, filtering: true });
    expect(printDocument(s, false).filtered).toEqual({ shown: 1, total: 2 });
    expect(printDocument(s, true).filtered).toEqual({ shown: 2, total: 3 });
  });
  it('ohne Filter kein Hinweis, ohne Aufgaben 0', () => {
    expect(printDocument(source({ tasks: all }), false).filtered).toBeNull();
    expect(printDocument(source(), true).count).toBe(0);
  });
});
