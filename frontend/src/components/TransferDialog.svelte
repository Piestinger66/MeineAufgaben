<script lang="ts">
  // Aufgabe in einen anderen Plan verschieben oder kopieren. Fehler erscheinen hier im Dialog:
  // Die Hinweisleiste der App läge dahinter. Wird vom Aufrufer per {#if} eingeblendet.
  import { untrack } from 'svelte';
  import PlanSelect from './PlanSelect.svelte';
  import { ApiError } from '../lib/api/client';
  import { getPlan } from '../lib/api/plans';
  import { L } from '../lib/labels.de';
  import { lastTarget, pickTarget } from '../lib/transfer';
  import type { Bucket, PlanSummary, Task, TransferKind, TransferTarget } from '../lib/types';

  interface Props {
    task: Task;
    plans: PlanSummary[];
    /** führt aus; wirft bei Fehlern */
    ontransfer: (kind: TransferKind, target: TransferTarget) => Promise<void>;
    onclose: () => void;
  }
  let { task, plans, ontransfer, onclose }: Props = $props();

  let dialog = $state<HTMLDialogElement>();
  let planId = $state<number | null>(
    untrack(() => pickTarget(plans, task.plan_id, lastTarget())),
  );
  let buckets = $state<Bucket[] | null>(null); // null = noch nicht geladen
  let bucketId = $state<number | null>(null);
  let reloads = $state(0);
  let busy = $state(false);
  let error = $state<string | null>(null);
  let loadError = $state<string | null>(null);

  const offered = $derived(plans.filter((plan) => !plan.archived));
  const samePlan = $derived(planId === task.plan_id);
  const ready = $derived(planId !== null && buckets !== null && !busy);

  const textOf = (e: unknown) => (e instanceof ApiError ? e.message : L.errors.unknown);

  $effect(() => {
    dialog?.showModal();
  });

  // Buckets des gewählten Plans; eine verspätete Antwort für einen anderen Plan zählt nicht.
  $effect(() => {
    void reloads;
    const id = planId;
    let stale = false;
    buckets = null;
    bucketId = null;
    loadError = null;
    if (id !== null) {
      getPlan(id).then(
        (plan) => {
          if (stale) return;
          buckets = plan.buckets;
          bucketId = plan.buckets[0]?.id ?? null;
        },
        (e) => {
          if (!stale) loadError = textOf(e);
        },
      );
    }
    return () => {
      stale = true;
    };
  });

  async function submit(kind: TransferKind) {
    if (!ready || planId === null) return;
    busy = true;
    error = null;
    try {
      await ontransfer(kind, { plan_id: planId, bucket_id: bucketId });
      onclose();
    } catch (e) {
      error = textOf(e);
      // Pläne und Buckets können sich geändert haben: Auswahl auf den neuen Stand bringen.
      if (!offered.some((plan) => plan.id === planId)) {
        planId = pickTarget(plans, task.plan_id, lastTarget());
      }
      reloads += 1;
    } finally {
      busy = false;
    }
  }
</script>

<dialog
  bind:this={dialog}
  aria-label={L.transferTitle}
  oncancel={(e) => {
    e.preventDefault();
    if (!busy) onclose();
  }}
  {onclose}
>
  <h2>{L.transferTitle}</h2>
  <div class="field">
    <span>{L.transferPlan}</span>
    <PlanSelect plans={offered} bind:value={planId} label={L.transferPlan} />
  </div>
  <label class="field">
    <span>{L.bucket}</span>
    <select bind:value={bucketId} disabled={!buckets?.length}>
      {#each buckets ?? [] as bucket (bucket.id)}
        <option value={bucket.id}>{bucket.name}</option>
      {:else}
        <option value={null}>{buckets ? L.transferNewBucket : ''}</option>
      {/each}
    </select>
  </label>
  {#if samePlan}<p class="muted">{L.transferSamePlan}</p>{/if}
  {#if error ?? loadError}<p class="error" role="alert">{error ?? loadError}</p>{/if}
  <div class="actions">
    <button onclick={onclose} disabled={busy}>{L.cancel}</button>
    <button onclick={() => submit('copy')} disabled={!ready}>{L.transferActions.copy}</button>
    <button onclick={() => submit('move')} disabled={!ready || samePlan}>
      {L.transferActions.move}
    </button>
  </div>
</dialog>

<style>
  h2 { margin: 0 0 1rem; font-size: 1.1rem; }
  .field { display: grid; grid-template-columns: 5rem 1fr; align-items: center; gap: 0.6rem; margin-bottom: 0.6rem; }
  select { min-width: 0; }
  p { margin: 0.5rem 0 0; }
  .error { color: var(--danger); }
</style>
