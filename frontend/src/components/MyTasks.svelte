<script lang="ts">
  // Ansicht „Übersicht“: offene Aufgaben aller aktiven Pläne nach Fälligkeit.
  // Eigener Zustand; Löschen läuft über den gemeinsamen PendingDelete der App.
  import { onMount } from 'svelte';
  import MyTaskRow from './MyTaskRow.svelte';
  import TaskPanel from './TaskPanel.svelte';
  import * as myTasksApi from '../lib/api/myTasks';
  import * as plansApi from '../lib/api/plans';
  import * as taskApi from '../lib/api/tasks';
  import { L } from '../lib/labels.de';
  import { groupByDue } from '../lib/myTasks';
  import type { PendingDelete } from '../lib/pendingDelete.svelte';
  import { applyUpdate, orderWithTaskOnTop, toggleCompleted } from '../lib/tasks';
  import type { ChecklistChanges, LinkInput, PlanDetail, PlanSummary, Task, TaskChanges } from '../lib/types';
  import { matchesSearch } from '../lib/view';

  interface Props {
    plans: PlanSummary[];
    today: string;
    deletion: PendingDelete;
    attempt: (action: () => Promise<void>) => Promise<void>;
    /** kurze Meldung der App (z. B. „Nächste Aufgabe am … angelegt“) */
    notify: (message: string) => void;
  }
  let { plans, today, deletion, attempt, notify }: Props = $props();

  let tasks = $state<Task[]>([]);
  let loaded = $state(false);
  let query = $state('');
  let keep = $state<number[]>([]); // hier abgehakt – bleiben bis zum Verlassen stehen
  let openTaskId = $state<number | null>(null);
  let frozen = $state<{ id: number; due: string | null } | null>(null);
  let panelKey = $state(0);
  let details = $state<Record<number, PlanDetail>>({}); // Buckets/Bezeichnungen fürs Panel
  let searchField = $state<HTMLInputElement>();

  const planById = $derived(new Map(plans.map((plan) => [plan.id, plan])));
  const visible = $derived(
    tasks.filter((t) => t.id !== deletion.hiddenId && matchesSearch(t, query)),
  );
  const groups = $derived(groupByDue(visible, today, { keep, frozen }));
  const openTask = $derived(tasks.find((t) => t.id === openTaskId) ?? null);
  const openPlan = $derived(openTask ? (details[openTask.plan_id] ?? null) : null);

  export function focusSearch() {
    searchField?.focus();
    searchField?.select();
  }

  async function reload() {
    tasks = await myTasksApi.listMyTasks();
    loaded = true;
  }

  onMount(() => {
    attempt(reload);
  });

  /** Bei Fehler: Server-Stand neu laden, Panel zurücksetzen, Fehler weiterreichen. */
  async function orReload(action: () => Promise<void>) {
    try {
      await action();
    } catch (e) {
      await reload().catch(() => {});
      panelKey += 1;
      throw e;
    }
  }

  function keepIfCompleted(task: Task) {
    // Auch im Panel auf „Erledigt“ gesetzt: bleibt stehen wie beim Abhaken.
    if (task.progress === 'completed' && !keep.includes(task.id)) keep = [...keep, task.id];
  }

  function replaceTask(updated: Task) {
    tasks = tasks.map((t) => (t.id === updated.id ? updated : t));
    keepIfCompleted(updated);
  }

  // Antwort übernehmen wie in App: Nachfolgerin erscheint in ihrer Gruppe, eine zurückgenommene
  // verschwindet. tasks erst nach der Antwort lesen (sonst überschriebe sie eine andere Antwort).
  const changeTask = (id: number, changes: TaskChanges) =>
    attempt(() =>
      orReload(async () => {
        const before = tasks.find((t) => t.id === id);
        const result = await taskApi.updateTask(id, changes);
        const applied = applyUpdate(tasks, result, before);
        tasks = applied.tasks;
        keepIfCompleted(result);
        if (applied.message) notify(applied.message);
      }),
    );

  function toggleTask(task: Task) {
    const progress = toggleCompleted(task.progress);
    replaceTask({ ...task, progress }); // sofort sichtbar
    changeTask(task.id, { progress });
  }

  const openDetails = (task: Task) =>
    attempt(() =>
      orReload(async () => {
        if (!details[task.plan_id]) {
          details = { ...details, [task.plan_id]: await plansApi.getPlan(task.plan_id) };
        }
        frozen = { id: task.id, due: task.due_date };
        openTaskId = task.id;
      }),
    );

  function closeDetails() {
    openTaskId = null;
    frozen = null;
  }

  // Die vollständige Reihenfolge des Ziel-Buckets kennt nur der Server: frisch laden.
  const moveToBucket = (task: Task, bucketId: number) =>
    attempt(() =>
      orReload(async () => {
        const all = await taskApi.listTasks(task.plan_id);
        const moved = await taskApi.orderBucket(bucketId, orderWithTaskOnTop(all, bucketId, task.id));
        const updated = moved.find((t) => t.id === task.id);
        if (updated) replaceTask(updated);
      }),
    );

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

  function deleteTask(task: Task) {
    closeDetails();
    deletion.schedule(task.id, L.taskDeleted(task.title), () => {
      tasks = tasks.filter((t) => t.id !== task.id);
      return attempt(() => orReload(() => taskApi.deleteTask(task.id)));
    });
  }

  function onsearchkey(e: KeyboardEvent) {
    if (e.key === 'Escape' && query) {
      e.preventDefault(); // TaskPanel ignoriert behandelte Esc – leert nur die Suche
      query = '';
    }
  }
