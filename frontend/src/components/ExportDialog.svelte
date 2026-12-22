<script lang="ts">
  // Offene Aufgaben mit Fälligkeit als Kalenderdatei speichern. Fehler erscheinen hier im Dialog:
  // Die Hinweisleiste der App läge dahinter. Wird vom Aufrufer per {#if} eingeblendet.
  import { untrack } from 'svelte';
  import { ApiError } from '../lib/api/client';
  import { colorCss } from '../lib/colors';
  import { L } from '../lib/labels.de';
  import type { PlanSummary } from '../lib/types';
  import { toggled } from '../lib/view';

  interface Props {
    /** aktive Pläne */
    plans: PlanSummary[];
    /** passende Aufgaben je Plan */
    counts: Map<number, number>;
    /** zuletzt abgewählt */
    excluded: number[];
    /** führt aus; wirft bei Fehlern */
    onexport: (planIds: number[], excluded: number[]) => Promise<void>;
    onclose: () => void;
  }
  let { plans, counts, excluded, onexport, onclose }: Props = $props();

  let dialog = $state<HTMLDialogElement>();
  let unchecked = $state(untrack(() => excluded));
  let busy = $state(false);
  let error = $state<string | null>(null);

  const chosen = $derived(plans.filter((plan) => !unchecked.includes(plan.id)));
  const ready = $derived(!busy && chosen.some((plan) => counts.has(plan.id)));

  $effect(() => {
    dialog?.showModal();
  });

  // close() gibt den Fokus zurück. Nicht auf das Ereignis „close“ warten: In einem verborgenen
  // Fenster kommt es verspätet.
  function close() {
    dialog?.close();
    onclose();
  }

  async function save() {
    if (!ready) return;
    busy = true;
    error = null;
    try {
      await onexport(chosen.map((plan) => plan.id), unchecked);
      close();
    } catch (e) {
      error = e instanceof ApiError ? e.message : L.errors.unknown;
    } finally {
      busy = false;
    }
  }
</script>

<dialog
  bind:this={dialog}
  aria-label={L.calendarExportTitle}
  oncancel={(e) => {
    e.preventDefault();
    if (!busy) close();
  }}
  {onclose}
>
  <h2>{L.calendarExportTitle}</h2>
  <p>{L.calendarExportInfo}</p>
  <div class="plans">
    {#each plans as plan (plan.id)}
      <label>
        <input
          type="checkbox"
          checked={!unchecked.includes(plan.id)}
          onchange={() => (unchecked = toggled(unchecked, plan.id))}
        />
        <span class="dot" style:background={colorCss(plan.color)}></span>
        <span class="name">{L.planWithCount(plan.name, counts.get(plan.id) ?? 0)}</span>
      </label>
    {:else}
      <span class="muted">{L.noPlans}</span>
    {/each}
  </div>
  <p class="muted">{L.calendarExportHint}</p>
  {#if error}<p class="error" role="alert">{error}</p>{/if}
  <div class="actions">
    <button onclick={close} disabled={busy}>{L.cancel}</button>
    <button onclick={save} disabled={!ready}>{L.calendarExportSave}</button>
  </div>
</dialog>

<style>
  h2 { margin: 0 0 0.75rem; font-size: 1.1rem; }
  p { margin: 0.75rem 0 0; }
  .plans { display: flex; flex-direction: column; gap: 0.4rem; margin-top: 0.6rem; max-height: 40vh; overflow-y: auto; }
  label { display: flex; align-items: center; gap: 0.4rem; }
  .dot { flex: none; width: 0.7rem; height: 0.7rem; border-radius: 50%; }
  .name { min-width: 0; overflow-wrap: anywhere; }
  .error { color: var(--danger); }
</style>
