import { describe, expect, it } from 'vitest';
import { moveBucket, pickStartPlan, splitPlans } from './plans';
import type { Bucket, PlanSummary } from './types';

const plan = (id: number, archived = false): PlanSummary => ({
  id,
  name: `Plan ${id}`,
  color: 'blau',
  archived,
});
const bucket = (id: number): Bucket => ({ id, name: `B${id}`, sort_order: id });

describe('splitPlans', () => {
  it('trennt aktive und archivierte Pläne', () => {
    const { active, archived } = splitPlans([plan(1), plan(2, true), plan(3)]);
    expect(active.map((p) => p.id)).toEqual([1, 3]);
    expect(archived.map((p) => p.id)).toEqual([2]);
  });
});

describe('pickStartPlan', () => {
  it('öffnet den zuletzt geöffneten Plan – auch wenn er archiviert ist', () => {
    expect(pickStartPlan([plan(1), plan(2, true)], 2)).toBe(2);
  });
  it('nimmt sonst den ersten aktiven Plan', () => {
    expect(pickStartPlan([plan(5, true), plan(7)], null)).toBe(7);
    expect(pickStartPlan([plan(7)], 99)).toBe(7);
  });
  it('liefert null ohne aktive Pläne', () => {
    expect(pickStartPlan([plan(5, true)], null)).toBeNull();
    expect(pickStartPlan([], null)).toBeNull();
  });
});

describe('moveBucket', () => {
  const buckets = [bucket(1), bucket(2), bucket(3)];
  it('tauscht mit dem Nachbarn', () => {
    expect(moveBucket(buckets, 2, -1)).toEqual([2, 1, 3]);
    expect(moveBucket(buckets, 2, 1)).toEqual([1, 3, 2]);
  });
  it('liefert null am Rand oder bei unbekanntem Bucket', () => {
    expect(moveBucket(buckets, 1, -1)).toBeNull();
    expect(moveBucket(buckets, 3, 1)).toBeNull();
    expect(moveBucket(buckets, 9, 1)).toBeNull();
  });
});
