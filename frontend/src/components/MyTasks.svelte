<script lang="ts">
  // Ansicht „Übersicht“: offene Aufgaben aller aktiven Pläne nach Fälligkeit.
  // Daten und Änderungen liegen in OpenTasks (gemeinsam mit dem Kalender).
  import { onMount, untrack } from 'svelte';
  import MyTaskRow from './MyTaskRow.svelte';
  import OpenTaskPanel from './OpenTaskPanel.svelte';
  import QuickAdd from './QuickAdd.svelte';
  import { getPlan } from '../lib/api/plans';
  import { L } from '../lib/labels.de';
  import { groupByDue } from '../lib/myTasks';
  import { OpenTasks, type OpenTasksDeps } from '../lib/openTasks.svelte';
  import type { PrintSource } from '../lib/print';
  import type { PlanSummary } from '../lib/types';

  interface Props extends OpenTasksDeps {
    plans: PlanSummary[];
    today: string;
    /** öffnet den Druckdialog der App */
    onprint: (source: () => PrintSource) => void;
  }
  let {
    plans, today, onprint, deletion, attempt, notify, refreshPlans, announceTransfer,
  }: Props = $props();

  const store = new OpenTasks(
    untrack(() => ({ deletion, attempt, notify, refreshPlans, announceTransfer })),
  );
  let searchField = $state<HTMLInputElement>();
  let quickAddRow = $state<ReturnType<typeof QuickAdd>>();
  let noDateOpen = $state(false);

  const activePlans = $derived(plans.filter((plan) => !plan.archived));
  const planById = $derived(new Map(plans.map((plan) => [plan.id, plan])));
  const groups = $derived(
    groupByDue(store.visible, today, { keep: store.keep, frozen: store.frozen }),
  );

  export function focusSearch() {
    searchField?.focus();
    searchField?.select();
  }

  /** Taste N */
  export function quickAdd() {
    quickAddRow?.focus();
  }

  /** Knopf und Strg+P. Die Namen der Bezeichnungen kennt nur der jeweilige Plan. */
  export function print() {
    return attempt(async () => {
      const labelled = store.visible.filter((task) => task.label_ids.length > 0);
      const planIds = [...new Set(labelled.map((task) => task.plan_id))];
      const details = await Promise.all(planIds.map((id) => getPlan(id)));
      const labelNames = new Map(
        details.flatMap((plan) => plan.labels.map((label) => [label.id, label.name] as const)),
      );
      onprint(() => ({
        kind: 'overview',
        title: L.myTasks,
        today,
        tasks: store.visible,
        all: store.tasks.filter((task) => task.id !== deletion.hiddenId),
        filtering: store.query.trim() !== '',
        buckets: [],
        planNames: new Map(plans.map((plan) => [plan.id, plan.name])),
        labelNames,
      }));
    });
  }

  onMount(() => {
    attempt(async () => {
      await Promise.all([store.reload(), store.loadPreferred()]);
    });
  });

  async function create(planId: number, title: string, due: string | null) {
    const created = await store.create(planId, title, due);
    if (created && due === null) noDateOpen = true; // sonst bliebe die neue Aufgabe verborgen
    return created;
  }

  function onsearchkey(e: KeyboardEvent) {
    if (e.key === 'Escape' && store.query) {
      e.preventDefault(); // TaskPanel ignoriert behandelte Esc – leert nur die Suche
      store.query = '';
    }
  }
</script>

<div class="topbar">
  <h1>{L.myTasks}</h1>
  <input
    bind:this={searchField}
    bind:value={store.query}
    type="search"
    placeholder={L.search}
    title={L.searchHint}
    aria-label={L.searchHint}
    onkeydown={onsearchkey}
  />
  <button title={L.printHint} onclick={print} disabled={!store.loaded}>{L.print}</button>
</div>

<QuickAdd
  bind:this={quickAddRow}
  plans={activePlans}
  preferred={store.preferredPlanId}
  {today}
  oncreate={create}
/>

<div class="workspace">
  <div class="groups">
    {#if store.loaded && groups.length === 0}
      <p class="muted">{store.query.trim() ? L.noSearchMatches : L.noOpenTasks}</p>
    {/if}
    {#each groups as { group, tasks: groupTasks } (group)}
      {#snippet rows()}
        <ul>
          {#each groupTasks as task (task.id)}
            <MyTaskRow
              {task}
              plan={planById.get(task.plan_id)}
              {today}
              open={task.id === store.openTaskId}
              fresh={task.id === store.fresh}
              ontoggle={() => store.toggle(task)}
              onopen={() => store.open(task)}
            />
          {/each}
        </ul>
      {/snippet}
      <section aria-label={L.dueGroups[group]}>
        {#if group === 'no_date'}
          <details open={noDateOpen} ontoggle={(e) => (noDateOpen = e.currentTarget.open)}>
            <summary>{L.groupWithCount(L.dueGroups[group], groupTasks.length)}</summary>
            {@render rows()}
          </details>
        {:else}
          <h2 class={{ overdue: group === 'overdue' }}>
            {L.groupWithCount(L.dueGroups[group], groupTasks.length)}
          </h2>
          {@render rows()}
        {/if}
      </section>
    {/each}
  </div>
  <OpenTaskPanel {store} {plans} />
</div>

<style>
  /* Kopfzeile und Arbeitsbereich wie in App.svelte (Plan-Ansicht). */
  .topbar { display: flex; align-items: center; gap: 1rem; flex-wrap: wrap; }
  h1 { font-size: 1.4rem; margin: 0; }
  input[type='search'] { width: 14rem; margin-left: auto; }
  .workspace { flex: 1; min-height: 0; display: flex; gap: 1rem; }
  .groups {
    position: relative; /* Bezugsrahmen für .sr-only, wie im Board */
    flex: 1;
    min-width: 0;
    overflow-y: auto;
    display: flex;
    flex-direction: column;
    gap: 1.25rem;
  }
  section { display: flex; flex-direction: column; gap: 0.35rem; }
  /* Gruppenüberschrift klein wie „PLÄNE“ in der Seitenleiste */
  h2,
  summary {
    font-size: 0.8rem;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    margin: 0;
    color: var(--muted);
  }
  h2.overdue { color: var(--danger); }
  summary { cursor: pointer; }
  details[open] summary { margin-bottom: 0.35rem; }
  ul { list-style: none; margin: 0; padding: 0; border-top: 1px solid var(--border); }
</style>
