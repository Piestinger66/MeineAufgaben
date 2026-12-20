// Ansicht „Kalender“: Tage, Zeiträume und Verteilung der Aufgaben – reine Logik.
// Tage sind Texte (JJJJ-MM-TT). Gerechnet wird in UTC: Dort hat jeder Tag 24 Stunden, die
// Zeitumstellung kann also keinen Tag verschlucken oder verdoppeln.
import { PRIORITY_ORDER } from './tasks';
import type { CalendarMode, Task, TaskChanges } from './types';

const DAY_MS = 86_400_000;

// Maße des Monatsrasters in px; Calendar.svelte reicht CHIP_PX als CSS-Variable weiter.
export const CHIP_PX = 24;
const CHIP_GAP_PX = 2;
const DAY_HEAD_PX = 26;
const MORE_PX = 22;
/** Niedrigste Wochenzeile: Kopf, eine Aufgabe und „+n mehr“. Darunter scrollt das Raster. */
export const MIN_WEEK_PX = DAY_HEAD_PX + CHIP_PX + CHIP_GAP_PX + MORE_PX;

const toUtc = (iso: string) => new Date(`${iso}T00:00:00Z`);
const toIso = (date: Date) => date.toISOString().slice(0, 10);

export function addDays(iso: string, days: number): string {
  const date = toUtc(iso);
  date.setUTCDate(date.getUTCDate() + days);
  return toIso(date);
}

export function daysBetween(from: string, to: string): number {
  return Math.round((toUtc(to).getTime() - toUtc(from).getTime()) / DAY_MS);
}

/** Montag bis Sonntag der Woche, in der `day` liegt. */
export function weekDays(day: string): string[] {
  const monday = addDays(day, -((toUtc(day).getUTCDay() + 6) % 7));
  return Array.from({ length: 7 }, (_, index) => addDays(monday, index));
}

/** Alle Wochen, die den Monat von `day` berühren (4 bis 6), samt Tagen der Nachbarmonate. */
export function monthWeeks(day: string): string[][] {
  const month = day.slice(0, 7);
  const weeks: string[][] = [];
  for (let week = weekDays(`${month}-01`); ; week = weekDays(addDays(week[0], 7))) {
    if (weeks.length > 0 && week[0].slice(0, 7) !== month) return weeks;
    weeks.push(week);
  }
}

/** Zurück/Weiter: eine Woche bzw. der Erste des Nachbarmonats. */
export function shiftPeriod(day: string, mode: CalendarMode, direction: -1 | 1): string {
  if (mode === 'week') return addDays(day, 7 * direction);
  const date = toUtc(`${day.slice(0, 7)}-01`);
  date.setUTCMonth(date.getUTCMonth() + direction);
  return toIso(date);
}

const monthFormat = new Intl.DateTimeFormat('de-DE', { month: 'long', year: 'numeric', timeZone: 'UTC' });
const shortFormat = new Intl.DateTimeFormat('de-DE', { day: 'numeric', month: 'short', timeZone: 'UTC' });
const longFormat = new Intl.DateTimeFormat('de-DE', {
  weekday: 'long', day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC',
});

/** „Dezember 2026“ bzw. „14. Dez. – 20. Dez. 2026“ */
export function periodTitle(day: string, mode: CalendarMode): string {
  if (mode === 'month') return monthFormat.format(toUtc(day));
  const days = weekDays(day);
  return `${shortFormat.format(toUtc(days[0]))} – ${shortFormat.format(toUtc(days[6]))} ${days[6].slice(0, 4)}`;
}

/** „Sonntag, 20. Dezember 2026“ (Name der Ablagefläche für Bildschirmleser) */
export const dayLabel = (day: string): string => longFormat.format(toUtc(day));

/** Der Tag, an dem die Aufgabe steht: Fälligkeit, sonst Beginn, sonst gar nicht. */
export const calendarDay = (task: Pick<Task, 'due_date' | 'start_date'>): string | null =>
  task.due_date ?? task.start_date;

/** Offene Aufgaben je Tag; hier abgehakte (`keep`) bleiben stehen. */
export function tasksByDay(
  tasks: readonly Task[],
  keep: readonly number[] = [],
): Map<string, Task[]> {
  const days = new Map<string, Task[]>();
  for (const task of tasks) {
    const day = calendarDay(task);
    if (day === null || (task.progress === 'completed' && !keep.includes(task.id))) continue;
    const list = days.get(day);
    if (list) list.push(task);
    else days.set(day, [task]);
  }
  for (const list of days.values()) {
    list.sort(
      (a, b) =>
        PRIORITY_ORDER.indexOf(a.priority) - PRIORITY_ORDER.indexOf(b.priority) ||
        a.title.localeCompare(b.title, 'de-DE') ||
        a.id - b.id,
    );
  }
  return days;
}

/** Änderung beim Ziehen auf einen anderen Tag; null = bleibt, wo sie ist.
 *  Ein Beginn rückt um denselben Abstand mit (wie bei Wiederholungen). */
export function moveChanges(
  task: Pick<Task, 'due_date' | 'start_date'>,
  day: string,
): TaskChanges | null {
  if (calendarDay(task) === day) return null;
  if (!task.due_date) return { start_date: day };
  if (!task.start_date) return { due_date: day };
  return { due_date: day, start_date: addDays(task.start_date, daysBetween(task.due_date, day)) };
}

/** Wie viele Aufgaben je Tag ins Monatsraster passen (mindestens eine). */
export function chipLimit(gridHeight: number, weeks: number): number {
  const free = Math.max(gridHeight / weeks, MIN_WEEK_PX) - DAY_HEAD_PX - MORE_PX;
  return Math.max(1, Math.floor(free / (CHIP_PX + CHIP_GAP_PX)));
}

/** Sichtbare Aufgaben eines Tages und die Anzahl hinter „+n mehr“. Die zuletzt verschobene
 *  (`pinnedId`) steht vorn, sonst verschwände sie beim Ablegen auf einem vollen Tag. */
export function splitDay(
  tasks: readonly Task[],
  limit: number,
  pinnedId: number | null = null,
): { shown: Task[]; more: number } {
  const ordered = [
    ...tasks.filter((t) => t.id === pinnedId),
    ...tasks.filter((t) => t.id !== pinnedId),
  ];
  const shown = ordered.slice(0, limit);
  return { shown, more: ordered.length - shown.length };
}
