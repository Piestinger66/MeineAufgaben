<script lang="ts">
  // Ansicht Liste: eine Zeile je Aufgabe, sortierbar per Spaltenkopf. Die Aufgaben kommen
  // schon gefiltert und sortiert aus der App.
  import { untrack } from 'svelte';
  import { colorCss } from '../lib/colors';
  import { L } from '../lib/labels.de';
  import { TITLE_MAX } from '../lib/limits';
  import { dueState, formatDate } from '../lib/tasks';
  import type { Bucket, Label, SortColumn, Task, TaskSort } from '../lib/types';
  import InlineEdit from './InlineEdit.svelte';
  import RecurIcon from './RecurIcon.svelte';

  interface Props {
    tasks: Task[];
    buckets: Bucket[];
    labels: Label[];
    today: string;
    sort: TaskSort;
    filtered: boolean;
    addRequest: number;
    onsort: (sort: TaskSort) => void;
    onaddtask: (title: string) => void;
    ontoggle: (task: Task) => void;
    onopen: (task: Task) => void;
  }
  let {
    tasks, buckets, labels, today, sort, filtered, addRequest, onsort, onaddtask, ontoggle, onopen,
  }: Props = $props();

  const COLUMNS: SortColumn[] = ['title', 'bucket', 'progress', 'priority', 'start_date', 'due_date'];
  const bucketName = $derived(new Map(buckets.map((b) => [b.id, b.name])));
  const labelById = $derived(new Map(labels.map((l) => [l.id, l])));

  let adding = $state(false);
  let handledRequest = untrack(() => addRequest);
  $effect(() => {
    if (addRequest !== handledRequest) {
      handledRequest = addRequest;
      adding = true;
    }
  });

  function sortBy(column: SortColumn) {
    const direction = sort.column === column && sort.direction === 'asc' ? 'desc' : 'asc';
    onsort({ column, direction });
  }

  const ariaSort = (column: SortColumn) =>
    sort.column !== column ? 'none' : sort.direction === 'asc' ? 'ascending' : 'descending';
</script>

<div class="list">
  {#if buckets.length}
    {#if adding}
      <InlineEdit
        label={L.taskTitle}
        maxlength={TITLE_MAX}
        onsave={(title) => {
          adding = false;
          onaddtask(title);
        }}
        oncancel={() => (adding = false)}
      />
    {:else}
      <button class="add" onclick={() => (adding = true)}>+ {L.addTask}</button>
    {/if}
  {/if}

  <table>
    <thead>
      <tr>
        <th class="check-col"><span class="sr-only">{L.progress}</span></th>
        {#each COLUMNS as column (column)}
          <th aria-sort={ariaSort(column)}>
            <button class="sort" onclick={() => sortBy(column)}>
              {L.columns[column]}
              <span aria-hidden="true">
                {sort.column === column ? (sort.direction === 'asc' ? '▲' : '▼') : ''}
              </span>
            </button>
          </th>
        {/each}
        <th>{L.columns.labels}</th>
      </tr>
    </thead>
    <tbody>
      {#each tasks as task (task.id)}
        {const done = $derived(task.progress === 'completed')}
        {const due = $derived(dueState(task, today))}
        <tr class={{ done }}>
          <td>
            <button
              class="check"
              aria-pressed={done}
              aria-label={done ? L.markOpen(task.title) : L.markDone(task.title)}
              title={done ? L.markOpen(task.title) : L.markDone(task.title)}
              onclick={() => ontoggle(task)}
            ><span aria-hidden="true">{done ? '✓' : ''}</span></button>
          </td>
          <td><button class="title" onclick={() => onopen(task)}>{task.title}</button></td>
          <td>{bucketName.get(task.bucket_id) ?? ''}</td>
          <td>{L.progressLabels[task.progress]}</td>
          <td>{L.priorityLabels[task.priority]}</td>
          <td>{task.start_date ? formatDate(task.start_date) : ''}</td>
          <td class="due {due ?? ''}">
            {task.due_date ? formatDate(task.due_date) : ''}
            <RecurIcon {task} />
          </td>
          <td>
            <span class="labels">
              {#each task.label_ids as id (id)}
                {const label = $derived(labelById.get(id))}
                {#if label}
                  <span class="chip" style:--label={colorCss(label.color)}>{label.name}</span>
                {/if}
              {/each}
            </span>
          </td>
        </tr>
      {:else}
        <tr><td colspan="8" class="muted">{filtered ? L.noMatches : L.noTasks}</td></tr>
      {/each}
    </tbody>
  </table>
</div>

<style>
  .list {
    position: relative; /* Bezugsrahmen für .sr-only, wie im Board */
    flex: 1;
    min-width: 0;
    overflow: auto;
    display: flex;
    flex-direction: column;
    gap: 0.5rem;
  }
  .add { align-self: flex-start; background: none; border-color: transparent; color: var(--accent); }
  table { border-collapse: collapse; width: 100%; background: var(--panel); border-radius: 8px; }
  th, td { text-align: left; padding: 0.35rem 0.6rem; border-bottom: 1px solid var(--border); }
  th { position: sticky; top: 0; background: var(--sidebar); font-weight: 600; white-space: nowrap; }
  th .sort { background: none; border: none; padding: 0; font-weight: 600; }
  .check-col { width: 2rem; }
  .check {
    width: 1.1rem; height: 1.1rem; padding: 0; border-radius: 50%;
    border: 1.5px solid var(--muted); background: transparent;
    font-size: 0.7rem; line-height: 1; display: grid; place-items: center;
  }
  .done .check { background: var(--accent); border-color: var(--accent); color: var(--panel); }
  .title { background: none; border: none; padding: 0; text-align: left; }
  .done .title { color: var(--muted); text-decoration: line-through; }
  td.due { white-space: nowrap; } /* ↻ bleibt neben dem Datum */
  .due.overdue { color: var(--danger); font-weight: 600; }
  .due.today { color: var(--warning); font-weight: 600; }
  .labels { display: flex; flex-wrap: wrap; gap: 0.25rem; }
  .chip {
    font-size: 0.75rem; padding: 0.05rem 0.4rem; border-radius: 4px;
    border-left: 3px solid var(--label);
    background: color-mix(in srgb, var(--label) 18%, transparent);
  }
  tbody tr:hover { background: var(--hover); }
</style>
