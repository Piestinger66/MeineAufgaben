// Darstellung: „Wie Windows“ = kein data-theme (app.css folgt dann color-scheme).
import { getTheme } from './api/settings';
import { L } from './labels.de';
import type { Theme } from './types';

export const THEMES: readonly Theme[] = ['system', 'light', 'dark'];

export function applyTheme(theme: Theme, root: HTMLElement = document.documentElement): void {
  if (theme === 'system') delete root.dataset.theme;
  else root.dataset.theme = theme;
}

/** Name der Darstellung; bei „Wie Windows“ mit dem, was gerade gilt: „Wie Windows (hell)“. */
export function themeLabel(theme: Theme, systemDark: boolean): string {
  const name = L.themeLabels[theme];
  return theme === 'system' ? `${name} (${L.themeSystemNow(systemDark)})` : name;
}

/** Vor dem ersten Zeichnen aufrufen; ohne Verbindung bleibt es bei „Wie Windows“. */
export async function loadTheme(): Promise<Theme> {
  try {
    const { theme } = await getTheme();
    applyTheme(theme);
    return theme;
  } catch {
    return 'system';
  }
}
