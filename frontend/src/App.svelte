<script lang="ts">
  // Hülle: lädt Pläne und Aufgaben, hält den geöffneten Plan und führt Änderungen über die
  // API aus. Pläne/Buckets: nach jeder Änderung neu laden. Aufgaben: die Server-Antwort
  // ersetzt die geänderte Aufgabe; Drag & Drop und Abhaken wirken sofort (optimistisch),
  // bei Fehler werden die Aufgaben neu geladen.
  import { onMount } from 'svelte';
  import Board from './components/Board.svelte';
  import ConfirmDialog from './components/ConfirmDialog.svelte';
  import LabelDialog from './components/LabelDialog.svelte';
  import PlanHeader from './components/PlanHeader.svelte';
  import Sidebar from './components/Sidebar.svelte';
  import TaskPanel from './components/TaskPanel.svelte';
  import UndoBar from './components/UndoBar.svelte';
  import { ApiError, getInfo } from './lib/api/client';
  import * as api from './lib/api/plans';
  import * as taskApi from './lib/api/tasks';
  import { DelayedAction } from './lib/delayed';
  import { L } from './lib/labels.de';
  import { moveBucket, pickStartPlan } from './lib/plans';
  import { applyBucketOrder, orderWithTaskOnTop, todayIso, toggleCompleted } from './lib/tasks';
  import type {
    Bucket,
    ChecklistChanges,
    Label,
    PlanChanges,
    PlanDetail,
    PlanSummary,
    Task,
    TaskChanges,
  } from './lib/types';

  interface Confirmation {
    message: string;
    label: string;
    run: () => Promise<void>;
  }

  const UNDO_MS = 5000;

  let version = $state<string | null>(null);
  let plans = $state<PlanSummary[]>([]);
  let plan = $state<PlanDetail | null>(null);
  let tasks = $state<Task[]>([]);
  let error = $state<string | null>(null);
  let showLabels = $state(false);
  let confirmation = $state<Confirmation | null>(null);
  let today = $state(todayIso());

  let openTaskId = $state<number | null>(null);
  // Erhöht sich, wenn eine Änderung scheitert: Das Panel wird neu aufgebaut und zeigt wieder
  // den Server-Stand statt der abgelehnten Eingabe.
  let panelKey = $state(0);
  const openTask = $derived(tasks.find((t) => t.id === openTaskId) ?? null);

  // Löschen mit Rückgängig: Die Aufgabe ist sofort ausgeblendet, gelöscht wird erst nach UNDO_MS.
  const deletion = new DelayedAction(UNDO_MS);
  let hiddenTaskId = $state<number | null>(null);
  let undoMessage = $state<string | null>(null);
  const visibleTasks = $derived(tasks.filter((t) => t.id !== hiddenTaskId));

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
    deletion.flush(); // ein wartendes Löschen gehört zum bisherigen Plan
    openTaskId = null;
    plan = id === null ? null : await api.getPlan(id);
    tasks = id === null ? [] : await taskApi.listTasks(id);
    await api.setCurrentPlan(id);
  }

  async function reloadPlan() {
    if (plan) plan = await api.getPlan(plan.id);
  }

  async function reloadTasks() {
    if (plan) tasks = await taskApi.listTasks(plan.id);
  }

  onMount(() => {
    attempt(async () => {
      const [info, list, current] = await Promise.all([
        getInfo(),
        api.listPlans(),
        api.getCurrentPlan(),
      ]);
      version = info.version;
      plans = list;
      await openPlan(pickStartPlan(list, current.plan_id));
    });
    // Über Mitternacht: „überfällig“ und „heute fällig“ aktuell halten.
    const timer = setInterval(() => (today = todayIso()), 60_000);
    return () => clearInterval(timer);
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
    });

  const changeTask = (id: number, changes: TaskChanges) =>
    attempt(() => orReload(async () => replaceTask(await taskApi.updateTask(id, changes))));

  function toggleTask(task: Task) {
    const progress = toggleCompleted(task.progress);
    replaceTask({ ...task, progress }); // sofort sichtbar
    changeTask(task.id, { progress });
  }

  const reorderBucket = (bucketId: number, ids: number[]) =>
    attempt(() =>
      orReload(async () => {
        // Eine ausgeblendete (gleich gelöschte) Aufgabe gehört für den Server noch dazu.
        const hidden = tasks.find((t) => t.id === hiddenTaskId && t.bucket_id === bucketId);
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

  function deleteTask(task: Task) {
    openTaskId = null;
    deletion.schedule(() => finishDelete(task)); // führt ein noch wartendes Löschen vorher aus
    hiddenTaskId = task.id;
    undoMessage = L.taskDeleted(task.title);
  }

  function finishDelete(task: Task) {
    hiddenTaskId = null;
    undoMessage = null;
    tasks = tasks.filter((t) => t.id !== task.id);
    attempt(() => orReload(() => taskApi.deleteTask(task.id)));
  }

  function undoDelete() {
    deletion.cancel();
    hiddenTaskId = null;
    undoMessage = null;
  }

  // --- Rückfragen ----------------------------------------------------------------------

  function confirm() {
    const pending = confirmation;
    confirmation = null;
    if (pending) attempt(pending.run);
  }
</script>

<div class="layout">
  <aside class="sidebar">
    <div class="brand">{L.appName}</div>
    <Sidebar
      {plans}
      currentId={plan?.id ?? null}
      onopen={(id) => attempt(() => openPlan(id))}
      oncreate={createPlan}
    />
    <footer class="muted">{#if version}{L.version(version)}{/if}</footer>
  </aside>

  <main>
    {#if error}
      <div class="error-bar" role="alert">
        <span>{error}</span>
        <button aria-label={L.close} title={L.close} onclick={() => (error = null)}>✕</button>
      </div>
    {/if}

    {#if plan}
      <PlanHeader
        {plan}
        onrename={(name) => changePlan({ name })}
        oncolor={(color) => changePlan({ color })}
        onarchive={(archived) => changePlan({ archived })}
        ondelete={askDeletePlan}
        onlabels={() => (showLabels = true)}
      />
      <div class="workspace">
        <Board
          {plan}
          tasks={visibleTasks}
          {today}
          onadd={addBucket}
          onrename={renameBucket}
          onmove={shiftBucket}
          ondelete={askDeleteBucket}
          onaddtask={addTask}
          onreorder={reorderBucket}
          ontoggle={toggleTask}
          onopen={(task) => (openTaskId = task.id)}
        />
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
              ondelete={() => openTask && deleteTask(openTask)}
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

{#if showLabels && plan}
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

{#if confirmation}
  <ConfirmDialog
    message={confirmation.message}
    confirmLabel={confirmation.label}
    onconfirm={confirm}
    oncancel={() => (confirmation = null)}
  />
{/if}

{#if undoMessage}
  <UndoBar message={undoMessage} onundo={undoDelete} />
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
  footer { margin-top: auto; font-size: 0.8rem; }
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
