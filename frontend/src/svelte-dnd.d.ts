// Ereignisse von svelte-dnd-action. Als Attachment ({@attach fromAction(dndzone, …)}) bringt die
// Bibliothek ihre Attributtypen nicht mehr selbst mit, anders als bei use:dndzone.
import type { DndEvent, Item } from 'svelte-dnd-action';

declare module 'svelte/elements' {
  // T muss heißen wie in der erweiterten Schnittstelle.
  export interface HTMLAttributes<T> {
    onconsider?: (event: CustomEvent<DndEvent<Item>>) => void;
    onfinalize?: (event: CustomEvent<DndEvent<Item>>) => void;
  }
}
