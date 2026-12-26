<script lang="ts">
  // Filter des Plans: vier Gruppen Kontrollkästchen. Jede Änderung geht sofort an die App.
  import { colorCss } from '../lib/colors';
  import { L } from '../lib/labels.de';
  import { PRIORITY_ORDER, PROGRESS_ORDER } from '../lib/tasks';
  import type { Label, TaskFilter } from '../lib/types';
  import { DUE_FILTERS, filterCount, toggled } from '../lib/view';
  import Menu from './Menu.svelte';

  interface Props {
    filter: TaskFilter;
    labels: Label[];
    onchange: (filter: TaskFilter) => void;
  }
  let { filter, labels, onchange }: Props = $props();

  const count = $derived(filterCount(filter));
</script>

<Menu label={L.filter} kind="dialog" align="right">
  {#snippet button()}
    <span class={{ active: count > 0 }}>{count ? L.filterWithCount(count) : L.filter}</span>
  {/snippet}
  {#snippet children()}
    <div class="groups">
      <fieldset>
        <legend>{L.filterDue}</legend>
        {#each DUE_FILTERS as due (due)}
          <label>
            <input
              type="checkbox"
              checked={filter.due.includes(due)}
              onchange={() => onchange({ ...filter, due: toggled(filter.due, due) })}
            />
            {L.dueLabels[due]}
          </label>
        {/each}
      </fieldset>
      <fieldset>
        <legend>{L.priority}</legend>
        {#each PRIORITY_ORDER as priority (priority)}
          <label>
            <input
              type="checkbox"
              checked={filter.priority.includes(priority)}
              onchange={() => onchange({ ...filter, priority: toggled(filter.priority, priority) })}
            />
            {L.priorityLabels[priority]}
          </label>
        {/each}
      </fieldset>
      <fieldset>
        <legend>{L.progress}</legend>
        {#each PROGRESS_ORDER as progress (progress)}
          <label>
            <input
              type="checkbox"
              checked={filter.progress.includes(progress)}
              onchange={() => onchange({ ...filter, progress: toggled(filter.progress, progress) })}
            />
            {L.progressLabels[progress]}
          </label>
        {/each}
      </fieldset>
      {#if labels.length}
        <fieldset>
          <legend>{L.labelsTitle}</legend>
          {#each labels as label (label.id)}
            <label>
              <input
                type="checkbox"
                checked={filter.label_ids.includes(label.id)}
                onchange={() =>
                  onchange({ ...filter, label_ids: toggled(filter.label_ids, label.id) })}
              />
              <span class="chip" style:--label={colorCss(label.color)}>{label.name}</span>
            </label>
          {/each}
        </fieldset>
      {/if}
    </div>
  {/snippet}
</Menu>

<style>
  .active { color: var(--accent); font-weight: 600; }
  .groups {
    display: grid;
    grid-template-columns: repeat(2, minmax(9rem, 1fr));
    gap: 0.75rem;
    padding: 0.4rem;
  }
  fieldset { border: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 0.2rem; }
  legend { font-weight: 600; font-size: 0.85rem; margin-bottom: 0.2rem; }
  label { display: flex; align-items: center; gap: 0.4rem; font-size: 0.9rem; }
  .chip {
    padding: 0 0.35rem;
    border-left: 3px solid var(--label);
    border-radius: 4px;
    background: color-mix(in srgb, var(--label) 18%, transparent);
  }
</style>
