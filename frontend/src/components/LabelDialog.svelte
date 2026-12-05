<script lang="ts">
  // Bezeichnungen eines Plans verwalten: umbenennen, umfärben, löschen, neu anlegen.
  import type { ColorKey } from '../lib/colors';
  import { L } from '../lib/labels.de';
  import { LABEL_NAME_MAX } from '../lib/limits';
  import type { Label, LabelChanges } from '../lib/types';
  import ColorPicker from './ColorPicker.svelte';

  interface Props {
    labels: Label[];
    oncreate: (name: string, color: ColorKey) => void;
    onupdate: (id: number, changes: LabelChanges) => void;
    ondelete: (label: Label) => void;
    onclose: () => void;
  }
  let { labels, oncreate, onupdate, ondelete, onclose }: Props = $props();

  let dialog = $state<HTMLDialogElement>();
  let newName = $state('');
  let newColor = $state<ColorKey>('blau');

  $effect(() => {
    dialog?.showModal();
  });

  function rename(label: Label, input: HTMLInputElement) {
    const name = input.value.trim();
    if (name && name !== label.name) onupdate(label.id, { name });
    else input.value = label.name;
  }

  function submit(e: SubmitEvent) {
    e.preventDefault();
    const name = newName.trim();
    if (!name) return;
    oncreate(name, newColor);
    newName = '';
  }
</script>

<dialog
  bind:this={dialog}
  aria-labelledby="labels-title"
  oncancel={(e) => {
    e.preventDefault();
    onclose();
  }}
>
  <h2 id="labels-title">{L.labelsTitle}</h2>
  {#if labels.length === 0}<p class="muted">{L.noLabels}</p>{/if}
  <ul>
    {#each labels as label (label.id)}
      <li>
        <input
          value={label.name}
          maxlength={LABEL_NAME_MAX}
          aria-label={L.labelName}
          onchange={(e) => rename(label, e.currentTarget)}
        />
        <ColorPicker value={label.color} onchange={(color) => onupdate(label.id, { color })} />
        <button
          class="danger"
          aria-label={L.deleteLabel(label.name)}
          title={L.deleteLabel(label.name)}
          onclick={() => ondelete(label)}>✕</button
        >
      </li>
    {/each}
  </ul>
  <form onsubmit={submit}>
    <input bind:value={newName} maxlength={LABEL_NAME_MAX} placeholder={L.newLabel} aria-label={L.newLabel} />
    <ColorPicker value={newColor} onchange={(color) => (newColor = color)} />
    <button type="submit">{L.add}</button>
  </form>
  <div class="actions"><button onclick={onclose}>{L.close}</button></div>
</dialog>

<style>
  h2 { margin-top: 0; }
  ul { list-style: none; padding: 0; margin: 0 0 1rem; display: flex; flex-direction: column; gap: 0.75rem; }
  li, form { display: grid; grid-template-columns: 1fr auto; gap: 0.4rem; align-items: center; }
  li :global(.swatches), form :global(.swatches) { grid-column: 1 / -1; grid-row: 2; }
  /* Knopf neben das Namensfeld, Farben darunter – unabhängig von der Reihenfolge im Markup. */
  li > button, form > button { grid-column: 2; grid-row: 1; }
  form { border-top: 1px solid var(--border); padding-top: 1rem; }
</style>
