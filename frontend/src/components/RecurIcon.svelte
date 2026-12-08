<script lang="ts">
  // ↻ neben dem Datum: Tooltip mit der Regel, Bildschirmleser hören „wiederholt sich“.
  import { L } from '../lib/labels.de';
  import { summary } from '../lib/recurrence';
  import type { Task } from '../lib/types';

  let { task }: { task: Pick<Task, 'recurrence' | 'due_date'> } = $props();
</script>

{#if task.recurrence}
  <span class="recur" title={summary(task.recurrence, task.due_date)}
    ><span class="sr-only">{L.recurs}</span><span aria-hidden="true">↻</span></span
  >
{/if}

<style>
  .recur { color: var(--muted); }
</style>
