import { describe, expect, it } from 'vitest';
import {
  applyBucketOrder,
  checklistCount,
  dueState,
  formatDate,
  formatShortDate,
  orderAfterDrop,
  orderWithTaskOnTop,
  tasksOfBucket,
  todayIso,
  toggleCompleted,
} from './tasks';
import type { Task } from './types';

function task(id: number, fields: Partial<Task> = {}): Task {
  return {
    id,
    uid: `uid-${id}`,
    plan_id: 1,
    bucket_id: 1,
    title: `T${id}`,
    notes: '',
    progress: 'not_started',
    priority: 'medium',
    start_date: null,
    due_date: null,
    sort_order: id,
    completed_at: null,
    label_ids: [],
    checklist_items: [],
    ...fields,
  };
}

describe('tasksOfBucket', () => {
  it('trennt offene und erledigte und sortiert nach Reihenfolge', () => {
    const tasks = [
      task(1, { sort_order: 2 }),
      task(2, { sort_order: 1 }),
      task(3, { progress: 'completed', sort_order: 0 }),
      task(4, { bucket_id: 2 }),
    ];
    const { open, done } = tasksOfBucket(tasks, 1);
    expect(open.map((t) => t.id)).toEqual([2, 1]);
    expect(done.map((t) => t.id)).toEqual([3]);
  });
});

describe('Reihenfolge', () => {
  it('applyBucketOrder setzt Bucket und Position, andere bleiben dieselben Objekte', () => {
    const tasks = [task(1), task(2), task(3, { bucket_id: 2 })];
    const result = applyBucketOrder(tasks, 2, [1, 3]);
    expect(result.find((t) => t.id === 1)).toMatchObject({ bucket_id: 2, sort_order: 0 });
    expect(result.find((t) => t.id === 3)).toMatchObject({ bucket_id: 2, sort_order: 1 });
    expect(result[1]).toBe(tasks[1]);
  });

  it('orderWithTaskOnTop legt die Aufgabe oben in den Ziel-Bucket', () => {
    const tasks = [
      task(1),
      task(2, { bucket_id: 2, sort_order: 0 }),
      task(3, { bucket_id: 2, sort_order: 1, progress: 'completed' }),
    ];
    expect(orderWithTaskOnTop(tasks, 2, 1)).toEqual([1, 2, 3]);
  });

  it('orderWithTaskOnTop im selben Bucket ohne Doppelung', () => {
    expect(orderWithTaskOnTop([task(1), task(2)], 1, 2)).toEqual([2, 1]);
  });

  it('orderAfterDrop hängt erledigte hinter die offenen', () => {
    expect(orderAfterDrop([5, 4], [task(9, { progress: 'completed' })])).toEqual([5, 4, 9]);
  });
});

describe('Datum', () => {
  it('todayIso nimmt die Ortszeit, nicht UTC', () => {
    expect(todayIso(new Date(2026, 0, 5, 23, 30))).toBe('2026-01-05');
  });

  it('formatiert deutsch', () => {
    expect(formatDate('2026-12-24')).toBe('24.12.2026');
    expect(formatShortDate('2026-12-24')).toBe('24.12.');
  });

  it.each([
    ['2026-12-04', 'not_started', 'overdue'],
    ['2026-12-05', 'in_progress', 'today'],
    ['2026-12-06', 'not_started', null],
    ['2026-12-04', 'completed', null],
    [null, 'not_started', null],
  ] as const)('dueState(%s, %s) = %s', (due, progress, expected) => {
    expect(dueState({ due_date: due, progress }, '2026-12-05')).toBe(expected);
  });
});

describe('Kleinkram', () => {
  it('zählt die Checkliste', () => {
    const t = task(1, {
      checklist_items: [
        { id: 1, text: 'a', done: true },
        { id: 2, text: 'b', done: false },
      ],
    });
    expect(checklistCount(t)).toEqual({ done: 1, total: 2 });
  });

  it('schaltet erledigt um', () => {
    expect(toggleCompleted('in_progress')).toBe('completed');
    expect(toggleCompleted('completed')).toBe('not_started');
  });
});
