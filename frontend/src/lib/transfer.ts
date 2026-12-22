// Aufgaben in einen anderen Plan verschieben oder kopieren: Vorauswahl und Aufruf.
import { ApiError } from './api/client';
import * as taskApi from './api/tasks';
import type { PlanSummary, Task, TransferKind, TransferTarget } from './types';

/** Der gewählte Plan wurde inzwischen gelöscht oder archiviert: Die Planliste ist veraltet. */
export const planIsGone = (e: unknown): boolean =>
  e instanceof ApiError && (e.status === 404 || e.code === 'plan_archived');

// Nur solange das Programm läuft; eine Einstellung lohnt dafür nicht.
let last: number | null = null;
export const lastTarget = (): number | null => last;

/** Vorschlag für den Zielplan: zuletzt gewählter, sonst erster anderer, sonst der eigene. */
export function pickTarget(
  plans: readonly PlanSummary[],
  ownId: number,
  lastId: number | null,
): number | null {
  const active = plans.filter((plan) => !plan.archived);
  const others = active.filter((plan) => plan.id !== ownId);
  return (others.find((plan) => plan.id === lastId) ?? others[0] ?? active[0])?.id ?? null;
}

/** Führt aus und merkt den Zielplan. Wirft Fehler weiter – der Dialog zeigt sie an. */
export async function sendTransfer(
  kind: TransferKind,
  taskId: number,
  target: TransferTarget,
  refreshPlans: () => Promise<void>,
): Promise<Task> {
  try {
    const task = await (kind === 'move' ? taskApi.moveTask : taskApi.copyTask)(taskId, target);
    last = target.plan_id;
    return task;
  } catch (e) {
    if (planIsGone(e)) await refreshPlans().catch(() => {});
    throw e;
  }
}
