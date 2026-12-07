import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { PendingDelete } from './pendingDelete.svelte';

describe('PendingDelete', () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it('blendet sofort aus, löscht nach der Frist und räumt auf', () => {
    const run = vi.fn();
    const pending = new PendingDelete(5000);
    pending.schedule(7, 'gelöscht', run);
    expect([pending.hiddenId, pending.message]).toEqual([7, 'gelöscht']);
    vi.advanceTimersByTime(5000);
    expect(run).toHaveBeenCalledOnce();
    expect([pending.hiddenId, pending.message]).toEqual([null, null]);
  });

  it('undo verhindert das Löschen und blendet wieder ein', () => {
    const run = vi.fn();
    const pending = new PendingDelete(5000);
    pending.schedule(7, 'gelöscht', run);
    pending.undo();
    vi.advanceTimersByTime(5000);
    expect(run).not.toHaveBeenCalled();
    expect([pending.hiddenId, pending.message]).toEqual([null, null]);
  });

  it('eine zweite Löschung führt die erste sofort aus – es wartet immer nur eine', () => {
    const first = vi.fn();
    const second = vi.fn();
    const pending = new PendingDelete(5000);
    pending.schedule(1, 'eins', first);
    pending.schedule(2, 'zwei', second);
    expect(first).toHaveBeenCalledOnce();
    expect([pending.hiddenId, pending.message]).toEqual([2, 'zwei']);
  });

  it('flush führt sofort aus und gibt das Ergebnis zurück (Schließen des Fensters)', async () => {
    const pending = new PendingDelete(5000);
    pending.schedule(1, 'eins', () => Promise.resolve('fertig'));
    await expect(pending.flush()).resolves.toBe('fertig');
    expect(pending.flush()).toBeUndefined();
    expect(pending.hiddenId).toBeNull();
  });
});
