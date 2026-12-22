<script lang="ts">
  // Ansicht „Kalender“: offene Aufgaben aller aktiven Pläne als Monat oder Woche.
  // Daten und Änderungen liegen in OpenTasks (gemeinsam mit der Übersicht).
  import { onMount, untrack } from 'svelte';
  import CalendarDay from './CalendarDay.svelte';
  import ExportDialog from './ExportDialog.svelte';
  import Menu from './Menu.svelte';
  import OpenTaskPanel from './OpenTaskPanel.svelte';
  import * as settingsApi from '../lib/api/settings';
  import {
    CHIP_PX, chipLimit, MIN_WEEK_PX, monthWeeks, periodTitle, shiftPeriod, tasksByDay, weekDays,
  } from '../lib/calendar';
  import { getCalendarFile } from '../lib/api/calendarExport';
  import { exportCounts, exportFileName, saveFile } from '../lib/calendarExport';
  import { colorCss } from '../lib/colors';
  import { L } from '../lib/labels.de';
  import { OpenTasks, type OpenTasksDeps } from '../lib/openTasks.svelte';
  import type { CalendarMode, CalendarView, PlanSummary } from '../lib/types';
  import { toggled } from '../lib/view';

  interface Props extends OpenTasksDeps {
    plans: PlanSummary[];
    today: string;
  }
  let { plans, today, deletion, attempt, notify, refreshPlans, announceTransfer }: Props = $props();

  const store = new OpenTasks(
    untrack(() => ({ deletion, attempt, notify, refreshPlans, announceTransfer })),
  );
  let view = $state<CalendarView | null>(null); // null = noch nicht geladen
  let anchor = $state(untrack(() => today)); // irgendein Tag im gezeigten Zeitraum
  let pinnedId = $state<number | null>(null); // zuletzt verschoben oder neu angelegt
  let addingDay = $state<string | null>(null); // Tag mit offenem Aufklappfeld
  let exporting = $state(false); // Dialog „Als Kalenderdatei speichern“ offen
  let gridHeight = $state(0);
  let searchField = $state<HTMLInputElement>();

  const mode = $derived(view?.mode ?? 'month');
  const hiddenPlans = $derived(view?.hidden_plan_ids ?? []);
  const activePlans = $derived(plans.filter((plan) => !plan.archived));
  const shownPlans = $derived(activePlans.filter((plan) => !hiddenPlans.includes(plan.id)));
  const planById = $derived(new Map(plans.map((plan) => [plan.id, plan])));

  const weeks = $derived(mode === 'month' ? monthWeeks(anchor) : [weekDays(anchor)]);
  const limit = $derived(mode === 'month' ? chipLimit(gridHeight, weeks.length) : Infinity);
  const days = $derived(
    tasksByDay(store.visible.filter((t) => !hiddenPlans.includes(t.plan_id)), store.keep),
  );
  const nothingFound = $derived(
    store.query.trim() !== '' && !weeks.some((week) => week.some((day) => days.has(day))),
  );

  export function focusSearch() {
    searchField?.focus();
    searchField?.select();
  }

  /** Taste N: Aufklappfeld am heutigen Tag */
  export function quickAdd() {
    if (!view || shownPlans.length === 0) return;
    show(today);
    addingDay = today;
  }

  onMount(() => {
    attempt(async () => {
      const [saved] = await Promise.all([
        settingsApi.getCalendarView(),
        store.reload(),
        store.loadPreferred(),
      ]);
      view = saved;
    });
  });

  function changeView(changes: Partial<CalendarView>) {
    if (!view) return;
    const next = { ...view, ...changes };
    view = next; // sofort sichtbar; Speichern im Hintergrund
    attempt(async () => {
      await settingsApi.setCalendarView(next);
    });
  }

  function show(day: string, nextMode: CalendarMode = mode) {
    anchor = day;
    pinnedId = null;
    addingDay = null;
    store.fresh = null; // sonst leuchtete sie beim Zurückblättern erneut auf
    if (nextMode !== mode) changeView({ mode: nextMode });
  }

  function move(taskId: number, day: string) {
    pinnedId = taskId;
    store.moveToDay(taskId, day);
  }

  async function create(planId: number, title: string, day: string) {
    const created = await store.create(planId, title, day);
    if (created) pinnedId = store.fresh; // auf einem vollen Tag nicht hinter „+n mehr“
    return created;
  }

  /** Wirft Fehler – der Dialog zeigt sie an. */
  async function exportPlans(planIds: number[], excluded: number[]) {
    try {
      await deletion.flush(); // eine gerade gelöschte Aufgabe gehört nicht in die Datei
      saveFile(await getCalendarFile(planIds), exportFileName(today));
    } catch (e) {
      // Pläne oder Aufgaben können sich geändert haben: Auswahl auf den neuen Stand bringen.
      await Promise.all([refreshPlans(), store.reload()]).catch(() => {});
      throw e;
    }
    changeView({ export_excluded_plan_ids: excluded });
  }

  function onsearchkey(e: KeyboardEvent) {
    if (e.key === 'Escape' && store.query) {
      e.preventDefault(); // TaskPanel ignoriert behandelte Esc – leert nur die Suche
      store.query = '';
    }
  }
</script>

