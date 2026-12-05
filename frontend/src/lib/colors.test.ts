import { describe, expect, it } from 'vitest';
import { COLOR_KEYS, PALETTE, SURFACES, colorCss, contrastRatio } from './colors';

describe('contrastRatio', () => {
  it('kennt die Extremwerte', () => {
    expect(contrastRatio('#000000', '#ffffff')).toBeCloseTo(21, 1);
    expect(contrastRatio('#777777', '#777777')).toBeCloseTo(1, 5);
  });
});

describe('Palette', () => {
  it('hat für jede Farbe eine helle und eine dunkle Variante', () => {
    expect(Object.keys(PALETTE)).toEqual([...COLOR_KEYS]);
  });

  // WCAG 1.4.11: Bedienelemente/Grafiken mindestens 3:1 zur Umgebung.
  it.each(COLOR_KEYS)('%s ist auf hellem und dunklem Grund erkennbar', (key) => {
    expect(contrastRatio(PALETTE[key].light, SURFACES.light)).toBeGreaterThanOrEqual(3);
    expect(contrastRatio(PALETTE[key].dark, SURFACES.dark)).toBeGreaterThanOrEqual(3);
  });

  it('nutzt light-dark() für beide Modi', () => {
    expect(colorCss('blau')).toBe(`light-dark(${PALETTE.blau.light}, ${PALETTE.blau.dark})`);
  });
});
