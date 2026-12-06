import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { DelayedAction } from './delayed';
import { FLUSH_HOOK, flushOnLeave, type LeaveTarget } from './leave';

describe('flushOnLeave', () => {
  let target: LeaveTarget;
  let action: DelayedAction;

  beforeEach(() => {
    vi.useFakeTimers();
    target = new EventTarget() as LeaveTarget;
    action = new DelayedAction(5000);
  });
  afterEach(() => vi.useRealTimers());

  it.each(['pagehide', 'beforeunload'])('%s führt ein wartendes Löschen sofort aus', (type) => {
    flushOnLeave(action, target);
    const run = vi.fn();
    action.schedule(run);
    target.dispatchEvent(new Event(type));
    expect(run).toHaveBeenCalledOnce();
  });

  it('nach Rückgängig passiert beim Verlassen nichts', () => {
    flushOnLeave(action, target);
    const run = vi.fn();
    action.schedule(run);
    action.cancel();
    target.dispatchEvent(new Event('pagehide'));
    expect(run).not.toHaveBeenCalled();
  });

  it('Programmfenster: Haken führt aus und wartet auf das Ergebnis', async () => {
    flushOnLeave(action, target);
    let finished = false;
    action.schedule(() => Promise.resolve().then(() => (finished = true)));
    await target[FLUSH_HOOK]!();
    expect(finished).toBe(true);
  });

  it('Haken ohne wartende Aktion löst sofort auf', async () => {
    flushOnLeave(action, target);
    await expect(target[FLUSH_HOOK]!()).resolves.toBeUndefined();
  });

  it('Aufräumen entfernt Ereignisse und Haken', () => {
    const stop = flushOnLeave(action, target);
    stop();
    const run = vi.fn();
    action.schedule(run);
    target.dispatchEvent(new Event('pagehide'));
    expect(run).not.toHaveBeenCalled();
    expect(target[FLUSH_HOOK]).toBeUndefined();
  });
});