<div class="topbar">
  <h1>{L.calendar}</h1>
  <div class="period">
    <button aria-label={L.previousPeriod[mode]} title={L.previousPeriod[mode]} onclick={() => show(shiftPeriod(anchor, mode, -1))}>‹</button>
    <button onclick={() => show(today)}>{L.today}</button>
    <button aria-label={L.nextPeriod[mode]} title={L.nextPeriod[mode]} onclick={() => show(shiftPeriod(anchor, mode, 1))}>›</button>
  </div>
  <h2 aria-live="polite">{periodTitle(anchor, mode)}</h2>
  <div class="tools">
    <div class="switch" role="group" aria-label={L.viewLabel}>
      {#each ['month', 'week'] as const as kind (kind)}
        <button aria-pressed={mode === kind} onclick={() => show(anchor, kind)}>{L.calendarModes[kind]}</button>
      {/each}
    </div>
    <Menu label={L.calendarPlans} kind="dialog" align="right">
      {#snippet button()}
        <span class:active={shownPlans.length < activePlans.length}>
          {shownPlans.length < activePlans.length
            ? L.plansShown(shownPlans.length, activePlans.length)
            : L.plans}
        </span>
      {/snippet}
      {#snippet children()}
        <div class="plans">
          {#each activePlans as plan (plan.id)}
            <label>
              <input
                type="checkbox"
                checked={!hiddenPlans.includes(plan.id)}
                onchange={() => changeView({ hidden_plan_ids: toggled(hiddenPlans, plan.id) })}
              />
              <span class="dot" style:background={colorCss(plan.color)}></span>
              {plan.name}
            </label>
          {:else}
            <span class="muted">{L.noPlans}</span>
          {/each}
        </div>
      {/snippet}
    </Menu>
    <button onclick={() => (exporting = true)} disabled={!view}>{L.calendarExport}</button>
    <input
      bind:this={searchField}
      bind:value={store.query}
      type="search"
      maxlength="100"
      placeholder={L.search}
      title={L.searchHint}
      aria-label={L.searchHint}
      onkeydown={onsearchkey}
    />
  </div>
</div>

{#if nothingFound}<p class="muted note" role="status">{L.noMatchesInPeriod}</p>{/if}

<div class="workspace">
  <div class="calendar">
    {#if view}
      <div class="weekdays" aria-hidden="true">
        {#each L.weekdaysShort as weekday (weekday)}<span>{weekday}</span>{/each}
      </div>
      <div
        class="grid"
        bind:clientHeight={gridHeight}
        style:--chip="{CHIP_PX}px"
        style:--rows="repeat({weeks.length}, minmax({MIN_WEEK_PX}px, 1fr))"
        class:week={mode === 'week'}
      >
        {#each weeks.flat() as day, index (day)}
          <CalendarDay
            {day}
            tasks={days.get(day) ?? []}
            {limit}
            {pinnedId}
            {planById}
            {today}
            outside={mode === 'month' && day.slice(0, 7) !== anchor.slice(0, 7)}
            openTaskId={store.openTaskId}
            freshId={store.fresh}
            quickPlans={shownPlans}
            preferred={store.preferredPlanId}
            adding={day === addingDay}
            addAbove={weeks.length > 1 && index >= (weeks.length - 1) * 7}
            addLeft={index % 7 > 3}
            onadd={() => (addingDay = day)}
            oncloseadd={() => {
              if (addingDay === day) addingDay = null;
            }}
            oncreate={(planId, title) => create(planId, title, day)}
            onmove={(taskId) => move(taskId, day)}
            ontoggle={store.toggle}
            onopen={store.open}
            onmore={() => show(day, 'week')}
          />
        {/each}
      </div>
    {/if}
  </div>
  <OpenTaskPanel {store} {plans} />
</div>

{#if exporting && view}
  <ExportDialog
    plans={activePlans}
    counts={exportCounts(store.tasks, deletion.hiddenId)}
    excluded={view.export_excluded_plan_ids}
    onexport={exportPlans}
    onclose={() => (exporting = false)}
  />
{/if}

<style>
  .topbar, .tools, .period { display: flex; align-items: center; gap: 0.6rem; flex-wrap: wrap; }
  .period { gap: 0.25rem; }
  .tools { margin-left: auto; }
  h1 { font-size: 1.4rem; margin: 0; }
  h2 { font-size: 1.1rem; font-weight: 600; margin: 0; }
  input[type='search'] { width: 14rem; }
  .switch { display: flex; }
  .switch button { border-radius: 0; }
  .switch button:first-child { border-radius: 6px 0 0 6px; }
  .switch button:last-child { border-radius: 0 6px 6px 0; border-left: none; }
  .switch button[aria-pressed='true'] { background: var(--accent); border-color: var(--accent); color: var(--panel); }
  .active { color: var(--accent); font-weight: 600; }
  .plans { display: flex; flex-direction: column; gap: 0.3rem; padding: 0.4rem; max-height: 60vh; overflow-y: auto; }
  .plans label { display: flex; align-items: center; gap: 0.4rem; font-size: 0.9rem; }
  .dot { flex: none; width: 0.7rem; height: 0.7rem; border-radius: 50%; }
  .note { margin: 0; }
  .workspace { flex: 1; min-height: 0; display: flex; gap: 1rem; }
  /* Mit offenem Panel bleibt wenig Platz: lieber waagrecht scrollen als Tage unlesbar schmal. */
  .calendar { flex: 1; min-width: 0; overflow-x: auto; display: flex; flex-direction: column; }
  .weekdays, .grid { min-width: 52rem; }
  .weekdays {
    display: grid;
    grid-template-columns: repeat(7, minmax(0, 1fr));
    font-size: 0.8rem;
    color: var(--muted);
    text-align: center;
    padding-bottom: 0.25rem;
  }
  .grid {
    position: relative; /* Bezugsrahmen für .sr-only, wie im Board */
    flex: 1;
    min-height: 0;
    overflow-y: auto;
    display: grid;
    grid-template-columns: repeat(7, minmax(0, 1fr));
    grid-template-rows: var(--rows);
    border-top: 1px solid var(--border);
    border-left: 1px solid var(--border);
  }
  .grid.week { grid-template-rows: minmax(100%, max-content); }
</style>
