<script lang="ts">
  // Einträge „Übersicht“ und „Kalender“, darunter die Pläne; archivierte eingeklappt unten.
  import { colorCss } from '../lib/colors';
  import { L } from '../lib/labels.de';
  import { NAME_MAX } from '../lib/limits';
  import { splitPlans } from '../lib/plans';
  import type { PlanSummary, ViewMode } from '../lib/types';
  import InlineEdit from './InlineEdit.svelte';

  type OverallView = Exclude<ViewMode, 'plan'>;
  const overall: { view: OverallView; icon: string; name: string }[] = [
    { view: 'my_tasks', icon: '☑', name: L.myTasks },
    { view: 'calendar', icon: '▦', name: L.calendar },
  ];

  interface Props {
    plans: PlanSummary[];
    currentId: number | null;
    mode: ViewMode;
    onview: (view: OverallView) => void;
    onopen: (id: number) => void;
    oncreate: (name: string) => void;
  }
  let { plans, currentId, mode, onview, onopen, oncreate }: Props = $props();

  let creating = $state(false);
  const groups = $derived(splitPlans(plans));
</script>

{#snippet planList(list: PlanSummary[])}
  <ul>
    {#each list as plan (plan.id)}
      <li>
        <button
          class="plan"
          class:current={plan.id === currentId}
          aria-current={plan.id === currentId ? 'page' : undefined}
          onclick={() => onopen(plan.id)}
        >
          <span class="dot" style:background={colorCss(plan.color)}></span>
          <span class="name">{plan.name}</span>
        </button>
      </li>
    {/each}
  </ul>
{/snippet}

<nav aria-label={L.plans}>
  <div class="overall">
    {#each overall as { view, icon, name } (view)}
      <button
        class="plan"
        class:current={mode === view}
        aria-current={mode === view ? 'page' : undefined}
        onclick={() => onview(view)}
      >
        <span class="icon" aria-hidden="true">{icon}</span>
        <span class="name">{name}</span>
      </button>
    {/each}
  </div>

  <h2>{L.plans}</h2>
  {@render planList(groups.active)}
  {#if groups.active.length === 0}<p class="muted">{L.noPlans}</p>{/if}

  {#if creating}
    <InlineEdit
      label={L.newPlanName}
      maxlength={NAME_MAX}
      onsave={(name) => {
        creating = false;
        oncreate(name);
      }}
      oncancel={() => (creating = false)}
    />
  {:else}
    <button class="add" onclick={() => (creating = true)}>+ {L.newPlan}</button>
  {/if}

  {#if groups.archived.length > 0}
    <details>
      <summary>{L.archivedPlans(groups.archived.length)}</summary>
      {@render planList(groups.archived)}
    </details>
  {/if}
</nav>

<style>
  nav { display: flex; flex-direction: column; gap: 0.4rem; }
  h2 { font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.05em; margin: 0; }
  ul { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 2px; }
  .plan {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    width: 100%;
    text-align: left;
    background: none;
    border: none;
    border-radius: 6px;
  }
  .plan:hover { background: var(--hover); }
  .current { background: var(--hover); font-weight: 600; }
  .dot { flex: none; width: 0.7rem; height: 0.7rem; border-radius: 50%; }
  /* so breit wie der Farbpunkt, damit die Namen bündig stehen */
  .icon { flex: none; width: 0.7rem; display: grid; place-items: center; font-size: 0.85rem; }
  .overall { display: flex; flex-direction: column; gap: 2px; margin-bottom: 0.75rem; }
  .name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .add { align-self: flex-start; background: none; border-color: transparent; color: var(--accent); }
  details { margin-top: 0.75rem; }
  summary { cursor: pointer; color: var(--muted); font-size: 0.9rem; }
</style>
