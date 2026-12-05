<script lang="ts">
  // Deutlicher Hinweis, solange Filter oder Suche Aufgaben ausblenden.
  import { L } from '../lib/labels.de';

  interface Props {
    shown: number;
    total: number;
    board: boolean;
    onclear: () => void;
  }
  let { shown, total, board, onclear }: Props = $props();
</script>

<div class="notice" role="status">
  <span>{board ? `${L.filterActive(shown, total)} ${L.dragOff}` : L.filterActive(shown, total)}</span>
  <button onclick={onclear}>{L.clearFilter}</button>
</div>

<style>
  .notice {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    padding: 0.4rem 0.75rem;
    border: 1px solid var(--accent);
    border-radius: 6px;
    background: color-mix(in srgb, var(--accent) 10%, transparent);
  }
  button { white-space: nowrap; }
</style>
