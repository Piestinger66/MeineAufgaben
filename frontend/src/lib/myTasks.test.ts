import { describe, expect, it } from 'vitest';
import { dueGroup, groupByDue } from './myTasks';
import type { Task } from './types';

const WED = '2026-12-09'; // Mittwoch; Woche Mo 07.12. – So 13.12.

function task(fields: Partial<Task> = {}): Task {
  return {
    id: 1, uid: 'u', plan_id: 1, bucket_id: 1, title: 'Aufgabe', notes: '',
    progress: 'not_started', priority: 'medium', start_date: null, due_date: null,
    sort_order: 0, completed_at: null, label_ids: [], checklist_items: [], links: [], recurrence: null,
    ...fields,
  };
}
const summary = (groups: ReturnType<typeof groupByDue>) =>
  groups.map((g) => [g.group, g.tasks.map((t) => t.id)]);

describe('dueGroup', () => {
  it.each([
    ['2026-12-08', 'overdue'],
    [WED, 'today'],
    ['2026-12-10', 'this_week'],
    ['2026-12-13', 'this_week'], // Sonntag gehört noch dazu
    ['2026-12-14', 'later'], // nächster Montag
    [null, 'no_date'],
  ] as const)('%s → %s', (due, group) => {
    expect(dueGroup(due, WED)).toBe(group);
  });

  it('am Sonntag ist „Diese Woche“ leer, Montag ist „Später“', () => {
    expect(dueGroup('2026-12-14', '2026-12-13')).toBe('later');
  });

  it('über den Jahreswechsel', () => {
    // Mi 30.12.2026 → Woche bis So 03.01.2027
    expect(dueGroup('2027-01-03', '2026-12-30')).toBe('this_week');
    expect(dueGroup('2027-01-04', '2026-12-30')).toBe('later');
  });

  it('über den Monatswechsel', () => {
    // Mo 30.11.2026 → Woche bis So 06.12.2026
    expect(dueGroup('2026-12-06', '2026-11-30')).toBe('this_week');
  });
});

describe('groupByDue', () => {
  it('feste Reihenfolge der Gruppen, leere fehlen', () => {
    const groups = groupByDue(
      [
        task({ id: 1, due_date: null }),
        task({ id: 2, due_date: '2026-12-01' }),
        task({ id: 3, due_date: '2027-02-01' }),
      ],
      WED,
    );
    expect(summary(groups)).toEqual([
      ['overdue', [2]],
      ['later', [3]],
      ['no_date', [1]],
    ]);
  });

  it('sortiert nach Fälligkeit, Priorität, Titel', () => {
    const groups = groupByDue(
      [
        task({ id: 1, due_date: '2027-03-01', priority: 'low', title: 'A' }),
        task({ id: 2, due_date: '2027-02-01', priority: 'low', title: 'Z' }),
        task({ id: 3, due_date: '2027-03-01', priority: 'urgent', title: 'Z' }),
        task({ id: 4, due_date: '2027-03-01', priority: 'low', title: 'Ä' }),
      ],
      WED,
    );
    expect(summary(groups)).toEqual([['later', [2, 3, 1, 4]]]);
  });

  it('erledigte fehlen, außer sie wurden hier abgehakt (keep)', () => {
    const tasks = [
      task({ id: 1, progress: 'completed' }),
      task({ id: 2, progress: 'completed' }),
      task({ id: 3, progress: 'in_progress' }),
    ];
    expect(summary(groupByDue(tasks, WED, { keep: [2] }))).toEqual([['no_date', [2, 3]]]);
  });

  it('abgehakte bleiben in ihrer Gruppe, auch wenn überfällig', () => {
    const tasks = [task({ id: 1, progress: 'completed', due_date: '2026-12-01' })];
    expect(summary(groupByDue(tasks, WED, { keep: [1] }))).toEqual([['overdue', [1]]]);
  });

  it('die Aufgabe im offenen Panel bleibt in der Gruppe ihres alten Datums', () => {
    const tasks = [task({ id: 1, due_date: '2027-05-01' }), task({ id: 2, due_date: WED })];
    const frozen = { id: 1, due: WED };
    expect(summary(groupByDue(tasks, WED, { frozen }))).toEqual([['today', [1, 2]]]);
  });
});
