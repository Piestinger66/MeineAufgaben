import { describe, expect, it, vi } from 'vitest';
import { SHOW_OVERVIEW_HOOK, registerShowOverview } from './overview';

describe('Haken „Übersicht zeigen“', () => {
  it('ruft die Funktion auf und räumt auf', () => {
    const target: Record<string, unknown> = {};
    const show = vi.fn();
    const stop = registerShowOverview(show, target);
    (target[SHOW_OVERVIEW_HOOK] as () => void)();
    expect(show).toHaveBeenCalledOnce();
    stop();
    expect(target[SHOW_OVERVIEW_HOOK]).toBeUndefined();
  });

  it('heißt wie im Backend (background.py)', () => {
    expect(SHOW_OVERVIEW_HOOK).toBe('__meineaufgabenShowOverview');
  });
});
