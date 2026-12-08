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
  let addField: HTMLTextAreaElement | undefined = $state();
  const full = $derived(items.length >= MAX_CHECKLIST_ITEMS);
  const doneCount = $derived(items.filter((item) => item.done).length);

  function add(e: SubmitEvent) {
    e.preventDefault();
    const text = newText.trim();
    if (!text || full) return;
    onadd(text);
    newText = '';
  }

  // Einträge sind einzeilig: Umbrüche (z. B. beim Einfügen) werden zu Leerzeichen.
  const oneLine = (text: string) => text.replace(/[\r\n]+/g, ' ');

  function stripBreaks(field: HTMLTextAreaElement) {
    if (/[\r\n]/.test(field.value)) field.value = oneLine(field.value);
  }

  // Enter speichert statt einen Zeilenumbruch einzufügen (nicht während einer IME-Eingabe).
  const isEnter = (e: KeyboardEvent) => e.key === 'Enter' && !e.isComposing;

  // Ein neuer (womöglich mehrzeiliger) Eintrag schiebt das Eingabefeld nach unten, oft unter den
  // sichtbaren Rand des Panels. Wer gerade Einträge tippt, soll es weiter sehen.
  $effect(() => {
    void items.length; // nach jeder Änderung der Anzahl (läuft nach dem Neuzeichnen)
    if (addField && document.activeElement === addField) addField.scrollIntoView({ block: 'nearest' });
  });

  // Enter beim Bearbeiten: speichern (über blur) und weiter ins Feld für neue Einträge,
  // damit der Cursor nicht im Nichts landet.
  function finishEdit(field: HTMLTextAreaElement) {
    field.blur();
    if (!addField || full) return;
    addField.focus();
    addField.scrollIntoView({ block: 'nearest' });
  }

  function rename(item: ChecklistItem, input: HTMLTextAreaElement) {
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
        <textarea
          class="text"
          class:done={item.done}
          rows="1"
          value={item.text}
          maxlength={TITLE_MAX}
          aria-label={L.checklistItem}
          oninput={(e) => stripBreaks(e.currentTarget)}
          onblur={(e) => rename(item, e.currentTarget)}
          onkeydown={(e) => {
            if (isEnter(e)) {
              e.preventDefault();
              finishEdit(e.currentTarget);
            }
          }}
        ></textarea>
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
    <textarea
      bind:this={addField}
      rows="1"
      value={newText}
      maxlength={TITLE_MAX}
      placeholder={L.newChecklistItem}
      aria-label={L.newChecklistItem}
      disabled={full}
      oninput={(e) => {
        stripBreaks(e.currentTarget);
        newText = e.currentTarget.value;
      }}
      onkeydown={(e) => {
        if (isEnter(e)) {
          e.preventDefault();
          e.currentTarget.form?.requestSubmit();
        }
      }}
    ></textarea>
    <button type="submit" disabled={full}>{L.add}</button>
  </form>
  {#if full}<p class="muted">{L.checklistFull(MAX_CHECKLIST_ITEMS)}</p>{/if}
</section>

<style>
  h3 { font-size: 0.95rem; margin: 0 0 0.4rem; display: flex; gap: 0.5rem; align-items: baseline; }
  h3 .muted { font-size: 0.85rem; font-weight: normal; }
  ul { list-style: none; margin: 0 0 0.5rem; padding: 0; display: flex; flex-direction: column; gap: 0.25rem; }
  /* Lange Einträge brechen um: Das Feld wächst mit dem Text (field-sizing), statt ihn abzuschneiden. */
  textarea { field-sizing: content; resize: none; min-height: 0; overflow: hidden; overflow-wrap: anywhere; }
  li { display: grid; grid-template-columns: auto 1fr auto; gap: 0.4rem; align-items: start; }
  /* Häkchen und ✕ bleiben auf Höhe der ersten Textzeile. */
  li > input[type='checkbox'] { margin-top: 0.45rem; }
  .text { border-color: transparent; background: none; }
  .text:hover, .text:focus { border-color: var(--border); }
  .text.done { color: var(--muted); text-decoration: line-through; }
  .remove { background: none; border-color: transparent; color: var(--muted); padding: 0.1rem 0.4rem; }
  form { display: grid; grid-template-columns: 1fr auto; gap: 0.4rem; align-items: start; }
</style>
