<script lang="ts">
  // Ein Tag im Kalender: Ablagefläche für Aufgaben, im Monat mit „+n mehr“.
  import { dndzone, SOURCES, TRIGGERS, type DndEvent, type Item } from 'svelte-dnd-action';
  import { dayLabel, splitDay } from '../lib/calendar';
  import { trackKeyboardDrag } from '../lib/dnd';
  import { L } from '../lib/labels.de';
  import type { PlanSummary, Task } from '../lib/types';
  import TaskChip from './TaskChip.svelte';

  interface Props {
    day: string;
    tasks: Task[];
    /** höchstens so viele Aufgaben zeigen; Infinity = alle (Woche) */
    limit: number;
    pinnedId: number | null;
    planById: Map<number, PlanSummary>;
    today: string;
    /** gehört zum Nachbarmonat */
    outside: boolean;
    openTaskId: number | null;
    onmove: (taskId: number) => void;
    ontoggle: (task: Task) => void;
    onopen: (task: Task) => void;
    onmore: () => void;
  }
  let {
    day, tasks, limit, pinnedId, planById, today, outside, openTaskId,
    onmove, ontoggle, onopen, onmore,
  }: Props = $props();

  const split = $derived(splitDay(tasks, limit, pinnedId));
  // Während des Ziehens führt svelte-dnd-action die Liste; jede Änderung der Aufgaben
  // überschreibt sie wieder (beschreibbares $derived, wie in BucketColumn).
  let items = $derived(split.shown);
  const wrap = $derived(limit === Infinity);

  function consider(e: CustomEvent<DndEvent<Item>>) {
    const { info } = e.detail;
    items = e.detail.items as Task[];
    trackKeyboardDrag(info);
    // Tastatur: Jeder Tab-Schritt meldet „abgelegt“. Gespeichert wird erst am Schluss – sonst
    // ginge für jeden überquerten Tag eine Änderung an den Server.
    if (info.source === SOURCES.KEYBOARD && info.trigger === TRIGGERS.DRAG_STOPPED) {
      onmove(Number(info.id));
    }
  }

  function finalize(e: CustomEvent<DndEvent<Item>>) {
    const { info } = e.detail;
    items = e.detail.items as Task[];
    if (info.source === SOURCES.POINTER && info.trigger === TRIGGERS.DROPPED_INTO_ZONE) {
      onmove(Number(info.id));
    }
  }
</script>

<div class="day" class:outside class:today={day === today}>
  <span class="number" aria-hidden="true">{Number(day.slice(8))}</span>
  <div
    class="tasks"
    class:wrap
    aria-label={dayLabel(day)}
    data-dnd-zone
    use:dndzone={{
      items,
      flipDurationMs: 0,
      type: 'calendar-task',
      dropTargetStyle: {},
      dropTargetClasses: ['drop-target'],
    }}
    onconsider={consider}
    onfinalize={finalize}
  >
    {#each items as task (task.id)}
      <div>
        <TaskChip
          {task}
          plan={planById.get(task.plan_id)}
          {today}
          open={task.id === openTaskId}
          {wrap}
          ontoggle={() => ontoggle(task)}
          onopen={() => onopen(task)}
        />
      </div>
    {/each}
  </div>
  {#if split.more}
    <button class="more" aria-label={L.moreTasksOn(split.more, dayLabel(day))} onclick={onmore}>
      {L.moreTasks(split.more)}
    </button>
  {/if}
</div>

<style>
  .day {
    min-width: 0;
    display: flex;
    flex-direction: column;
    padding: 2px 4px 0;
    background: var(--panel);
    border-right: 1px solid var(--border);
    border-bottom: 1px solid var(--border);
  }
  .number {
    flex: none;
    align-self: flex-end;
    min-width: 22px;
    height: 22px;
    margin-bottom: 2px;
    padding: 0 4px;
    border-radius: 11px;
    font-size: 0.8rem;
    line-height: 22px;
    text-align: center;
  }
  .today .number { background: var(--accent); color: var(--panel); font-weight: 700; }
  .outside { background: var(--bg); }
  .outside .number { color: var(--muted); }
  .tasks {
    flex: 1;
    min-height: 0;
    overflow: hidden;
    display: flex;
    flex-direction: column;
    gap: 2px;
    border-radius: 4px;
  }
  .wrap { overflow: visible; min-height: 6rem; }
  .tasks:global(.drop-target) { outline: 1px dashed var(--accent); outline-offset: -1px; }
  .more {
    flex: none;
    height: 20px;
    padding: 0 0.3rem;
    border: none;
    background: none;
    color: var(--muted);
    font-size: 0.75rem;
    text-align: left;
  }
  .more:hover { color: var(--accent); }
</style>
