// Reine Logik rund um Pläne und Buckets – ohne Oberfläche, gut testbar.
import type { Bucket, PlanSummary } from './types';

export function splitPlans(plans: PlanSummary[]): {
  active: PlanSummary[];
  archived: PlanSummary[];
} {
  return {
    active: plans.filter((plan) => !plan.archived),
    archived: plans.filter((plan) => plan.archived),
  };
}

/** Plan beim Start: der zuletzt geöffnete, sonst der erste aktive, sonst keiner. */
export function pickStartPlan(plans: PlanSummary[], currentId: number | null): number | null {
  if (currentId !== null && plans.some((plan) => plan.id === currentId)) return currentId;
  return plans.find((plan) => !plan.archived)?.id ?? null;
}

/** Neue Reihenfolge (IDs), wenn ein Bucket mit dem Nachbarn tauscht; null am Rand. */
export function moveBucket(buckets: Bucket[], id: number, direction: -1 | 1): number[] | null {
  const ids = buckets.map((bucket) => bucket.id);
  const from = ids.indexOf(id);
  const to = from + direction;
  if (from < 0 || to < 0 || to >= ids.length) return null;
  [ids[from], ids[to]] = [ids[to], ids[from]];
  return ids;
}
