<script lang="ts">
  // Aufgabe im Kalender: eine Zeile mit Planfarbe. Der Kreis hakt ab, der Titel öffnet die Details.
  import { colorCss } from '../lib/colors';
  import { L } from '../lib/labels.de';
  import { dueState } from '../lib/tasks';
  import type { PlanSummary, Task } from '../lib/types';
  import RecurIcon from './RecurIcon.svelte';

  interface Props {
    task: Task;
    plan: PlanSummary | undefined;
    today: string;
    open: boolean;
    /** gerade per Schnellerfassung angelegt */
    fresh: boolean;
    /** Woche: Titel darf umbrechen. */
    wrap: boolean;
    ontoggle: () => void;
    onopen: () => void;
  }
  let { task, plan, today, open, fresh, wrap, ontoggle, onopen }: Props = $props();

  let chip = $state<HTMLElement>();
  // Das Panel nimmt dem Kalender Platz weg: die geöffnete Aufgabe im Blick behalten.
  // Eine neu angelegte ebenso, sonst leuchtet sie ungesehen auf.
  $effect(() => {
    if (open || fresh) chip?.scrollIntoView({ block: 'nearest', inline: 'nearest' });
  });

  const done = $derived(task.progress === 'completed');
  const overdue = $derived(dueState(task, today) === 'overdue');
  const priorityIcon = { urgent: '‼', important: '!', medium: '', low: '' } as const;
  // Was im Raster nur als Farbe oder Zeichen zu sehen ist, steht im Tooltip in Worten.
  const hint = $derived(
    [
      task.title,
      plan?.name,
      priorityIcon[task.priority] && L.priorityLabels[task.priority],
      overdue && L.dueGroups.overdue,
      !task.due_date && L.startsOnly,
    ]
      .filter(Boolean)
      .join(' · '),
  );
</script>

<div
  bind:this={chip}
  class="chip"
  class:done
  class:open
  class:fresh
  class:wrap
  class:overdue
  style:--plan={plan ? colorCss(plan.color) : 'var(--border)'}
>
  <button
    class="check"
    aria-pressed={done}
    aria-label={done ? L.markOpen(task.title) : L.markDone(task.title)}
    title={done ? L.markOpen(task.title) : L.markDone(task.title)}
    onclick={ontoggle}
  >
    <span aria-hidden="true">{done ? '✓' : ''}</span>
  </button>
  <!-- Text im Span: svelte-dnd-action zieht nicht, wenn die Maus direkt auf dem Knopf liegt
       (siehe TaskCard). -->
  <button class="title" title={hint} aria-label={hint} onclick={onopen}><span>{task.title}</span></button>
  {#if priorityIcon[task.priority]}
    <span class="priority {task.priority}" aria-hidden="true">{priorityIcon[task.priority]}</span>
  {/if}
  <RecurIcon {task} />
</div>

<style>
  .chip {
    display: flex;
    align-items: center;
    gap: 0.3rem;
    height: var(--chip);
    padding: 0 0.3rem;
    font-size: 0.8rem;
    /* Fläche neutral statt in Planfarbe getönt: Rot für „überfällig“ wäre sonst kaum lesbar. */
    border: 1px solid var(--border);
    border-left: 4px solid var(--plan);
    border-radius: 4px;
    background: var(--card);
  }
  .wrap { height: auto; min-height: var(--chip); align-items: flex-start; padding-block: 0.25rem; }
  .chip:hover,
  .open { background: var(--hover); }
  .check {
    flex: none;
    width: 0.9rem;
    height: 0.9rem;
    margin-top: 1px;
    padding: 0;
    border-radius: 50%;
    border: 1.5px solid var(--muted);
    background: transparent;
    font-size: 0.6rem;
    line-height: 1;
    display: grid;
    place-items: center;
  }
  .check:hover { border-color: var(--accent); }
  .done .check { background: var(--accent); border-color: var(--accent); color: var(--panel); }
  .title { flex: 1; min-width: 0; padding: 0; border: none; background: none; text-align: left; }
  .title span { display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .wrap .title span { white-space: normal; overflow-wrap: anywhere; hyphens: auto; }
  .overdue .title { color: var(--danger); }
  .done .title { color: var(--muted); text-decoration: line-through; }
  .priority { font-weight: 700; }
  .urgent { color: var(--danger); }
  .important { color: var(--warning); }
  button:focus-visible { outline-offset: -1px; }
</style>
