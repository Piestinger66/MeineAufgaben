// Tastenkürzel: N = neue Aufgabe, / = Suche – nie beim Tippen, nie mit Strg/Alt. Strg+P = Drucken,
// auch beim Tippen. Alle nicht bei offenem Dialog.
export type Shortcut = 'new-task' | 'search' | 'print';

function isTypingTarget(target: EventTarget | null): boolean {
  const el = target as { tagName?: string; isContentEditable?: boolean } | null;
  if (!el?.tagName) return false;
  return el.isContentEditable === true || ['INPUT', 'TEXTAREA', 'SELECT'].includes(el.tagName);
}

export function shortcutFor(e: KeyboardEvent, dialogOpen: boolean): Shortcut | null {
  if (e.defaultPrevented || e.altKey || dialogOpen) return null;
  if (e.ctrlKey && !e.shiftKey && !e.metaKey && e.key.toLowerCase() === 'p') return 'print';
  if (e.ctrlKey || e.metaKey) return null;
  if (isTypingTarget(e.target)) return null;
  if (e.key === 'n' || e.key === 'N') return 'new-task';
  if (e.key === '/') return 'search';
  return null;
}
