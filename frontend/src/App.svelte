<script lang="ts">
  // Hülle: lädt Pläne und Aufgaben, hält den geöffneten Plan und führt Änderungen über die
  // API aus. Pläne/Buckets: nach jeder Änderung neu laden. Aufgaben: die Server-Antwort
  // ersetzt die geänderte Aufgabe; Drag & Drop und Abhaken wirken sofort (optimistisch),
  // bei Fehler werden die Aufgaben neu geladen.
  import { onMount, untrack } from 'svelte';
  import AppearanceMenu from './components/AppearanceMenu.svelte';
  import BackupDialog from './components/BackupDialog.svelte';
  import Board from './components/Board.svelte';
  import Calendar from './components/Calendar.svelte';
  import ConfirmDialog from './components/ConfirmDialog.svelte';
  import FilterNotice from './components/FilterNotice.svelte';
  import InfoBar from './components/InfoBar.svelte';
  import LabelDialog from './components/LabelDialog.svelte';
  import MyTasks from './components/MyTasks.svelte';
  import PrintDialog from './components/PrintDialog.svelte';
  import PlanHeader from './components/PlanHeader.svelte';
  import Sidebar from './components/Sidebar.svelte';
  import StartupDialog from './components/StartupDialog.svelte';
  import TaskList from './components/TaskList.svelte';
  import TaskPanel from './components/TaskPanel.svelte';
  import Toolbar from './components/Toolbar.svelte';
  import UndoBar from './components/UndoBar.svelte';
  import { ApiError, getInfo } from './lib/api/client';
  import * as api from './lib/api/plans';
  import * as settingsApi from './lib/api/settings';
  import * as taskApi from './lib/api/tasks';
  import { flushOnLeave } from './lib/leave';
  import { L } from './lib/labels.de';
  import { Notice } from './lib/notice.svelte';
  import { registerShowOverview } from './lib/overview';
  import { PendingDelete } from './lib/pendingDelete.svelte';
  import { moveBucket, pickStartPlan } from './lib/plans';
  import type { PrintSource } from './lib/print';
  import { shortcutFor } from './lib/shortcuts';
  import {
    applyBucketOrder,
    applyUpdate,
    orderWithTaskOnTop,
    todayIso,
    toggleCompleted,
  } from './lib/tasks';
  import { applyTheme } from './lib/theme';
  import { sendTransfer } from './lib/transfer';
  import { activeFilter, DEFAULT_VIEW, filterTasks, isFiltering, sortTasks } from './lib/view';
  import type {
    Bucket,
    ChecklistChanges,
    LinkInput,
    Label,
    PlanChanges,
    PlanDetail,
    PlanSummary,
    PlanView,
    Task,
    TaskChanges,
    TaskFilter,
    Theme,
    TransferKind,
    TransferTarget,
    ViewMode,
  } from './lib/types';

  interface Confirmation {
    message: string;
    label: string;
    run: () => Promise<void>;
  }

  const UNDO_MS = 5000;

  let { initialTheme }: { initialTheme: Theme } = $props();
  let theme = $state(untrack(() => initialTheme));

  // Ansicht des Plans (gemerkt) und Suche (nicht gemerkt).
  let planView = $state<PlanView>(DEFAULT_VIEW);
  let query = $state('');
  // Trotz Filter sichtbar: neu angelegte Aufgaben, bis Filter oder Suche sich ändern.
  let keep = $state<number[]>([]);
  // Taste N im Plan: zählt hoch, die erste Spalte bzw. die Liste öffnet dann „Aufgabe hinzufügen“.
  let addRequest = $state(0);
  let toolbar = $state<ReturnType<typeof Toolbar>>();

  // Was im Hauptbereich steht: ein Plan oder eine plan-übergreifende Ansicht.
  let mode = $state<ViewMode>('plan');
  let overall = $state<ReturnType<typeof MyTasks> | ReturnType<typeof Calendar>>();

  let version = $state<string | null>(null);
  let plans = $state<PlanSummary[]>([]);
  let plan = $state<PlanDetail | null>(null);
  let tasks = $state<Task[]>([]);
  let error = $state<string | null>(null);
  let showLabels = $state(false);
  let showBackups = $state(false);
  let showStartup = $state(false);
  // Druckdialog offen: liefert, was die Ansicht gerade zeigt
  let printSource = $state<(() => PrintSource) | null>(null);
  let confirmation = $state<Confirmation | null>(null);
  let today = $state(todayIso());

  let openTaskId = $state<number | null>(null);
  // Erhöht sich, wenn eine Änderung scheitert: Das Panel wird neu aufgebaut und zeigt wieder
  // den Server-Stand statt der abgelehnten Eingabe.
  let panelKey = $state(0);
  const openTask = $derived(tasks.find((t) => t.id === openTaskId) ?? null);

  // Löschen mit Rückgängig: Die Aufgabe ist sofort ausgeblendet, gelöscht wird erst nach UNDO_MS.
  // Ein Baustein für alle Ansichten – es wartet im ganzen Programm höchstens eine Löschung.
  const deletion = new PendingDelete(UNDO_MS);
  const visibleTasks = $derived(tasks.filter((t) => t.id !== deletion.hiddenId));
  const completedCount = $derived(visibleTasks.filter((t) => t.progress === 'completed').length);
  // Kurze Meldung ohne Knopf, z. B. „Nächste Aufgabe am … angelegt“ (Wiederholung).
  const notice = new Notice();

  const filter = $derived(plan ? activeFilter(planView.filter, plan.labels) : planView.filter);
  const filtering = $derived(isFiltering(filter, query));
  // Die geöffnete Aufgabe bleibt sichtbar, auch wenn eine Änderung sie aus dem Filter wirft.
  const shownTasks = $derived(
    filterTasks(visibleTasks, filter, query, today, openTaskId === null ? keep : [...keep, openTaskId]),
  );
  const listTasks = $derived(plan ? sortTasks(shownTasks, planView.sort, plan.buckets) : []);

  async function attempt(action: () => Promise<void>) {
    error = null;
    try {
      await action();
    } catch (e) {
      error = e instanceof ApiError ? e.message : L.errors.unknown;
    }
  }

  async function refreshPlans() {
    plans = await api.listPlans();
  }

  async function openPlan(id: number | null) {
    // Ein wartendes Löschen erst abschließen: Kommt es aus Übersicht oder Kalender, kann die Aufgabe
    // zu dem Plan gehören, der gleich geladen wird – sonst stünde sie dort noch als Karte.
    await deletion.flush();
    mode = 'plan';
    openTaskId = null;
    query = '';
    keep = [];
    if (id === null) {
      plan = null;
      tasks = [];
      planView = DEFAULT_VIEW;
    } else {
      const [nextPlan, nextTasks, nextView] = await Promise.all([
        api.getPlan(id),
        taskApi.listTasks(id),
        settingsApi.getPlanView(id),
      ]);
      plan = nextPlan;
      tasks = nextTasks;
      planView = nextView;
    }
    await api.setCurrentPlan(id);
  }

  async function openOverall(view: Exclude<ViewMode, 'plan'>) {
    await deletion.flush(); // wie bei openPlan: erst löschen, dann die Liste laden
    openTaskId = null;
    mode = view;
    // setCurrentPlan merkt beim Öffnen eines Plans die Ansicht „plan“ mit (Server).
    await settingsApi.setCurrentView(view);
  }

  async function reloadPlan() {
    if (plan) plan = await api.getPlan(plan.id);
  }

  async function reloadTasks() {
    if (plan) tasks = await taskApi.listTasks(plan.id);
  }

  onMount(() => {
    attempt(async () => {
      const [info, list, current, view] = await Promise.all([
        getInfo(),
        api.listPlans(),
        api.getCurrentPlan(),
        settingsApi.getCurrentView(),
      ]);
      version = info.version;
      plans = list;
      if (view.view === 'plan') await openPlan(pickStartPlan(list, current.plan_id));
      else await openOverall(view.view);
    });
    // Über Mitternacht: „überfällig“ und „heute fällig“ aktuell halten.
    const timer = setInterval(() => (today = todayIso()), 60_000);
    // Wartendes Löschen nicht verlieren, wenn Seite oder Programmfenster zugehen.
    const stopFlush = flushOnLeave(deletion, window);
    // Klick auf die tägliche Erinnerung (Programmfenster): Übersicht zeigen.
    const stopOverview = registerShowOverview(
      () => attempt(() => openOverall('my_tasks')),
      window as unknown as Record<string, unknown>,
    );
    return () => {
      clearInterval(timer);
      stopFlush();
      stopOverview();
    };
  });

  // --- Pläne ---------------------------------------------------------------------------

  const createPlan = (name: string) =>
    attempt(async () => {
      const created = await api.createPlan({ name });
      await refreshPlans();
      await openPlan(created.id);
    });

  const changePlan = (changes: PlanChanges) =>
    attempt(async () => {
      if (!plan) return;
      plan = await api.updatePlan(plan.id, changes);
      await refreshPlans();
    });

  function askDeletePlan() {
    if (!plan) return;
    const { id, name } = plan;
    confirmation = {
      message: L.confirmDeletePlan(name),
      label: L.deletePlan,
      run: async () => {
        deletion.flush();
        await api.deletePlan(id);
        await refreshPlans();
        await openPlan(pickStartPlan(plans, null));
      },
    };
  }

  // --- Buckets -------------------------------------------------------------------------

  const addBucket = (name: string) =>
    attempt(async () => {
      if (!plan) return;
      await api.createBucket(plan.id, name);
      await reloadPlan();
    });

  const renameBucket = (id: number, name: string) =>
    attempt(async () => {
      await api.renameBucket(id, name);
      await reloadPlan();
    });

  const shiftBucket = (id: number, direction: -1 | 1) =>
    attempt(async () => {
      if (!plan) return;
      const ids = moveBucket(plan.buckets, id, direction);
      if (!ids) return;
      await api.reorderBuckets(plan.id, ids);
      await reloadPlan();
    });

  function askDeleteBucket(bucket: Bucket) {
    confirmation = {
      message: L.confirmDeleteBucket(bucket.name),
      label: L.deleteBucket,
      run: async () => {
        await api.deleteBucket(bucket.id);
        if (openTask?.bucket_id === bucket.id) openTaskId = null;
        await reloadPlan();
        await reloadTasks();
      },
    };
  }

  // --- Bezeichnungen -------------------------------------------------------------------

  function askDeleteLabel(label: Label) {
    confirmation = {
      message: L.confirmDeleteLabel(label.name),
      label: L.delete,
      run: async () => {
        await api.deleteLabel(label.id);
        await reloadPlan();
        await reloadTasks(); // die Bezeichnung verschwindet auch von den Aufgaben
      },
    };
  }

  // --- Aufgaben ------------------------------------------------------------------------

  function replaceTask(updated: Task) {
    tasks = tasks.map((t) => (t.id === updated.id ? updated : t));
  }

  /** Bei Fehler: Server-Stand neu laden, Panel zurücksetzen, Meldung zeigen. */
  async function orReload(action: () => Promise<void>) {
    try {
      await action();
    } catch (e) {
      await reloadTasks().catch(() => {});
      panelKey += 1;
      throw e;
    }
  }

  const addTask = (bucketId: number, title: string) =>
    attempt(async () => {
      const created = await taskApi.createTask(bucketId, title);
      tasks = [...tasks, created];
      if (filtering) keep = [...keep, created.id];
    });

  const changeTask = (id: number, changes: TaskChanges) =>
    attempt(() =>
      orReload(async () => {
        const before = tasks.find((t) => t.id === id);
        const result = await taskApi.updateTask(id, changes);
        // tasks erst nach der Antwort lesen – eine andere Antwort kann sie inzwischen geändert
        // haben. Nachfolgerinnen gehören nur in die Liste, wenn ihr Plan noch offen ist.
        if (result.next_task && result.next_task.plan_id !== plan?.id) result.next_task = null;
        const applied = applyUpdate(tasks, result, before);
        tasks = applied.tasks;
        if (applied.message) notice.show(applied.message);
      }),
    );

  function toggleTask(task: Task) {
    const progress = toggleCompleted(task.progress);
    replaceTask({ ...task, progress }); // sofort sichtbar
    changeTask(task.id, { progress });
  }

  const reorderBucket = (bucketId: number, ids: number[]) =>
    attempt(() =>
      orReload(async () => {
        // Eine ausgeblendete (gleich gelöschte) Aufgabe gehört für den Server noch dazu.
        const hidden = tasks.find((t) => t.id === deletion.hiddenId && t.bucket_id === bucketId);
        const order = hidden && !ids.includes(hidden.id) ? [...ids, hidden.id] : ids;
        tasks = applyBucketOrder(tasks, bucketId, order); // sofort sichtbar
        await taskApi.orderBucket(bucketId, order);
      }),
    );

  const moveTaskToBucket = (task: Task, bucketId: number) =>
    reorderBucket(bucketId, orderWithTaskOnTop(tasks, bucketId, task.id));

  const checklistAdd = (taskId: number, text: string) =>
    attempt(async () => replaceTask(await taskApi.addChecklistItem(taskId, text)));
  const checklistUpdate = (itemId: number, changes: ChecklistChanges) =>
    attempt(() =>
      orReload(async () => replaceTask(await taskApi.updateChecklistItem(itemId, changes))),
    );
  const checklistDelete = (itemId: number) =>
    attempt(async () => replaceTask(await taskApi.deleteChecklistItem(itemId)));

  const openLink = (linkId: number) => attempt(() => taskApi.openLink(linkId));
  /** true, wenn gespeichert – sonst behält das Formular die Eingabe. */
  async function saveLink(taskId: number, linkId: number | null, input: LinkInput) {
    let saved = false;
    await attempt(async () => {
      replaceTask(
        linkId === null
          ? await taskApi.addLink(taskId, input)
          : await taskApi.updateLink(linkId, input),
      );
      saved = true;
    });
    return saved;
  }
  const deleteLink = (linkId: number) =>
    attempt(async () => replaceTask(await taskApi.deleteLink(linkId)));

  /** Aus dem Hinweis: Zielplan mit der Aufgabe öffnen. */
  const showTask = (task: Task) =>
    attempt(async () => {
      await openPlan(task.plan_id);
      openTaskId = task.id;
    });

  function announceTransfer(kind: TransferKind, task: Task) {
    const name = plans.find((p) => p.id === task.plan_id)?.name ?? '';
    notice.show(L.transferred[kind](name), { label: L.showTask, run: () => showTask(task) });
  }

  /** Geöffnete Aufgabe verschieben oder kopieren. Wirft Fehler – der Dialog zeigt sie an. */
  async function transferTask(kind: TransferKind, target: TransferTarget) {
    const source = openTask;
    if (!source) return;
    const result = await sendTransfer(kind, source.id, target, refreshPlans);
    if (kind === 'move') {
      tasks = tasks.filter((t) => t.id !== source.id);
      if (openTaskId === source.id) openTaskId = null;
    } else if (result.plan_id === plan?.id) {
      tasks = [...tasks.filter((t) => t.id !== result.id), result];
      if (filtering) keep = [...keep, result.id];
    }
    announceTransfer(kind, result);
  }

  function deleteTask(task: Task) {
    openTaskId = null;
    // führt ein noch wartendes Löschen vorher aus
    deletion.schedule(task.id, L.taskDeleted(task.title), () => finishDelete(task));
  }

  function finishDelete(task: Task): Promise<void> {
    tasks = tasks.filter((t) => t.id !== task.id);
    return attempt(() => orReload(() => taskApi.deleteTask(task.id)));
  }

  /** Alle erledigten des Plans. Mit Rückfrage statt Rückgängig, wie bei Bucket und Plan. */
  function askDeleteCompleted() {
    if (!plan || completedCount === 0) return;
    const { id, name } = plan;
    confirmation = {
      message: L.confirmDeleteCompleted(name, completedCount, filtering),
      label: L.deleteCompleted,
      run: async () => {
        await deletion.flush(); // sonst träfe das wartende Löschen auf eine schon gelöschte Aufgabe
        await taskApi.deleteCompletedTasks(id);
        if (openTask?.progress === 'completed') openTaskId = null;
        await reloadTasks();
      },
    };
  }

  // --- Ansicht, Filter, Suche, Darstellung --------------------------------------------

  function changeView(next: PlanView) {
    if (!plan) return;
    const { id } = plan;
    planView = next; // sofort sichtbar; Speichern im Hintergrund
    attempt(async () => {
      await settingsApi.setPlanView(id, next);
    });
  }

  function changeFilter(next: TaskFilter) {
    keep = [];
    changeView({ ...planView, filter: next });
  }

  function changeQuery(next: string) {
    keep = [];
    query = next;
  }

  function clearFilter() {
    query = '';
    changeFilter(DEFAULT_VIEW.filter);
  }

  function changeTheme(next: Theme) {
    theme = next;
    applyTheme(next);
    attempt(async () => {
      await settingsApi.setTheme(next);
    });
  }

  /** false, wenn es hier nichts zu drucken gibt (Kalender, kein Plan). */
  function print(): boolean {
    if (mode === 'my_tasks' && overall && 'print' in overall) {
      overall.print();
      return true;
    }
    if (mode !== 'plan' || !plan) return false;
    const shown = plan;
    printSource = () => ({
      kind: planView.view,
      title: shown.name,
      today,
      tasks: planView.view === 'list' ? listTasks : shownTasks,
      all: visibleTasks,
      filtering,
      buckets: shown.buckets,
      planNames: new Map(),
      labelNames: new Map(shown.labels.map((label) => [label.id, label.name])),
    });
    return true;
  }

  function onshortcut(e: KeyboardEvent) {
    const shortcut = shortcutFor(e, document.querySelector('dialog[open]') !== null);
    if (!shortcut) return;
    if (shortcut === 'print') {
      if (print()) e.preventDefault();
      return;
    }
    if (mode !== 'plan') {
      e.preventDefault();
      if (shortcut === 'search') overall?.focusSearch();
      else overall?.quickAdd();
      return;
    }
    if (!plan) return;
    e.preventDefault();
    if (shortcut === 'search') toolbar?.focusSearch();
    else if (plan.buckets.length) addRequest += 1;
  }

  // --- Sicherungen --------------------------------------------------------------------

  function openBackups() {
    // Ein wartendes Löschen jetzt ausführen: Nach dem Wiederherstellen gehörte es zu
    // anderen Daten, und das Neuladen würde es sonst verwerfen.
    deletion.flush();
    showBackups = true;
  }

  function restored() {
    // Alle Pläne, Ansichten und die Darstellung können sich geändert haben – komplett neu
    // laden. Die Sitzung bleibt gültig (liegt im Server, nicht in der Datenbank).
    location.reload();
  }

  // --- Rückfragen ----------------------------------------------------------------------

  function confirm() {
    const pending = confirmation;
    confirmation = null;
    if (pending) attempt(pending.run);
  }
