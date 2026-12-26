<script lang="ts">
  // Karte im Board. Der Kreis hakt ab, der Titel öffnet die Details.
  import { colorCss } from '../lib/colors';
  import { L } from '../lib/labels.de';
  import { checklistCount, dueState, formatDate, formatShortDate } from '../lib/tasks';
  import type { Label, Task } from '../lib/types';
  import RecurIcon from './RecurIcon.svelte';

  interface Props {
    task: Task;
    labels: Label[];
    today: string;
    ontoggle: () => void;
    onopen: () => void;
  }
  let { task, labels, today, ontoggle, onopen }: Props = $props();

  const done = $derived(task.progress === 'completed');
  const taskLabels = $derived(labels.filter((label) => task.label_ids.includes(label.id)));
  const due = $derived(dueState(task, today));
  const checklist = $derived(checklistCount(task));
  const dueText = $derived(
    !task.due_date
      ? ''
      : due === 'overdue'
        ? L.overdue(formatDate(task.due_date))
        : due === 'today'
          ? L.dueToday
          : L.dueOn(formatDate(task.due_date)),
  );
  const priorityIcon = { urgent: '‼', important: '!', medium: '', low: '↓' } as const;
</script>

<article class={['card', { done }]}>
  {#if taskLabels.length}
    <ul class="labels">
      {#each taskLabels as label (label.id)}
        <li style:--label={colorCss(label.color)}>{label.name}</li>
      {/each}
    </ul>
  {/if}
  <div class="row">
    <button
      class="check"
      aria-pressed={done}
      aria-label={done ? L.markOpen(task.title) : L.markDone(task.title)}
      title={done ? L.markOpen(task.title) : L.markDone(task.title)}
      onclick={ontoggle}
    >
      <span aria-hidden="true">{done ? '✓' : ''}</span>
    </button>
    <!-- Der Text steckt in einem Span, der den ganzen Knopf ausfüllt: svelte-dnd-action
         startet kein Ziehen, wenn die Maus auf einem Element mit „value“ (jeder <button>)
         gedrückt wird. Der Klick ohne Bewegung landet trotzdem beim Knopf. -->
    <button class="title" onclick={onopen}><span>{task.title}</span></button>
  </div>
  {#if priorityIcon[task.priority] || task.progress === 'in_progress' || task.due_date || checklist.total || task.links.length}
    <div class="meta">
      {#if priorityIcon[task.priority]}
        <span
          class="priority {task.priority}"
          role="img"
          aria-label={L.priorityLabels[task.priority]}
          title={L.priorityLabels[task.priority]}>{priorityIcon[task.priority]}</span
        >
      {/if}
      {#if task.progress === 'in_progress'}
        <span role="img" aria-label={L.progressLabels.in_progress} title={L.progressLabels.in_progress}
          >◐</span
        >
      {/if}
      {#if task.due_date}
        <span class="due {due ?? ''}" title={dueText}>
          <span class="sr-only">{dueText}</span><span aria-hidden="true"
            >{formatShortDate(task.due_date)}</span
          >
        </span>
        <RecurIcon {task} />
      {/if}
      {#if checklist.total}
        <span title={L.checklistCount(checklist.done, checklist.total)}>
          <span class="sr-only">{L.checklistCount(checklist.done, checklist.total)}</span><span
            aria-hidden="true">☑ {checklist.done}/{checklist.total}</span
          >
        </span>
      {/if}
      {#if task.links.length}
        <span title={L.linkCount(task.links.length)}>
          <span class="sr-only">{L.linkCount(task.links.length)}</span><span aria-hidden="true"
            >🔗 {task.links.length}</span
          >
        </span>
      {/if}
    </div>
  {/if}
</article>

<style>
  .card {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 0.5rem 0.6rem;
    display: flex;
    flex-direction: column;
    gap: 0.35rem;
  }
  .labels { list-style: none; margin: 0; padding: 0; display: flex; flex-wrap: wrap; gap: 0.25rem; }
  .labels li {
    font-size: 0.75rem;
    padding: 0.05rem 0.4rem;
    border-radius: 4px;
    border-left: 3px solid var(--label);
    background: color-mix(in srgb, var(--label) 18%, transparent);
  }
  .row { display: flex; align-items: flex-start; gap: 0.45rem; }
  .check {
    flex: 0 0 auto;
    width: 1.1rem;
    height: 1.1rem;
    margin-top: 0.15rem;
    padding: 0;
    border-radius: 50%;
    border: 1.5px solid var(--muted);
    background: transparent;
    font-size: 0.7rem;
    line-height: 1;
    display: grid;
    place-items: center;
  }
  .check:hover { border-color: var(--accent); }
  .done .check { background: var(--accent); border-color: var(--accent); color: var(--panel); }
  .title {
    flex: 1;
    min-width: 0;
    padding: 0;
    border: none;
    background: none;
    text-align: left;
    overflow-wrap: anywhere;
  }
  .title span { display: block; }
  .done .title { color: var(--muted); text-decoration: line-through; }
  .meta { display: flex; flex-wrap: wrap; gap: 0.6rem; font-size: 0.8rem; color: var(--muted); }
  .priority.urgent { color: var(--danger); font-weight: 700; }
  .priority.important { color: var(--warning); font-weight: 700; }
  .due.overdue { color: var(--danger); font-weight: 600; }
  .due.today { color: var(--warning); font-weight: 600; }
</style>
