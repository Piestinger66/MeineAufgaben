<script lang="ts">
  // Vor dem Drucken: was mit aufs Papier soll. Legt danach die Druckansicht an und ruft den
  // Druckdialog auf. Muss direkt unter #app stehen (siehe PrintSheet).
  import { onMount, tick } from 'svelte';
  import { ApiError } from '../lib/api/client';
  import { getPrintOptions, setPrintOptions } from '../lib/api/settings';
  import { L } from '../lib/labels.de';
  import { offersCompleted, printDocument, type PrintSource } from '../lib/print';
  import type { PrintOptions } from '../lib/types';
  import PrintSheet from './PrintSheet.svelte';

  interface Props {
    /** liefert den aktuellen Stand der Ansicht */
    source: () => PrintSource;
    onclose: () => void;
  }
  let { source, onclose }: Props = $props();

  let dialog = $state<HTMLDialogElement>();
  let printButton = $state<HTMLButtonElement>();
  let options = $state<PrintOptions>({ details: false, completed: false });
  let busy = $state(true); // bis die gemerkten Häkchen da sind
  let printing = $state(false);
  let error = $state<string | null>(null);

  const current = $derived(source());
  const doc = $derived(printDocument(current, options.completed));

  onMount(async () => {
    dialog?.showModal();
    try {
      options = await getPrintOptions();
    } catch {
      // Standardwerte genügen; ein echtes Problem meldet sich beim Speichern.
    } finally {
      busy = false;
    }
    await tick(); // vorher war der Knopf gesperrt
    printButton?.focus(); // Strg+P, Enter druckt
  });

  const finished = () => onclose();
  $effect(() => () => window.removeEventListener('afterprint', finished));

  function close() {
    dialog?.close();
    onclose();
  }

  async function print() {
    if (busy || doc.count === 0) return;
    busy = true;
    error = null;
    try {
      await setPrintOptions({ ...options });
    } catch (e) {
      error = e instanceof ApiError ? e.message : L.errors.unknown;
      busy = false;
      return;
    }
    dialog?.close();
    printing = true;
    await tick(); // die Druckansicht muss stehen, bevor der Browser sie aufnimmt
    // Erst danach abräumen – falls print() zurückkehrt, bevor der Druckdialog zu ist.
    window.addEventListener('afterprint', finished, { once: true });
    window.print();
  }
</script>

<dialog
  bind:this={dialog}
  aria-label={L.printTitle}
  oncancel={(e) => {
    e.preventDefault();
    close();
  }}
>
  <h2>{L.printTitle}</h2>
  <div class="options">
    <label><input type="checkbox" bind:checked={options.details} disabled={busy} />{L.printDetails}</label>
    {#if offersCompleted(current)}
      <label><input type="checkbox" bind:checked={options.completed} disabled={busy} />{L.printCompleted}</label>
    {/if}
  </div>
  <p class="muted" role="status">
    {L.printCount(doc.count)}
    {#if doc.filtered}{L.printFiltered(doc.filtered.shown, doc.filtered.total)}.{/if}
  </p>
  {#if error}<p class="error" role="alert">{error}</p>{/if}
  <div class="actions">
    <button onclick={close}>{L.cancel}</button>
    <button bind:this={printButton} onclick={print} disabled={busy || doc.count === 0}>{L.print}</button>
  </div>
</dialog>

{#if printing}
  <PrintSheet {doc} today={current.today} details={options.details} />
{/if}

<style>
  h2 { margin: 0 0 0.75rem; font-size: 1.1rem; }
  p { margin: 0.75rem 0 0; }
  .options { display: flex; flex-direction: column; gap: 0.4rem; }
  label { display: flex; align-items: center; gap: 0.4rem; }
</style>
