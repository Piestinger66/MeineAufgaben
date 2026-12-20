import { describe, expect, it } from 'vitest';
import {
  addDays, chipLimit, dayLabel, daysBetween, monthWeeks, moveChanges, periodTitle, shiftPeriod,
  splitDay, tasksByDay, weekDays,
} from './calendar';
import type { Task } from './types';

function task(fields: Partial<Task> = {}): Task {
  return {
    id: 1, uid: 'u', plan_id: 1, bucket_id: 1, title: 'Aufgabe', notes: '',
    progress: 'not_started', priority: 'medium', start_date: null, due_date: null,
    sort_order: 0, completed_at: null, label_ids: [], checklist_items: [], links: [], recurrence: null,
    ...fields,
  };
}
const ids = (tasks: Task[] | undefined) => tasks?.map((t) => t.id);

describe('Tage', () => {
  it.each([
    ['2026-12-31', 1, '2027-01-01'],
    ['2028-02-28', 1, '2028-02-29'], // Schaltjahr
    ['2027-02-28', 1, '2027-03-01'],
    ['2027-03-27', 2, '2027-03-29'], // Beginn der Sommerzeit am 28.03.
    ['2026-10-26', -2, '2026-10-24'], // Ende der Sommerzeit am 25.10.
    ['0002-01-01', 1, '0002-01-02'], // halb getippte Jahreszahl im Datumsfeld
  ])('%s + %i = %s', (day, days, expected) => {
    expect(addDays(day, days)).toBe(expected);
    expect(daysBetween(day, expected)).toBe(days);
  });

  it('Woche von Montag bis Sonntag, auch am Sonntag', () => {
    const week = weekDays('2026-12-20');
    expect([week[0], week[6], week.length]).toEqual(['2026-12-14', '2026-12-20', 7]);
    expect(weekDays('2026-12-14')).toEqual(week);
  });
});

describe('monthWeeks', () => {
  it.each([
    ['2026-12-20', 5, '2026-11-30', '2027-01-03'], // Jahreswechsel
    ['2027-02-10', 4, '2027-02-01', '2027-02-28'], // genau vier Wochen
    ['2027-05-31', 6, '2027-04-26', '2027-06-06'],
  ])('%s: %i Wochen, %s bis %s', (day, count, first, last) => {
    const weeks = monthWeeks(day);
    expect([weeks.length, weeks[0][0], weeks.at(-1)![6]]).toEqual([count, first, last]);
  });
});

describe('Zeitraum', () => {
  it('blättert monatsweise vom Monatsende, ohne einen Monat zu überspringen', () => {
    expect(shiftPeriod('2027-01-31', 'month', 1)).toBe('2027-02-01');
    expect(shiftPeriod('2027-01-31', 'month', -1)).toBe('2026-12-01');
  });
  it('blättert wochenweise', () => {
    expect(shiftPeriod('2026-12-30', 'week', 1)).toBe('2027-01-06');
  });
  it('benennt Monat, Woche und Tag', () => {
    expect(periodTitle('2026-12-20', 'month')).toBe('Dezember 2026');
    expect(periodTitle('2026-12-30', 'week')).toBe('28. Dez. – 3. Jan. 2027');
    expect(dayLabel('2026-12-20')).toBe('Sonntag, 20. Dezember 2026');
  });
});

describe('tasksByDay', () => {
  it('Fälligkeit vor Beginn; ohne Datum gar nicht', () => {
    const days = tasksByDay([
      task({ id: 1, start_date: '2026-12-01', due_date: '2026-12-05' }),
      task({ id: 2, start_date: '2026-12-01' }),
      task({ id: 3 }),
    ]);
    expect([...days.keys()].sort()).toEqual(['2026-12-01', '2026-12-05']);
    expect(ids(days.get('2026-12-01'))).toEqual([2]);
  });

  it('erledigte nur, wenn sie hier abgehakt wurden', () => {
    const done = { progress: 'completed', due_date: '2026-12-05' } as const;
    const days = tasksByDay([task({ id: 1, ...done }), task({ id: 2, ...done })], [2]);
    expect(ids(days.get('2026-12-05'))).toEqual([2]);
  });

  it('sortiert nach Priorität, dann Titel', () => {
    const due_date = '2026-12-05';
    const days = tasksByDay([
      task({ id: 1, due_date, title: 'B' }),
      task({ id: 2, due_date, title: 'A' }),
      task({ id: 3, due_date, title: 'Z', priority: 'urgent' }),
    ]);
    expect(ids(days.get(due_date))).toEqual([3, 2, 1]);
  });
});

describe('moveChanges', () => {
  it.each([
    ['nur Fälligkeit', { due_date: '2026-12-20' }, { due_date: '2026-12-24' }],
    ['nur Beginn', { start_date: '2026-12-20' }, { start_date: '2026-12-24' }],
    [
      'beides: Beginn rückt mit',
      { start_date: '2026-12-18', due_date: '2026-12-20' },
      { start_date: '2026-12-22', due_date: '2026-12-24' },
    ],
    ['derselbe Tag', { due_date: '2026-12-24' }, null],
  ])('%s', (_name, fields, expected) => {
    expect(moveChanges(task(fields), '2026-12-24')).toEqual(expected);
  });
});

describe('volle Tage', () => {
  it('passt die Anzahl der Höhe an, mindestens eine', () => {
    expect(chipLimit(700, 5)).toBe(3);
    expect(chipLimit(1200, 4)).toBe(9);
    expect(chipLimit(0, 6)).toBe(1);
  });
  it('zählt den Rest und zeigt die verschobene Aufgabe zuerst', () => {
    const tasks = [1, 2, 3, 4].map((id) => task({ id }));
    expect(splitDay(tasks, 4).more).toBe(0);
    const { shown, more } = splitDay(tasks, 2, 4);
    expect([ids(shown), more]).toEqual([[4, 1], 2]);
  });
});
