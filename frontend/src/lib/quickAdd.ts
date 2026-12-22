// Schnellerfassung (Übersicht und Kalender): Vorauswahl des Plans und Datums-Abkürzung.
import { addDays } from './calendar';
import type { PlanSummary } from './types';

/** Bevorzugter Plan, wenn er unter den angebotenen ist, sonst der erste angebotene. */
export function pickPlan(
  offered: readonly PlanSummary[],
  preferred: number | null,
): number | null {
  if (offered.some((plan) => plan.id === preferred)) return preferred;
  return offered[0]?.id ?? null;
}

/** Anlegen gescheitert: Der Titel kommt ins Feld zurück – samt dem, was der Nutzer während
 *  der Anfrage schon weitergetippt hat. */
export const restoredTitle = (failed: string, typed: string): string =>
  typed ? `${failed} ${typed}` : failed;

export const tomorrow = (today: string): string => addDays(today, 1);
