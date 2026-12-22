import { describe, expect, it } from 'vitest';
import { pickPlan, restoredTitle, tomorrow } from './quickAdd';
import type { PlanSummary } from './types';

const plan = (id: number): PlanSummary => ({ id, name: `P${id}`, color: 'blau', archived: false });

describe('pickPlan', () => {
  it('nimmt den bevorzugten Plan, wenn er angeboten wird', () => {
    expect(pickPlan([plan(1), plan(2)], 2)).toBe(2);
  });
  it('fällt auf den ersten angebotenen Plan zurück (z. B. im Kalender ausgeblendet)', () => {
    expect(pickPlan([plan(1), plan(3)], 2)).toBe(1);
    expect(pickPlan([plan(4)], null)).toBe(4);
  });
  it('liefert null ohne angebotene Pläne', () => {
    expect(pickPlan([], 2)).toBeNull();
  });
});

describe('restoredTitle', () => {
  it('stellt den Titel nach einem Fehler wieder her', () => {
    expect(restoredTitle('Zahnarzt', '')).toBe('Zahnarzt');
  });
  it('verliert nichts, wenn inzwischen weitergetippt wurde', () => {
    expect(restoredTitle('Zahnarzt', 'Mül')).toBe('Zahnarzt Mül');
  });
});

describe('tomorrow', () => {
  it('über Monats- und Jahreswechsel', () => {
    expect(tomorrow('2026-12-31')).toBe('2027-01-01');
    expect(tomorrow('2028-02-28')).toBe('2028-02-29');
  });
});
