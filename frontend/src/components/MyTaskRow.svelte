<script lang="ts">
  // Zeile in „Übersicht“. Der Kreis hakt ab, der Titel öffnet die Details.
  // Darstellung wie die Karte im Board (TaskCard), dazu Farbpunkt und Name des Plans.
  import { colorCss } from '../lib/colors';
  import { L } from '../lib/labels.de';
  import { checklistCount, dueState, formatDate } from '../lib/tasks';
  import type { PlanSummary, Task } from '../lib/types';
  import RecurIcon from './RecurIcon.svelte';

  interface Props {
    task: Task;
    plan: PlanSummary | undefined;
    today: string;
    open: boolean;
    /** gerade per Schnellerfassung angelegt */
    fresh: boolean;
    ontoggle: () => void;
    onopen: () => void;
  }
  let { task, plan, today, open, fresh, ontoggle, onopen }: Props = $props();

  let row = $state<HTMLElement>();
  // Neu angelegt: in den Blick holen, sonst leuchtet sie ungesehen auf.
  $effect(() => {
    if (fresh) row?.scrollIntoView({ block: 'nearest' });
  });

  const done = $derived(task.progress === 'completed');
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
  // Nur auffällige Prioritäten zeigen – „mittel“ und „niedrig“ wären hier nur Rauschen.
  const important = $derived(task.priority === 'urgent' || task.priority === 'important');
</script>

<li bind:this={row} class="row" class:done class:open class:fresh>
  <button
    class="check"
    aria-pressed={done}
    aria-label={done ? L.markOpen(task.title) : L.markDone(task.title)}
    title={done ? L.markOpen(task.title) : L.markDone(task.title)}
    onclick={ontoggle}
  >
    <span aria-hidden="true">{done ? '✓' : ''}</span>
  </button>
  <button class="title" onclick={onopen}>{task.title}</button>
  <span class="meta">
    {#if plan}
      <span class="plan">
        <span class="dot" style:background={colorCss(plan.color)}></span>
        <span class="plan-name">{plan.name}</span>
      </span>
    {/if}
    {#if important}
      <span class="priority {task.priority}">{L.priorityLabels[task.priority]}</span>
    {/if}
    {#if task.progress === 'in_progress'}
      <span role="img" aria-label={L.progressLabels.in_progress} title={L.progressLabels.in_progress}
        >◐</span
      >
    {/if}
    {#if dueText}<span class="due {due ?? ''}">{dueText}</span>{/if}
    <RecurIcon {task} />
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
  </span>
</li>

<style>
  /* Schmal (z. B. mit offenem Panel): die Angaben rutschen unter den Titel, statt ihn zu
     quetschen oder die Liste waagrecht scrollen zu lassen. */
  .row {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.25rem 0.6rem;
    padding: 0.45rem 0.6rem;
    border-bottom: 1px solid var(--border);
  }
  .row:hover,
  .open { background: var(--hover); }
  .check {
    flex: 0 0 auto;
    width: 1.1rem;
    height: 1.1rem;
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
    flex: 1 1 12rem;
    min-width: 0;
    padding: 0;
    border: none;
    background: none;
    text-align: left;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .done .title { color: var(--muted); text-decoration: line-through; }
  .meta {
    flex: 0 1 auto;
    min-width: 0;
    margin-left: auto;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: flex-end;
    gap: 0.2rem 0.75rem;
    font-size: 0.8rem;
    color: var(--muted);
  }
  .plan { display: inline-flex; align-items: center; gap: 0.35rem; max-width: 12rem; }
  .plan-name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .dot { flex: none; width: 0.6rem; height: 0.6rem; border-radius: 50%; }
  .priority.urgent { color: var(--danger); font-weight: 700; }
  .priority.important { color: var(--warning); font-weight: 700; }
  .due.overdue { color: var(--danger); font-weight: 600; }
  .due.today { color: var(--warning); font-weight: 600; }
</style>
