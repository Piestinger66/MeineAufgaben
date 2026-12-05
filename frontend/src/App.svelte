<script lang="ts">
  // Hülle: lädt Pläne, hält den geöffneten Plan und führt Änderungen über die API aus.
  // Nach jeder Änderung wird neu geladen – einfach und bei den Datenmengen schnell genug.
  import { onMount } from 'svelte';
  import Board from './components/Board.svelte';
  import ConfirmDialog from './components/ConfirmDialog.svelte';
  import LabelDialog from './components/LabelDialog.svelte';
  import PlanHeader from './components/PlanHeader.svelte';
  import Sidebar from './components/Sidebar.svelte';
  import { ApiError, getInfo } from './lib/api/client';
  import * as api from './lib/api/plans';
  import { L } from './lib/labels.de';
  import { moveBucket, pickStartPlan } from './lib/plans';
  import type { Bucket, Label, PlanChanges, PlanDetail, PlanSummary } from './lib/types';

  interface Confirmation {
    message: string;
    label: string;
    run: () => Promise<void>;
  }

  let version = $state<string | null>(null);
  let plans = $state<PlanSummary[]>([]);
  let plan = $state<PlanDetail | null>(null);
  let error = $state<string | null>(null);
  let showLabels = $state(false);
  let confirmation = $state<Confirmation | null>(null);

  async function attempt(action: () => Promise<void>) {
    error = null;
    try {
      await action();
    } catch (e) {
      error = e instanceof ApiError ? e.message : L.errors.unknown;
    }
  }

  async function refreshPlans() {
    plans = await api.listPlans();
  }

  async function openPlan(id: number | null) {
    plan = id === null ? null : await api.getPlan(id);
    await api.setCurrentPlan(id);
  }

  async function reloadPlan() {
    if (plan) plan = await api.getPlan(plan.id);
  }

  onMount(() =>
    attempt(async () => {
      const [info, list, current] = await Promise.all([
        getInfo(),
        api.listPlans(),
        api.getCurrentPlan(),
      ]);
      version = info.version;
      plans = list;
      await openPlan(pickStartPlan(list, current.plan_id));
    }),
  );

  const createPlan = (name: string) =>
    attempt(async () => {
      const created = await api.createPlan({ name });
      await refreshPlans();
      await openPlan(created.id);
    });

  const changePlan = (changes: PlanChanges) =>
    attempt(async () => {
      if (!plan) return;
      plan = await api.updatePlan(plan.id, changes);
      await refreshPlans();
    });

  function askDeletePlan() {
    if (!plan) return;
    const { id, name } = plan;
    confirmation = {
      message: L.confirmDeletePlan(name),
      label: L.deletePlan,
      run: async () => {
        await api.deletePlan(id);
        await refreshPlans();
        await openPlan(pickStartPlan(plans, null));
      },
    };
  }

  const addBucket = (name: string) =>
    attempt(async () => {
      if (!plan) return;
      await api.createBucket(plan.id, name);
      await reloadPlan();
    });

  const renameBucket = (id: number, name: string) =>
    attempt(async () => {
      await api.renameBucket(id, name);
      await reloadPlan();
    });

  const shiftBucket = (id: number, direction: -1 | 1) =>
    attempt(async () => {
      if (!plan) return;
      const ids = moveBucket(plan.buckets, id, direction);
      if (!ids) return;
      await api.reorderBuckets(plan.id, ids);
      await reloadPlan();
    });

  function askDeleteBucket(bucket: Bucket) {
    confirmation = {
      message: L.confirmDeleteBucket(bucket.name),
      label: L.deleteBucket,
      run: async () => {
        await api.deleteBucket(bucket.id);
        await reloadPlan();
      },
    };
  }

  function askDeleteLabel(label: Label) {
    confirmation = {
      message: L.confirmDeleteLabel(label.name),
      label: L.delete,
      run: async () => {
        await api.deleteLabel(label.id);
        await reloadPlan();
      },
    };
  }

  function confirm() {
    const pending = confirmation;
    confirmation = null;
    if (pending) attempt(pending.run);
  }
</script>

<div class="layout">
  <aside class="sidebar">
    <div class="brand">{L.appName}</div>
    <Sidebar
      {plans}
      currentId={plan?.id ?? null}
      onopen={(id) => attempt(() => openPlan(id))}
      oncreate={createPlan}
    />
    <footer class="muted">{#if version}{L.version(version)}{/if}</footer>
  </aside>

  <main>
    {#if error}
      <div class="error-bar" role="alert">
        <span>{error}</span>
        <button aria-label={L.close} title={L.close} onclick={() => (error = null)}>✕</button>
      </div>
    {/if}

    {#if plan}
      <PlanHeader
        {plan}
        onrename={(name) => changePlan({ name })}
        oncolor={(color) => changePlan({ color })}
        onarchive={(archived) => changePlan({ archived })}
        ondelete={askDeletePlan}
        onlabels={() => (showLabels = true)}
      />
      <Board
        {plan}
        onadd={addBucket}
        onrename={renameBucket}
        onmove={shiftBucket}
        ondelete={askDeleteBucket}
      />
    {:else}
      <p class="muted">{L.noPlanSelected}</p>
    {/if}
  </main>
</div>

{#if showLabels && plan}
  <LabelDialog
    labels={plan.labels}
    oncreate={(name, color) =>
      attempt(async () => {
        if (!plan) return;
        await api.createLabel(plan.id, name, color);
        await reloadPlan();
      })}
    onupdate={(id, changes) =>
      attempt(async () => {
        await api.updateLabel(id, changes);
        await reloadPlan();
      })}
    ondelete={askDeleteLabel}
    onclose={() => (showLabels = false)}
  />
{/if}

{#if confirmation}
  <ConfirmDialog
    message={confirmation.message}
    confirmLabel={confirmation.label}
    onconfirm={confirm}
    oncancel={() => (confirmation = null)}
  />
{/if}

<style>
  .layout { display: grid; grid-template-columns: 240px 1fr; height: 100%; }
  .sidebar {
    display: flex;
    flex-direction: column;
    gap: 1rem;
    padding: 1rem;
    background: var(--sidebar);
    border-right: 1px solid var(--border);
    overflow-y: auto;
  }
  .brand { font-size: 1.2rem; font-weight: 600; }
  footer { margin-top: auto; font-size: 0.8rem; }
  main {
    display: flex;
    flex-direction: column;
    gap: 1rem;
    padding: 1rem 1.5rem;
    overflow: auto;
    min-width: 0;
  }
  .error-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    padding: 0.5rem 0.75rem;
    border: 1px solid var(--danger);
    border-radius: 6px;
    color: var(--danger);
  }
  .error-bar button { background: none; border: none; color: inherit; }
</style>
