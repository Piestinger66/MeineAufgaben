import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { Notice } from './notice.svelte';

describe('Notice', () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it('zeigt die Meldung und blendet sie nach der Frist aus', () => {
    const notice = new Notice(4000);
    notice.show('angelegt');
    expect(notice.message).toBe('angelegt');
    vi.advanceTimersByTime(3999);
    expect(notice.message).toBe('angelegt');
    vi.advanceTimersByTime(1);
    expect(notice.message).toBeNull();
  });

  it('eine zweite Meldung ersetzt die erste und startet die Frist neu', () => {
    const notice = new Notice(4000);
    notice.show('eins');
    vi.advanceTimersByTime(3000);
    notice.show('zwei');
    vi.advanceTimersByTime(3000);
    expect(notice.message).toBe('zwei');
    vi.advanceTimersByTime(1000);
    expect(notice.message).toBeNull();
  });
});