</script>

<div class="topbar">
  <h1>{L.myTasks}</h1>
  <input
    bind:this={searchField}
    bind:value={query}
    type="search"
    placeholder={L.search}
    title={L.searchHint}
    aria-label={L.searchHint}
    onkeydown={onsearchkey}
  />
</div>

<div class="workspace">
  <div class="groups">
    {#if loaded && groups.length === 0}
      <p class="muted">{query.trim() ? L.noSearchMatches : L.noOpenTasks}</p>
    {/if}
    {#each groups as { group, tasks: groupTasks } (group)}
      {#snippet rows()}
        <ul>
          {#each groupTasks as task (task.id)}
            <MyTaskRow
              {task}
              plan={planById.get(task.plan_id)}
              {today}
              open={task.id === openTaskId}
              ontoggle={() => toggleTask(task)}
              onopen={() => openDetails(task)}
            />
          {/each}
        </ul>
      {/snippet}
      <section aria-label={L.dueGroups[group]}>
        {#if group === 'no_date'}
          <details>
            <summary>{L.groupWithCount(L.dueGroups[group], groupTasks.length)}</summary>
            {@render rows()}
          </details>
        {:else}
          <h2 class:overdue={group === 'overdue'}>
            {L.groupWithCount(L.dueGroups[group], groupTasks.length)}
          </h2>
          {@render rows()}
        {/if}
      </section>
    {/each}
  </div>
  {#if openTask && openPlan}
    {#key `${openTask.id}-${panelKey}`}
      <TaskPanel
        task={openTask}
        buckets={openPlan.buckets}
        labels={openPlan.labels}
        onchange={(changes) => openTask && changeTask(openTask.id, changes)}
        onbucket={(bucketId) => openTask && moveToBucket(openTask, bucketId)}
        onchecklistadd={(text) => openTask && checklistAdd(openTask.id, text)}
        onchecklistupdate={checklistUpdate}
        onchecklistdelete={checklistDelete}
        onlinkopen={openLink}
        onlinksave={async (linkId, input) =>
          openTask ? saveLink(openTask.id, linkId, input) : false}
        onlinkdelete={deleteLink}
        ondelete={() => openTask && deleteTask(openTask)}
        onclose={closeDetails}
      />
    {/key}
  {/if}
</div>

<style>
  /* Kopfzeile und Arbeitsbereich wie in App.svelte (Plan-Ansicht). */
  .topbar { display: flex; align-items: center; gap: 1rem; flex-wrap: wrap; }
  h1 { font-size: 1.4rem; margin: 0; }
  input[type='search'] { width: 14rem; margin-left: auto; }
  .workspace { flex: 1; min-height: 0; display: flex; gap: 1rem; }
  .groups { flex: 1; min-width: 0; overflow-y: auto; display: flex; flex-direction: column; gap: 1.25rem; }
  section { display: flex; flex-direction: column; gap: 0.35rem; }
  /* Gruppenüberschrift klein wie „PLÄNE“ in der Seitenleiste */
  h2,
  summary {
    font-size: 0.8rem;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    margin: 0;
    color: var(--muted);
  }
  h2.overdue { color: var(--danger); }
  summary { cursor: pointer; }
  details[open] summary { margin-bottom: 0.35rem; }
  ul { list-style: none; margin: 0; padding: 0; border-top: 1px solid var(--border); }
</style>
