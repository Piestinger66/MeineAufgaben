<script lang="ts">
  // Kopf des geöffneten Plans: Name mit Planmenü.
  import type { ColorKey } from '../lib/colors';
  import { colorCss } from '../lib/colors';
  import { L } from '../lib/labels.de';
  import { NAME_MAX } from '../lib/limits';
  import type { PlanDetail } from '../lib/types';
  import ColorPicker from './ColorPicker.svelte';
  import InlineEdit from './InlineEdit.svelte';
  import Menu from './Menu.svelte';

  interface Props {
    plan: PlanDetail;
    /** erledigte Aufgaben im ganzen Plan, auch ausgefilterte */
    completedCount: number;
    onrename: (name: string) => void;
    oncolor: (color: ColorKey) => void;
    onarchive: (archived: boolean) => void;
    ondeletecompleted: () => void;
    ondelete: () => void;
    onlabels: () => void;
  }
  let {
    plan, completedCount, onrename, oncolor, onarchive, ondeletecompleted, ondelete, onlabels,
  }: Props = $props();

  let renaming = $state(false);
</script>

<header>
  <span class="dot" style:background={colorCss(plan.color)}></span>
  {#if renaming}
    <InlineEdit
      value={plan.name}
      label={L.planName}
      maxlength={NAME_MAX}
      onsave={(name) => {
        renaming = false;
        onrename(name);
      }}
      oncancel={() => (renaming = false)}
    />
  {:else}
    <Menu label={L.planMenu} plain>
      {#snippet button()}
        <h1>{plan.name}</h1>
        <span aria-hidden="true">▾</span>
      {/snippet}
      {#snippet children(close)}
        <button role="menuitem" onclick={() => { close(); renaming = true; }}>{L.rename}</button>
        <button role="menuitem" onclick={() => { close(); onlabels(); }}>{L.manageLabels}</button>
        <div class="colors">
          <span class="muted">{L.color}</span>
          <ColorPicker value={plan.color} onchange={(color) => { close(); oncolor(color); }} />
        </div>
        <hr />
        <button role="menuitem" onclick={() => { close(); onarchive(!plan.archived); }}>
          {plan.archived ? L.unarchive : L.archive}
        </button>
        <button
          role="menuitem"
          class="danger"
          disabled={completedCount === 0}
          onclick={() => { close(); ondeletecompleted(); }}
        >
          {L.deleteCompletedCount(completedCount)}
        </button>
        <button role="menuitem" class="danger" onclick={() => { close(); ondelete(); }}>
          {L.deletePlan}
        </button>
      {/snippet}
    </Menu>
  {/if}
  {#if plan.archived}<span class="badge">{L.archivedBadge}</span>{/if}
</header>

<style>
  header { display: flex; align-items: center; gap: 0.5rem; }
  .dot { flex: none; width: 1rem; height: 1rem; border-radius: 50%; }
  h1 { font-size: 1.4rem; margin: 0; }
  .colors { display: flex; flex-direction: column; gap: 0.3rem; padding: 0.35rem 0.5rem; }
  .badge {
    font-size: 0.8rem;
    padding: 0.1rem 0.5rem;
    border: 1px solid var(--border);
    border-radius: 999px;
    color: var(--muted);
  }
</style>