</script>

<svelte:window onkeydown={onshortcut} />

<div class="layout">
  <aside class="sidebar">
    <div class="brand">{L.appName}</div>
    <Sidebar
      {plans}
      currentId={mode === 'plan' ? (plan?.id ?? null) : null}
      {mode}
      onview={(view) => attempt(() => openOverall(view))}
      onopen={(id) => attempt(() => openPlan(id))}
      oncreate={createPlan}
    />
    <footer>
      <button class="footer-button" onclick={openBackups}>{L.backups}</button>
      <button class="footer-button" onclick={() => (showStartup = true)}>{L.startup}</button>
      <AppearanceMenu {theme} onchange={changeTheme} />
      <span class="muted">{#if version}{L.version(version)}{/if}</span>
    </footer>
  </aside>

  <main>
    {#if error}
      <div class="error-bar" role="alert">
        <span>{error}</span>
        <button aria-label={L.close} title={L.close} onclick={() => (error = null)}>✕</button>
      </div>
    {/if}

    {#if mode === 'my_tasks'}
      <MyTasks
        bind:this={overall}
        onprint={(source) => (printSource = source)}
        {plans}
        {today}
        {deletion}
        {attempt}
        notify={(message) => notice.show(message)}
        {refreshPlans}
        {announceTransfer}
      />
    {:else if mode === 'calendar'}
      <Calendar
        bind:this={overall}
        {plans}
        {today}
        {deletion}
        {attempt}
        notify={(message) => notice.show(message)}
        {refreshPlans}
        {announceTransfer}
      />
    {:else if plan}
      <div class="topbar">
        <PlanHeader
          {plan}
          {completedCount}
          onrename={(name) => changePlan({ name })}
          oncolor={(color) => changePlan({ color })}
          onarchive={(archived) => changePlan({ archived })}
          ondeletecompleted={askDeleteCompleted}
          ondelete={askDeletePlan}
          onlabels={() => (showLabels = true)}
        />
        <Toolbar
          bind:this={toolbar}
          view={planView.view}
          {query}
          {filter}
          labels={plan.labels}
          onview={(view) => changeView({ ...planView, view })}
          onquery={changeQuery}
          onfilter={changeFilter}
          onprint={print}
        />
      </div>
      {#if filtering}
        <FilterNotice
          shown={shownTasks.length}
          total={visibleTasks.length}
          board={planView.view === 'board'}
          onclear={clearFilter}
        />
      {/if}
      <div class="workspace">
        {#if planView.view === 'board'}
          <Board
            {plan}
            tasks={shownTasks}
            {today}
            filtered={filtering}
            {addRequest}
            onadd={addBucket}
            onrename={renameBucket}
            onmove={shiftBucket}
            ondelete={askDeleteBucket}
            onaddtask={addTask}
            onreorder={reorderBucket}
            ontoggle={toggleTask}
            onopen={(task) => (openTaskId = task.id)}
          />
        {:else}
          <TaskList
            tasks={listTasks}
            buckets={plan.buckets}
            labels={plan.labels}
            {today}
            sort={planView.sort}
            filtered={filtering}
            {addRequest}
            onsort={(sort) => changeView({ ...planView, sort })}
            onaddtask={(title) => plan && plan.buckets[0] && addTask(plan.buckets[0].id, title)}
            ontoggle={toggleTask}
            onopen={(task) => (openTaskId = task.id)}
          />
        {/if}
        {#if openTask}
          {#key `${openTask.id}-${panelKey}`}
            <TaskPanel
              task={openTask}
              buckets={plan.buckets}
              labels={plan.labels}
              onchange={(changes) => openTask && changeTask(openTask.id, changes)}
              onbucket={(bucketId) => openTask && moveTaskToBucket(openTask, bucketId)}
              onchecklistadd={(text) => openTask && checklistAdd(openTask.id, text)}
              onchecklistupdate={checklistUpdate}
              onchecklistdelete={checklistDelete}
              onlinkopen={openLink}
              onlinksave={async (linkId, input) =>
                openTask ? saveLink(openTask.id, linkId, input) : false}
              onlinkdelete={deleteLink}
              ondelete={() => openTask && deleteTask(openTask)}
              {plans}
              ontransfer={transferTask}
              onclose={() => (openTaskId = null)}
            />
          {/key}
        {/if}
      </div>
    {:else}
      <p class="muted">{L.noPlanSelected}</p>
    {/if}
  </main>
</div>

{#if showLabels && plan && mode === 'plan'}
  <LabelDialog
    labels={plan.labels}
    oncreate={(name, color) =>
      attempt(async () => {
        if (!plan) return;
        await api.createLabel(plan.id, name, color);
        await reloadPlan();
      })}
    onupdate={(id, changes) =>
      attempt(async () => {
        await api.updateLabel(id, changes);
        await reloadPlan();
      })}
    ondelete={askDeleteLabel}
    onclose={() => (showLabels = false)}
  />
{/if}

{#if showBackups}
  <BackupDialog onrestored={restored} onclose={() => (showBackups = false)} />
{/if}

{#if showStartup}
  <StartupDialog onclose={() => (showStartup = false)} />
{/if}

{#if printSource}
  <!-- {#key}: öffnet auch dann neu, wenn das Fenster das Ende des letzten Drucks nie meldet -->
  {#key printSource}
    <PrintDialog source={printSource} onclose={() => (printSource = null)} />
  {/key}
{/if}

{#if confirmation}
  <ConfirmDialog
    message={confirmation.message}
    confirmLabel={confirmation.label}
    onconfirm={confirm}
    oncancel={() => (confirmation = null)}
  />
{/if}

{#if deletion.message}
  <UndoBar message={deletion.message} onundo={() => deletion.undo()} />
{/if}
{#if notice.message}
  <InfoBar message={notice.message} action={notice.action} onaction={() => notice.act()} />
{/if}

<style>
  .layout { display: grid; grid-template-columns: 240px 1fr; height: 100%; }
  .sidebar {
    display: flex;
    flex-direction: column;
    gap: 1rem;
    padding: 1rem;
    background: var(--sidebar);
    border-right: 1px solid var(--border);
    overflow-y: auto;
  }
  .brand { font-size: 1.2rem; font-weight: 600; }
  footer {
    margin-top: auto;
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: 0.4rem;
    font-size: 0.8rem;
  }
  /* Das Darstellungsmenü muss in die Seitenleiste passen (sonst scrollt sie waagrecht). */
  footer :global(.menu) { min-width: 12rem; }
  /* wie der Knopf des Darstellungsmenüs (Menu plain) */
  .footer-button { background: none; border-color: transparent; }
  .footer-button:hover { border-color: var(--border); }
  .topbar { display: flex; align-items: center; gap: 1rem; flex-wrap: wrap; }
  main {
    display: flex;
    flex-direction: column;
    gap: 1rem;
    padding: 1rem 1.5rem;
    overflow: hidden;
    min-width: 0;
  }
  .workspace { flex: 1; min-height: 0; display: flex; gap: 1rem; }
  .error-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    padding: 0.5rem 0.75rem;
    border: 1px solid var(--danger);
    border-radius: 6px;
    color: var(--danger);
  }
  .error-bar button { background: none; border: none; color: inherit; }
</style>
