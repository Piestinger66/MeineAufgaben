import { describe, expect, it } from 'vitest';
import { applyTheme, themeLabel } from './theme';

describe('applyTheme', () => {
  it('setzt data-theme für hell und dunkel, entfernt es für „Wie Windows“', () => {
    const root = { dataset: {} as DOMStringMap } as HTMLElement;
    applyTheme('dark', root);
    expect(root.dataset.theme).toBe('dark');
    applyTheme('system', root);
    expect(root.dataset.theme).toBeUndefined();
  });
});

describe('themeLabel', () => {
  it('nennt bei „Wie Windows“, was gerade gilt', () => {
    expect(themeLabel('system', false)).toBe('Wie Windows (hell)');
    expect(themeLabel('system', true)).toBe('Wie Windows (dunkel)');
  });

  it('lässt Hell und Dunkel unverändert', () => {
    expect(themeLabel('light', true)).toBe('Hell');
    expect(themeLabel('dark', false)).toBe('Dunkel');
  });
});
