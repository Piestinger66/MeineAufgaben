<script lang="ts">
  // Ein Tag im Kalender: Ablagefläche für Aufgaben, im Monat mit „+n mehr“.
  // „+“ und Aufklappfeld liegen außerhalb der Ablagefläche – sonst hielte svelte-dnd-action sie
  // für Ziehobjekte.
  import { fromAction } from 'svelte/attachments';
  import { dndzone, SOURCES, TRIGGERS, type DndEvent, type Item } from 'svelte-dnd-action';
  import { dayLabel, splitDay } from '../lib/calendar';
  import { trackKeyboardDrag } from '../lib/dnd';
  import { L } from '../lib/labels.de';
  import type { PlanSummary, Task } from '../lib/types';
  import CalendarQuickAdd from './CalendarQuickAdd.svelte';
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
    /** gerade per Schnellerfassung angelegt */
    freshId: number | null;
    /** Pläne für die Schnellerfassung; ohne Pläne kein „+“ */
    quickPlans: PlanSummary[];
    preferred: number | null;
    /** Aufklappfeld offen */
    adding: boolean;
    addAbove: boolean;
    addLeft: boolean;
    onadd: () => void;
    oncloseadd: () => void;
    oncreate: (planId: number, title: string) => Promise<boolean>;
    onmove: (taskId: number) => void;
    ontoggle: (task: Task) => void;
    onopen: (task: Task) => void;
    onmore: () => void;
  }
  let {
    day, tasks, limit, pinnedId, planById, today, outside, openTaskId, freshId,
    quickPlans, preferred, adding, addAbove, addLeft, onadd, oncloseadd, oncreate,
    onmove, ontoggle, onopen, onmore,
  }: Props = $props();

  let head = $state<HTMLElement>();
  let addButton = $state<HTMLButtonElement>();

  const split = $derived(splitDay(tasks, limit, pinnedId));
  // Während des Ziehens führt svelte-dnd-action die Liste; jede Änderung der Aufgaben
  // überschreibt sie wieder (beschreibbares $derived, wie in BucketColumn).
  let items = $derived(split.shown);
  const wrap = $derived(limit === Infinity);

  function closeAdd(refocus: boolean) {
    if (refocus) addButton?.focus();
    oncloseadd();
  }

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

<div class={['day', { outside, today: day === today }]}>
  <div class="head" bind:this={head}>
    {#if quickPlans.length}
      <button
        bind:this={addButton}
        class={['add', { shown: adding }]}
        aria-label={L.quickAddDay(dayLabel(day))}
        title={L.quickAddDay(dayLabel(day))}
        aria-expanded={adding}
        onclick={() => (adding ? closeAdd(true) : onadd())}><span aria-hidden="true">+</span></button
      >
    {/if}
    <span class="number" aria-hidden="true">{Number(day.slice(8))}</span>
    {#if adding && quickPlans.length}
      <CalendarQuickAdd
        label={L.quickAddDay(dayLabel(day))}
        plans={quickPlans}
        {preferred}
        anchor={head}
        above={addAbove}
        toLeft={addLeft}
        {oncreate}
        onclose={closeAdd}
      />
    {/if}
  </div>
  <div
    class={['tasks', { wrap }]}
    aria-label={dayLabel(day)}
    data-dnd-zone
    {@attach fromAction(dndzone, () => ({
      items,
      flipDurationMs: 0,
      type: 'calendar-task',
      dropTargetStyle: {},
      dropTargetClasses: ['drop-target'],
    }))}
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
          fresh={task.id === freshId}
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
  .head { position: relative; flex: none; display: flex; justify-content: flex-end; }
  /* Unsichtbar statt entfernt: bleibt per Tab erreichbar und erscheint bei Fokus. */
  .add {
    width: 22px;
    height: 22px;
    margin-right: auto;
    padding: 0;
    border: none;
    border-radius: 4px;
    background: none;
    color: var(--accent);
    line-height: 1;
    opacity: 0;
  }
  .day:hover .add,
  .day:focus-within .add,
  .add.shown { opacity: 1; }
  .add:hover { background: var(--hover); }
  .add:focus-visible { outline-offset: -2px; }
  .number {
    flex: none;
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
