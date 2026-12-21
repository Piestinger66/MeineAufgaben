// Klick auf die tägliche Erinnerung: Das Programmfenster (backend/meineaufgaben/background.py)
// ruft diesen Haken, damit die Übersicht sofort erscheint, auch wenn gerade ein Plan offen ist.

export const SHOW_OVERVIEW_HOOK = '__meineaufgabenShowOverview';

type Target = Record<string, unknown>;

/** Legt den Haken an; gibt eine Aufräumfunktion zurück. */
export function registerShowOverview(show: () => void, target: Target): () => void {
  target[SHOW_OVERVIEW_HOOK] = show;
  return () => {
    delete target[SHOW_OVERVIEW_HOOK];
  };
}
