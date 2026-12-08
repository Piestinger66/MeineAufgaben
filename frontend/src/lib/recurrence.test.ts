import { describe, expect, it } from 'vitest';
import {
  presetOf,
  recurrenceFor,
  summary,
  toggleWeekday,
  weekdayOf,
  withInterval,
  withUnit,
  withUntil,
} from './recurrence';
import type { Recurrence } from './types';

const r = (
  unit: Recurrence['unit'],
  interval = 1,
  weekdays: number[] | null = null,
  until: string | null = null,
  month_day: number | null = null,
): Recurrence => ({ unit, interval, weekdays, until, month_day });

describe('presetOf', () => {
  it.each([
    [null, 'none'],
    [r('day'), 'daily'],
    [r('week', 1, [0, 1, 2, 3, 4]), 'workdays'],
    [r('week'), 'weekly'],
    [r('week', 2), 'biweekly'],
    [r('month'), 'monthly'],
    [r('year'), 'yearly'],
    [r('day', 3), 'custom'],
    [r('week', 1, [0, 3]), 'custom'],
    [r('week', 2, [0, 1, 2, 3, 4]), 'custom'],
    [r('week', 3), 'custom'],
    [r('month', 3), 'custom'],
    [r('year', 2), 'custom'],
  ] as const)('%j → %s', (rule, preset) => expect(presetOf(rule)).toBe(preset));
});

describe('recurrenceFor', () => {
  it('baut die festen Auswahlen und behält das Enddatum', () => {
    const current = r('day', 1, null, '2027-03-31');
    expect(recurrenceFor('none', current)).toBeNull();
    expect(recurrenceFor('workdays', current)).toEqual({
      unit: 'week',
      interval: 1,
      weekdays: [0, 1, 2, 3, 4],
      until: '2027-03-31',
    });
    expect(recurrenceFor('biweekly', null)).toEqual({
      unit: 'week',
      interval: 2,
      weekdays: null,
      until: null,
    });
  });
  it('Benutzerdefiniert startet mit der bisherigen Regel oder wöchentlich', () => {
    expect(recurrenceFor('custom', r('month', 1, null, null, 31))).toEqual({
      unit: 'month',
      interval: 1,
      weekdays: null,
      until: null,
    });
    expect(recurrenceFor('custom', null)).toEqual({
      unit: 'week',
      interval: 1,
      weekdays: null,
      until: null,
    });
  });
});

describe('Bausteine für Benutzerdefiniert', () => {
  it('Intervall wird auf 1–99 begrenzt, Unsinn ergibt 1', () => {
    expect(withInterval(r('day'), 120).interval).toBe(99);
    expect(withInterval(r('day'), 0).interval).toBe(1);
    expect(withInterval(r('day'), 2.6).interval).toBe(3);
    expect(withInterval(r('day'), Number.NaN).interval).toBe(1);
  });
  it('Einheit ohne Wochen verliert die Wochentage', () => {
    expect(withUnit(r('week', 2, [0, 3]), 'month').weekdays).toBeNull();
    expect(withUnit(r('week', 2, [0, 3]), 'week').weekdays).toEqual([0, 3]);
  });
  it('Enddatum setzen und löschen', () => {
    expect(withUntil(r('day'), '2027-01-31').until).toBe('2027-01-31');
    expect(withUntil(r('day', 1, null, '2027-01-31'), null).until).toBeNull();
  });
  it('Wochentage umschalten startet beim Tag der Fälligkeit, letzter bleibt', () => {
    expect(toggleWeekday(r('week'), 3, '2026-11-30').weekdays).toEqual([0, 3]); // Mo fällig
    expect(toggleWeekday(r('week', 1, [0, 3]), 0, '2026-11-30').weekdays).toEqual([3]);
    expect(toggleWeekday(r('week', 1, [3]), 3, '2026-11-30').weekdays).toEqual([3]);
  });
  it('Wochentage bleiben sortiert', () => {
    expect(toggleWeekday(r('week', 1, [4, 6]), 1, null).weekdays).toEqual([1, 4, 6]);
  });
  it('weekdayOf: 0 = Montag', () => {
    expect(weekdayOf('2026-11-30')).toBe(0);
    expect(weekdayOf('2026-12-06')).toBe(6);
  });
});

describe('summary', () => {
  it.each([
    [r('day'), '2026-12-08', 'Wiederholt sich täglich'],
    [r('day', 3), '2026-12-08', 'Wiederholt sich alle 3 Tage'],
    [r('week', 1, [0, 1, 2, 3, 4]), '2026-12-08', 'Wiederholt sich an Werktagen'],
    [r('week'), '2026-12-09', 'Wiederholt sich wöchentlich am Mi'],
    [r('week', 2, [0, 3]), '2026-12-08', 'Wiederholt sich alle 2 Wochen am Mo und Do'],
    [r('week', 1, [0, 2, 4]), '2026-12-08', 'Wiederholt sich wöchentlich am Mo, Mi und Fr'],
    [r('month', 1, null, null, 31), '2027-02-28', 'Wiederholt sich monatlich am 31.'],
    [r('month', 3, null, null, 15), '2027-01-15', 'Wiederholt sich alle 3 Monate am 15.'],
    [r('year'), '2026-12-24', 'Wiederholt sich jährlich am 24.12.'],
    [
      r('week', 1, null, '2027-03-31'),
      '2026-12-07',
      'Wiederholt sich wöchentlich am Mo, bis 31.03.2027',
    ],
  ] as const)('%j', (rule, due, text) => expect(summary(rule, due)).toBe(text));
});
