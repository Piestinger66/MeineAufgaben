// Wiederholung: Auswahl erkennen, Regel bauen, in Worten zusammenfassen – reine Logik für
// RecurrenceField, Karte, Liste und Übersicht.
// tasks.ts darf nicht aus dieser Datei importieren (sonst Import-Zyklus).
import { L } from './labels.de';
import { formatDate } from './tasks';
import type { RecurUnit, Recurrence } from './types';

export type Preset =
  | 'none'
  | 'daily'
  | 'workdays'
  | 'weekly'
  | 'biweekly'
  | 'monthly'
  | 'yearly'
  | 'custom';

export const PRESETS: Preset[] = [
  'none',
  'daily',
  'workdays',
  'weekly',
  'biweekly',
  'monthly',
  'yearly',
  'custom',
];
export const UNITS: RecurUnit[] = ['day', 'week', 'month', 'year'];
const WORKDAYS = [0, 1, 2, 3, 4];

const same = (a: number[], b: number[]) => a.length === b.length && a.every((d, i) => d === b[i]);

/** Welche Auswahl im Feld „Wiederholen“ passt zur Regel? */
export function presetOf(rule: Recurrence | null): Preset {
  if (!rule) return 'none';
  const { unit, interval, weekdays } = rule;
  if (unit === 'week' && weekdays) {
    return interval === 1 && same(weekdays, WORKDAYS) ? 'workdays' : 'custom';
  }
  if (unit === 'week') return interval === 1 ? 'weekly' : interval === 2 ? 'biweekly' : 'custom';
  if (interval !== 1) return 'custom';
  return unit === 'day' ? 'daily' : unit === 'month' ? 'monthly' : 'yearly';
}

const rule = (
  unit: RecurUnit,
  interval: number,
  weekdays: number[] | null,
  until: string | null,
): Recurrence => ({ unit, interval, weekdays, until });

/** Regel für eine Auswahl; das Enddatum bleibt erhalten. */
export function recurrenceFor(preset: Preset, current: Recurrence | null): Recurrence | null {
  const until = current?.until ?? null;
  switch (preset) {
    case 'none':
      return null;
    case 'daily':
      return rule('day', 1, null, until);
    case 'workdays':
      return rule('week', 1, [...WORKDAYS], until);
    case 'weekly':
      return rule('week', 1, null, until);
    case 'biweekly':
      return rule('week', 2, null, until);
    case 'monthly':
      return rule('month', 1, null, until);
    case 'yearly':
      return rule('year', 1, null, until);
    case 'custom':
      return current
        ? rule(current.unit, current.interval, current.weekdays, until)
        : rule('week', 1, null, null);
  }
}

/** Intervall auf 1–99 begrenzt; leere oder unsinnige Eingaben ergeben 1. */
export function withInterval(current: Recurrence, value: number): Recurrence {
  const interval = Number.isFinite(value) ? Math.min(99, Math.max(1, Math.round(value))) : 1;
  return rule(current.unit, interval, current.weekdays, current.until);
}

export function withUnit(current: Recurrence, unit: RecurUnit): Recurrence {
  return rule(unit, current.interval, unit === 'week' ? current.weekdays : null, current.until);
}

export function withUntil(current: Recurrence, until: string | null): Recurrence {
  return rule(current.unit, current.interval, current.weekdays, until);
}

/** 0 = Montag … 6 = Sonntag */
export function weekdayOf(iso: string): number {
  return (new Date(`${iso}T00:00:00`).getDay() + 6) % 7;
}

/** Tag an/aus; ohne Auswahl startet es beim Wochentag der Fälligkeit. Mindestens einer bleibt. */
export function toggleWeekday(current: Recurrence, day: number, due: string | null): Recurrence {
  const base = current.weekdays ?? (due ? [weekdayOf(due)] : []);
  const next = base.includes(day)
    ? base.filter((d) => d !== day)
    : [...base, day].sort((a, b) => a - b);
  return rule('week', current.interval, next.length ? next : base, current.until);
}

function joinDays(days: number[]): string {
  const names = days.map((d) => L.weekdaysShort[d]);
  return names.length === 1 ? names[0] : `${names.slice(0, -1).join(', ')} und ${names.at(-1)}`;
}

/** „Wiederholt sich alle 2 Wochen am Mo und Do, bis 31.03.2027“ */
export function summary(r: Recurrence, due: string | null): string {
  const every = (single: string, plural: string) =>
    r.interval === 1 ? single : `alle ${r.interval} ${plural}`;
  let text: string;
  if (r.unit === 'week' && r.interval === 1 && r.weekdays && same(r.weekdays, WORKDAYS)) {
    text = 'an Werktagen';
  } else if (r.unit === 'day') {
    text = every('täglich', 'Tage');
  } else if (r.unit === 'week') {
    const days = r.weekdays ?? (due ? [weekdayOf(due)] : []);
    text = every('wöchentlich', 'Wochen') + (days.length ? ` am ${joinDays(days)}` : '');
  } else {
    // gemerkter Monatstag: „monatlich am 31.“ auch dann, wenn die Fälligkeit im Februar liegt
    const day = r.month_day ?? (due ? Number(due.slice(8, 10)) : null);
    const month = due ? due.slice(5, 7) : null;
    text =
      r.unit === 'month'
        ? every('monatlich', 'Monate') + (day ? ` am ${day}.` : '')
        : every('jährlich', 'Jahre') +
          (day && month ? ` am ${String(day).padStart(2, '0')}.${month}.` : '');
  }
  return `Wiederholt sich ${text}${r.until ? `, bis ${formatDate(r.until)}` : ''}`;
}
