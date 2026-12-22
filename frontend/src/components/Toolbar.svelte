<script lang="ts">
  // Rechts im Kopf des Plans: Board/Liste, Suche, Filter, Drucken.
  import { L } from '../lib/labels.de';
  import type { Label, TaskFilter, ViewKind } from '../lib/types';
  import FilterMenu from './FilterMenu.svelte';

  interface Props {
    view: ViewKind;
    query: string;
    filter: TaskFilter;
    labels: Label[];
    onview: (view: ViewKind) => void;
    onquery: (query: string) => void;
    onfilter: (filter: TaskFilter) => void;
    onprint: () => void;
  }
  let { view, query, filter, labels, onview, onquery, onfilter, onprint }: Props = $props();

  let searchField = $state<HTMLInputElement>();

  /** Für das Tastenkürzel „/“. */
  export function focusSearch() {
    searchField?.focus();
    searchField?.select();
  }

  function onsearchkey(e: KeyboardEvent) {
    // Esc leert die Suche – und schließt dann nicht zusätzlich das Aufgabenpanel.
    if (e.key === 'Escape' && query) {
      e.preventDefault();
      onquery('');
    }
  }
</script>

<div class="toolbar">
  <div class="switch" role="group" aria-label={L.viewLabel}>
    {#each ['board', 'list'] as const as kind (kind)}
      <button aria-pressed={view === kind} onclick={() => onview(kind)}>{L.viewLabels[kind]}</button>
    {/each}
  </div>
  <input
    bind:this={searchField}
    type="search"
    value={query}
    maxlength="100"
    placeholder={L.search}
    title={L.searchHint}
    aria-label={L.searchHint}
    oninput={(e) => onquery(e.currentTarget.value)}
    onkeydown={onsearchkey}
  />
  <FilterMenu {filter} {labels} onchange={onfilter} />
  <button title={L.printHint} onclick={onprint}>{L.print}</button>
</div>

<style>
  .toolbar { display: flex; align-items: center; gap: 0.6rem; margin-left: auto; }
  .switch { display: flex; }
  .switch button { border-radius: 0; }
  .switch button:first-child { border-radius: 6px 0 0 6px; }
  .switch button:last-child { border-radius: 0 6px 6px 0; border-left: none; }
  .switch button[aria-pressed='true'] { background: var(--accent); border-color: var(--accent); color: var(--panel); }
  input[type='search'] { width: 14rem; }
</style>
