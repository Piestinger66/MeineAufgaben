// Tastenkürzel des Boards: N = neue Aufgabe, / = Suche. Nie beim Tippen, nie mit Strg/Alt,
// nicht bei offenem Dialog.
export type Shortcut = 'new-task' | 'search';

function isTypingTarget(target: EventTarget | null): boolean {
  const el = target as { tagName?: string; isContentEditable?: boolean } | null;
  if (!el?.tagName) return false;
  return el.isContentEditable === true || ['INPUT', 'TEXTAREA', 'SELECT'].includes(el.tagName);
}

export function shortcutFor(e: KeyboardEvent, dialogOpen: boolean): Shortcut | null {
  if (e.defaultPrevented || e.ctrlKey || e.altKey || e.metaKey || dialogOpen) return null;
  if (isTypingTarget(e.target)) return null;
  if (e.key === 'n' || e.key === 'N') return 'new-task';
  if (e.key === '/') return 'search';
  return null;
}
