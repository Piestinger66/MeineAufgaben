<script lang="ts">
  // Ein Bucket: Kopf mit Menü, neue Aufgabe, offene Aufgaben (Drag & Drop) und darunter die
  // erledigten, eingeklappt.
  import { untrack } from 'svelte';
  import { dndzone, TRIGGERS, type DndEvent, type Item } from 'svelte-dnd-action';
  import { flip } from 'svelte/animate';
  import { fromAction } from 'svelte/attachments';
  import { trackKeyboardDrag } from '../lib/dnd';
  import { L } from '../lib/labels.de';
  import { NAME_MAX, TITLE_MAX } from '../lib/limits';
  import { orderAfterDrop, tasksOfBucket } from '../lib/tasks';
  import type { Bucket, Label, Task } from '../lib/types';
  import InlineEdit from './InlineEdit.svelte';
  import Menu from './Menu.svelte';
  import TaskCard from './TaskCard.svelte';

  interface Props {
    bucket: Bucket;
    first: boolean;
    last: boolean;
    tasks: Task[];
    labels: Label[];
    today: string;
    /** Filter/Suche aktiv: Ziehen aus, leerer Bucket zeigt „Keine Treffer.“ */
    filtered: boolean;
    /** Zählt hoch, wenn „Aufgabe hinzufügen“ per Taste N aufgehen soll (nur erste Spalte). */
    addRequest: number;
    onrename: (name: string) => void;
    onmove: (direction: -1 | 1) => void;
    ondelete: () => void;
    onaddtask: (title: string) => void;
    onreorder: (ids: number[]) => void;
    ontoggle: (task: Task) => void;
    onopen: (task: Task) => void;
  }
  let {
    bucket, first, last, tasks, labels, today, filtered, addRequest,
    onrename, onmove, ondelete, onaddtask, onreorder, ontoggle, onopen,
  }: Props = $props();

  const groups = $derived(tasksOfBucket(tasks, bucket.id));
  // Während des Ziehens führt svelte-dnd-action die Liste; jede neue Liste aus App
  // (Server-Stand) überschreibt sie wieder (beschreibbares $derived, Svelte ≥ 5.25).
  let items = $derived(groups.open);

  let renaming = $state(false);
  let adding = $state(false);
  let showDone = $state(false);

  // Taste N: Jede neue Anfrage öffnet das Eingabefeld der gerade ersten Spalte. Der Wert beim
  // Erzeugen zählt nicht; ein Verschieben der Buckets (first ändert sich) löst nichts aus.
  let handledRequest = untrack(() => addRequest);
  $effect(() => {
    const request = addRequest;
    if (request !== handledRequest) {
      handledRequest = request;
      if (untrack(() => first)) adding = true;
    }
  });

  const flipDurationMs =
    typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches
      ? 0
      : 150;

  function consider(e: CustomEvent<DndEvent<Item>>) {
    items = e.detail.items as Task[];
    trackKeyboardDrag(e.detail.info);
  }

  function finalize(e: CustomEvent<DndEvent<Item>>) {
    items = e.detail.items as Task[];
    // Beim Ziehen zwischen Buckets melden beide Zonen „finalize“ – speichern nur im Ziel.
    if (e.detail.info.trigger === TRIGGERS.DROPPED_INTO_ZONE) {
      onreorder(orderAfterDrop(items.map((t) => t.id), groups.done));
    }
  }
</script>

<section class="bucket" aria-label={bucket.name}>
  <header>
    {#if renaming}
      <InlineEdit
        value={bucket.name}
        label={L.bucketName}
        maxlength={NAME_MAX}
        onsave={(name) => {
          renaming = false;
          onrename(name);
        }}
        oncancel={() => (renaming = false)}
      />
    {:else}
      <h2>{bucket.name}</h2>
      <Menu label={L.bucketMenu(bucket.name)} align="right" plain>
        {#snippet button()}<span aria-hidden="true">⋯</span>{/snippet}
        {#snippet children(close)}
          <button role="menuitem" onclick={() => { close(); renaming = true; }}>{L.rename}</button>
          <button role="menuitem" disabled={first} onclick={() => { close(); onmove(-1); }}>
            {L.moveLeft}
          </button>
          <button role="menuitem" disabled={last} onclick={() => { close(); onmove(1); }}>
            {L.moveRight}
          </button>
          <hr />
          <button role="menuitem" class="danger" onclick={() => { close(); ondelete(); }}>
            {L.deleteBucket}
          </button>
        {/snippet}
      </Menu>
    {/if}
  </header>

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

  <div
    class="tasks"
    aria-label={bucket.name}
    data-dnd-zone
    {@attach fromAction(dndzone, () => ({
      items,
      flipDurationMs,
      type: 'task',
      dragDisabled: filtered,
      dropTargetStyle: { outline: '2px dashed var(--accent)', outlineOffset: '2px' },
    }))}
    onconsider={consider}
    onfinalize={finalize}
  >
    {#each items as task (task.id)}
      <div animate:flip={{ duration: flipDurationMs }}>
        <TaskCard {task} {labels} {today} ontoggle={() => ontoggle(task)} onopen={() => onopen(task)} />
      </div>
    {/each}
  </div>
  {#if items.length === 0 && groups.done.length === 0}
    <p class="muted empty">{filtered ? L.noMatches : L.noTasks}</p>
  {/if}

  {#if groups.done.length}
    <button class="done-toggle" aria-expanded={showDone} onclick={() => (showDone = !showDone)}>
      <span aria-hidden="true">{showDone ? '▾' : '▸'}</span>
      {L.completedTasks(groups.done.length)}
    </button>
    {#if showDone}
      <div class="tasks">
        {#each groups.done as task (task.id)}
          <TaskCard {task} {labels} {today} ontoggle={() => ontoggle(task)} onopen={() => onopen(task)} />
        {/each}
      </div>
    {/if}
  {/if}
</section>

<style>
  .bucket {
    flex: 0 0 17rem;
    display: flex;
    flex-direction: column;
    gap: 0.5rem;
    background: var(--sidebar);
    border-radius: 8px;
    padding: 0.6rem;
  }
  header { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; }
  h2 { font-size: 1rem; margin: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .tasks { display: flex; flex-direction: column; gap: 0.4rem; min-height: 2.5rem; border-radius: 6px; }
  .empty { font-size: 0.9rem; margin: -2.25rem 0 0; padding: 0.5rem 0; pointer-events: none; }
  .add, .done-toggle {
    align-self: flex-start;
    background: none;
    border-color: transparent;
    padding-left: 0.2rem;
  }
  .add { color: var(--accent); }
  .done-toggle { color: var(--muted); font-size: 0.9rem; }
</style>
