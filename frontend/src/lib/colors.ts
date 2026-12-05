// Feste Farbpalette für Pläne und Bezeichnungen. Die Schlüssel sind identisch mit
// backend/meineaufgaben/domain/colors.py (test_palette.py prüft das).
export const COLOR_KEYS = [
  'blau',
  'gruen',
  'tuerkis',
  'lila',
  'pink',
  'rot',
  'orange',
  'gelb',
  'braun',
  'grau',
] as const;

export type ColorKey = (typeof COLOR_KEYS)[number];

/** Je Farbe eine Variante für hell und dunkel – Kontrast zur Fläche siehe colors.test.ts. */
export const PALETTE: Record<ColorKey, { light: string; dark: string }> = {
  blau: { light: '#2563eb', dark: '#6b9bff' },
  gruen: { light: '#15803d', dark: '#4ade80' },
  tuerkis: { light: '#0e7490', dark: '#22d3ee' },
  lila: { light: '#7c3aed', dark: '#b794f6' },
  pink: { light: '#be185d', dark: '#f472b6' },
  rot: { light: '#dc2626', dark: '#f87171' },
  orange: { light: '#c2410c', dark: '#fb923c' },
  gelb: { light: '#a16207', dark: '#facc15' },
  braun: { light: '#92400e', dark: '#d6a77a' },
  grau: { light: '#4b5563', dark: '#9ca3af' },
};

/** Fläche, auf der die Farben stehen – identisch mit --panel in app.css. */
export const SURFACES = { light: '#ffffff', dark: '#2c2c30' } as const;

/** CSS-Wert, der automatisch zum hellen/dunklen Modus passt. */
export function colorCss(key: ColorKey): string {
  const { light, dark } = PALETTE[key];
  return `light-dark(${light}, ${dark})`;
}

function channel(value: number): number {
  const c = value / 255;
  return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
}

function luminance(hex: string): number {
  const n = Number.parseInt(hex.slice(1), 16);
  const [r, g, b] = [(n >> 16) & 255, (n >> 8) & 255, n & 255].map(channel);
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

/** Kontrastverhältnis nach WCAG 2 (1 … 21). */
export function contrastRatio(a: string, b: string): number {
  const [light, dark] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (light + 0.05) / (dark + 0.05);
}
