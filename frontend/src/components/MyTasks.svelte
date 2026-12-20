<script lang="ts">
  // Ansicht „Übersicht“: offene Aufgaben aller aktiven Pläne nach Fälligkeit.
  // Daten und Änderungen liegen in OpenTasks (gemeinsam mit dem Kalender).
  import { onMount, untrack } from 'svelte';
  import MyTaskRow from './MyTaskRow.svelte';
  import OpenTaskPanel from './OpenTaskPanel.svelte';
  import { L } from '../lib/labels.de';
  import { groupByDue } from '../lib/myTasks';
  import { OpenTasks, type OpenTasksDeps } from '../lib/openTasks.svelte';
  import type { PlanSummary } from '../lib/types';

  interface Props extends OpenTasksDeps {
    plans: PlanSummary[];
    today: string;
  }
  let { plans, today, deletion, attempt, notify }: Props = $props();

  const store = new OpenTasks(untrack(() => ({ deletion, attempt, notify })));
  let searchField = $state<HTMLInputElement>();

  const planById = $derived(new Map(plans.map((plan) => [plan.id, plan])));
  const groups = $derived(
    groupByDue(store.visible, today, { keep: store.keep, frozen: store.frozen }),
  );

  export function focusSearch() {
    searchField?.focus();
    searchField?.select();
  }

  onMount(() => {
    attempt(store.reload);
  });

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
</div>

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
              ontoggle={() => store.toggle(task)}
              onopen={() => store.open(task)}
            />
          {/each}
        </ul>
      {/snippet}
      <section aria-label={L.dueGroups[group]}>
        {#if group === 'no_date'}
          <details>
            <summary>{L.groupWithCount(L.dueGroups[group], groupTasks.length)}</summary>
            {@render rows()}
          </details>
        {:else}
          <h2 class:overdue={group === 'overdue'}>
            {L.groupWithCount(L.dueGroups[group], groupTasks.length)}
          </h2>
          {@render rows()}
        {/if}
      </section>
    {/each}
  </div>
  <OpenTaskPanel {store} />
</div>

<style>
  /* Kopfzeile und Arbeitsbereich wie in App.svelte (Plan-Ansicht). */
  .topbar { display: flex; align-items: center; gap: 1rem; flex-wrap: wrap; }
  h1 { font-size: 1.4rem; margin: 0; }
  input[type='search'] { width: 14rem; margin-left: auto; }
  .workspace { flex: 1; min-height: 0; display: flex; gap: 1rem; }
  .groups { flex: 1; min-width: 0; overflow-y: auto; display: flex; flex-direction: column; gap: 1.25rem; }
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
