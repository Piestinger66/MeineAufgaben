<script lang="ts">
  // Checkliste einer Aufgabe: abhaken, Text ändern (beim Verlassen), löschen, hinzufügen.
  import { L } from '../lib/labels.de';
  import { MAX_CHECKLIST_ITEMS, TITLE_MAX } from '../lib/limits';
  import type { ChecklistChanges, ChecklistItem } from '../lib/types';

  interface Props {
    items: ChecklistItem[];
    onadd: (text: string) => void;
    onupdate: (id: number, changes: ChecklistChanges) => void;
    ondelete: (id: number) => void;
  }
  let { items, onadd, onupdate, ondelete }: Props = $props();

  let newText = $state('');
  const full = $derived(items.length >= MAX_CHECKLIST_ITEMS);
  const doneCount = $derived(items.filter((item) => item.done).length);

  function add(e: SubmitEvent) {
    e.preventDefault();
    const text = newText.trim();
    if (!text || full) return;
    onadd(text);
    newText = '';
  }

  function rename(item: ChecklistItem, input: HTMLInputElement) {
    const text = input.value.trim();
    if (!text) input.value = item.text; // leer = verwerfen
    else if (text !== item.text) onupdate(item.id, { text });
  }
</script>

<section aria-labelledby="checklist-title">
  <h3 id="checklist-title">
    {L.checklist}
    {#if items.length}<span class="muted">{L.checklistCount(doneCount, items.length)}</span>{/if}
  </h3>
  <ul>
    {#each items as item (item.id)}
      <li>
        <input
          type="checkbox"
          checked={item.done}
          aria-label={item.text}
          onchange={(e) => onupdate(item.id, { done: e.currentTarget.checked })}
        />
        <input
          class="text"
          class:done={item.done}
          value={item.text}
          maxlength={TITLE_MAX}
          aria-label={L.checklistItem}
          onblur={(e) => rename(item, e.currentTarget)}
          onkeydown={(e) => {
            if (e.key === 'Enter') e.currentTarget.blur();
          }}
        />
        <button
          class="remove"
          aria-label={L.deleteChecklistItem(item.text)}
          title={L.deleteChecklistItem(item.text)}
          onclick={() => ondelete(item.id)}>✕</button
        >
      </li>
    {/each}
  </ul>
  <form onsubmit={add}>
    <input
      bind:value={newText}
      maxlength={TITLE_MAX}
      placeholder={L.newChecklistItem}
      aria-label={L.newChecklistItem}
      disabled={full}
    />
    <button type="submit" disabled={full}>{L.add}</button>
  </form>
  {#if full}<p class="muted">{L.checklistFull(MAX_CHECKLIST_ITEMS)}</p>{/if}
</section>

<style>
  h3 { font-size: 0.95rem; margin: 0 0 0.4rem; display: flex; gap: 0.5rem; align-items: baseline; }
  h3 .muted { font-size: 0.85rem; font-weight: normal; }
  ul { list-style: none; margin: 0 0 0.5rem; padding: 0; display: flex; flex-direction: column; gap: 0.25rem; }
  li { display: grid; grid-template-columns: auto 1fr auto; gap: 0.4rem; align-items: center; }
  .text { border-color: transparent; background: none; }
  .text:hover, .text:focus { border-color: var(--border); }
  .text.done { color: var(--muted); text-decoration: line-through; }
  .remove { background: none; border-color: transparent; color: var(--muted); padding: 0.1rem 0.4rem; }
  form { display: grid; grid-template-columns: 1fr auto; gap: 0.4rem; }
</style>
