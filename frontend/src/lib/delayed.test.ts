import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { DelayedAction } from './delayed';

describe('DelayedAction', () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it('führt erst nach der Wartezeit aus', () => {
    const run = vi.fn();
    const action = new DelayedAction(5000);
    action.schedule(run);
    vi.advanceTimersByTime(4999);
    expect(run).not.toHaveBeenCalled();
    expect(action.waiting).toBe(true);
    vi.advanceTimersByTime(1);
    expect(run).toHaveBeenCalledOnce();
    expect(action.waiting).toBe(false);
  });

  it('cancel verhindert die Ausführung', () => {
    const run = vi.fn();
    const action = new DelayedAction(5000);
    action.schedule(run);
    action.cancel();
    vi.advanceTimersByTime(5000);
    expect(run).not.toHaveBeenCalled();
  });

  it('eine neue Aktion führt die wartende sofort aus', () => {
    const first = vi.fn();
    const second = vi.fn();
    const action = new DelayedAction(5000);
    action.schedule(first);
    action.schedule(second);
    expect(first).toHaveBeenCalledOnce();
    expect(second).not.toHaveBeenCalled();
    vi.advanceTimersByTime(5000);
    expect(second).toHaveBeenCalledOnce();
    expect(first).toHaveBeenCalledOnce();
  });

  it('flush führt sofort und nur einmal aus', () => {
    const run = vi.fn();
    const action = new DelayedAction(5000);
    action.schedule(run);
    action.flush();
    action.flush();
    vi.advanceTimersByTime(5000);
    expect(run).toHaveBeenCalledOnce();
  });

  it('flush gibt das Ergebnis der Aktion zurück (z. B. das Promise des Löschens)', () => {
    const action = new DelayedAction(5000);
    const done = Promise.resolve('gelöscht');
    action.schedule(() => done);
    expect(action.flush()).toBe(done);
    expect(action.flush()).toBeUndefined();
  });
});
