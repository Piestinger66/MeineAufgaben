// Globale Einstellungen für svelte-dnd-action: Ziehen per Tastatur nur mit der Leertaste
// (Enter bleibt für die Knöpfe auf der Karte frei) und deutsche Ansagen für Bildschirmleser.
//
// Tab beim Ziehen per Tastatur: Die Bibliothek verlässt sich auf die normale Tab-Reihenfolge,
// um den nächsten Bucket zu erreichen. Auf dem Board liegen dazwischen aber viele Knöpfe
// (Bucket-Menü, „Aufgabe hinzufügen“, Knöpfe der Karten) – und eine Leertaste auf einem
// davon würde ihn auslösen statt abzulegen. Darum springt Tab während des Ziehens direkt
// von Bucket zu Bucket.
import {
  setAriaStrings,
  setKeyboardDragTrigger,
  SOURCES,
  TRIGGERS,
  type DndEventInfo,
} from 'svelte-dnd-action';
import { L } from './labels.de';

/** Markiert eine Ablagezone (Attribut am Element mit use:dndzone, siehe BucketColumn). */
const ZONE_ATTRIBUTE = 'data-dnd-zone';

let keyboardDrag = false;

/** Aus jedem consider-Ereignis aufrufen: merkt sich, ob gerade per Tastatur gezogen wird. */
export function trackKeyboardDrag(info: DndEventInfo): void {
  if (info.source !== SOURCES.KEYBOARD) return;
  if (info.trigger === TRIGGERS.DRAG_STARTED) keyboardDrag = true;
  else if (info.trigger === TRIGGERS.DRAG_STOPPED) keyboardDrag = false;
}

/** Nächste bzw. vorige Zone, die das Element annimmt (die Bibliothek gibt nur ihnen tabindex 0). */
export function nextZone(
  zones: HTMLElement[],
  active: Element | null,
  backwards: boolean,
): HTMLElement | null {
  const current = zones.findIndex((zone) => zone === active || zone.contains(active));
  const ordered = backwards ? [...zones].reverse() : zones;
  const start = current < 0 ? -1 : backwards ? zones.length - 1 - current : current;
  // Nach der aktuellen Zone weitersuchen und am Ende von vorn beginnen.
  for (let step = 1; step <= ordered.length; step++) {
    const zone = ordered[(start + step) % ordered.length];
    if (zone.tabIndex === 0 && zone !== zones[current]) return zone;
  }
  return null;
}

function onTab(e: KeyboardEvent): void {
  if (!keyboardDrag || e.key !== 'Tab' || e.altKey || e.ctrlKey || e.metaKey) return;
  const zones = [...document.querySelectorAll<HTMLElement>(`[${ZONE_ATTRIBUTE}]`)];
  if (zones.length === 0) {
    keyboardDrag = false; // Board verschwunden – Ziehen ist vorbei
    return;
  }
  const target = nextZone(zones, document.activeElement, e.shiftKey);
  e.preventDefault();
  e.stopPropagation();
  target?.focus();
}

export function configureDragAndDrop(): void {
  setKeyboardDragTrigger('space');
  setAriaStrings(L.dnd);
  window.addEventListener('keydown', onTab, true);
}
