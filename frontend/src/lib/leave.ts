// Wartendes Löschen (Rückgängig-Frist) nicht verlieren, wenn die Seite verschwindet.
import type { DelayedAction } from './delayed';

/** Name des Hakens, den das Programmfenster (window.py) vor dem Schließen aufruft. */
export const FLUSH_HOOK = '__meineaufgabenFlush';

export type LeaveTarget = EventTarget & { [FLUSH_HOOK]?: () => Promise<unknown> };

/** Führt die wartende Aktion aus, sobald die Seite entladen wird (Neuladen, Tab/Fenster zu).
 *  Zusätzlich für das Programmfenster ein Haken, dessen Promise erst auflöst, wenn die Aktion
 *  fertig ist – dort endet der Server direkt nach dem Fenster. Gibt eine Aufräumfunktion zurück. */
export function flushOnLeave(action: DelayedAction, target: LeaveTarget): () => void {
  const flush = () => {
    action.flush();
  };
  target.addEventListener('pagehide', flush);
  target.addEventListener('beforeunload', flush);
  target[FLUSH_HOOK] = () => Promise.resolve(action.flush());
  return () => {
    target.removeEventListener('pagehide', flush);
    target.removeEventListener('beforeunload', flush);
    delete target[FLUSH_HOOK];
  };
}
