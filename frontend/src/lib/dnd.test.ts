import { describe, expect, it } from 'vitest';
import { nextZone } from './dnd';

// Zonen-Attrappen: nur tabIndex und contains werden gebraucht.
function zone(name: string, tabIndex: number, children: object[] = []) {
  return {
    name,
    tabIndex,
    contains: (el: unknown) => children.includes(el as object),
  } as unknown as HTMLElement & { name: string };
}

describe('nextZone', () => {
  const card = {};
  // Quelle (tabindex -1, enthält die gezogene Karte), dann zwei Ziele.
  const a = zone('a', -1, [card]);
  const b = zone('b', 0);
  const c = zone('c', 0);

  it('springt von der Karte in den nächsten Bucket', () => {
    expect(nextZone([a, b, c], card as Element, false)).toBe(b);
  });

  it('geht weiter und am Ende von vorn los, die Quelle überspringend', () => {
    expect(nextZone([a, b, c], b, false)).toBe(c);
    expect(nextZone([a, b, c], c, false)).toBe(b);
  });

  it('Shift+Tab geht rückwärts', () => {
    expect(nextZone([a, b, c], c, true)).toBe(b);
    expect(nextZone([a, b, c], card as Element, true)).toBe(c);
  });

  it('ohne Ziel null', () => {
    expect(nextZone([a], card as Element, false)).toBeNull();
  });
});
