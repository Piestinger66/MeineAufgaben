// Kalenderdatei (Plan 14): Anzahl je Plan, Dateiname, Speichern.
import type { Task } from './types';

/** Offene Aufgaben mit Fälligkeit je Plan – dieselbe Auswahl trifft der Server. */
export function exportCounts(
  tasks: readonly Task[],
  hiddenId: number | null,
): Map<number, number> {
  const counts = new Map<number, number>();
  for (const task of tasks) {
    // Hier abgehakte und gerade gelöschte Aufgaben stehen noch in der Liste.
    if (!task.due_date || task.progress === 'completed' || task.id === hiddenId) continue;
    counts.set(task.plan_id, (counts.get(task.plan_id) ?? 0) + 1);
  }
  return counts;
}

export const exportFileName = (today: string): string => `aufgaben-${today}.ics`;

/** Als Download anbieten; im Programmfenster zeigt pywebview dafür „Speichern unter“. */
export function saveFile(file: Blob, name: string): void {
  const url = URL.createObjectURL(file);
  const link = document.createElement('a');
  link.href = url;
  link.download = name;
  link.click();
  // Nicht sofort freigeben: Der Download liest die Adresse erst nach dem Klick.
  setTimeout(() => URL.revokeObjectURL(url), 60_000);
}
