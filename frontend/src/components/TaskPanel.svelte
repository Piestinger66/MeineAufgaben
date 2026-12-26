<script lang="ts">
  // Details einer Aufgabe rechts neben dem Board. Speichert selbst (Autospeichern): Texte
  // beim Verlassen des Feldes, Auswahl sofort, Datum kurz nach der letzten Änderung bzw.
  // beim Verlassen des Feldes. Esc und ✕ schließen.
  import { tick } from 'svelte';
  import { colorCss } from '../lib/colors';
  import { L } from '../lib/labels.de';
  import { NOTES_MAX, TITLE_MAX } from '../lib/limits';
  import { PRIORITY_ORDER, PROGRESS_ORDER } from '../lib/tasks';
  import type {
    Bucket,
    ChecklistChanges,
    Label,
    LinkInput,
    PlanSummary,
    Priority,
    Progress,
    Task,
    TaskChanges,
    TransferKind,
    TransferTarget,
  } from '../lib/types';
  import Checklist from './Checklist.svelte';
  import LinkList from './LinkList.svelte';
  import RecurrenceField from './RecurrenceField.svelte';
  import TransferDialog from './TransferDialog.svelte';

  interface Props {
    task: Task;
    buckets: Bucket[];
    labels: Label[];
    onchange: (changes: TaskChanges) => void;
    onbucket: (bucketId: number) => void;
    onchecklistadd: (text: string) => void;
    onchecklistupdate: (id: number, changes: ChecklistChanges) => void;
    onchecklistdelete: (id: number) => void;
    onlinkopen: (id: number) => void;
    onlinksave: (id: number | null, input: LinkInput) => Promise<boolean>;
    onlinkdelete: (id: number) => void;
    ondelete: () => void;
    plans: PlanSummary[];
    ontransfer: (kind: TransferKind, target: TransferTarget) => Promise<void>;
    onclose: () => void;
  }
  let {
    task, buckets, labels, onchange, onbucket,
    onchecklistadd, onchecklistupdate, onchecklistdelete,
    onlinkopen, onlinksave, onlinkdelete, ondelete, onclose, plans, ontransfer,
  }: Props = $props();

  let showTransfer = $state(false);
  let transferButton = $state<HTMLButtonElement>();

  // Eingaben folgen der Aufgabe, bis man tippt; nach dem Speichern kommt der Server-Stand.
  let title = $derived(task.title);
  let notes = $derived(task.notes);

  function saveTitle() {
    const trimmed = title.trim();
    if (!trimmed) title = task.title; // leer = verwerfen
    else if (trimmed !== task.title) onchange({ title: trimmed });
  }

  function saveNotes() {
    if (notes !== task.notes) onchange({ notes });
  }

  // Datumsfelder melden beim Tippen jede Ziffer als „change“ (Jahr 2027 = 0002, 0020, 0202,
  // 2027). Darum erst speichern, wenn eine Weile nichts kam oder das Feld verlassen wird –
  // sonst landen Zwischenstände in der Datenbank oder lösen Fehlermeldungen aus.
  const DATE_SAVE_DELAY_MS = 800;
  let pendingDates: TaskChanges = {};
  let dateTimer: ReturnType<typeof setTimeout> | undefined;

  function changeDate(field: 'start_date' | 'due_date', value: string) {
    pendingDates = { ...pendingDates, [field]: value || null };
    clearTimeout(dateTimer);
    // Jahr noch unvollständig (0002, 0020, 0202): weiter warten, egal wie langsam getippt
    // wird – gespeichert wird dann spätestens beim Verlassen des Feldes.
    if (value && Number(value.slice(0, 4)) < 1000) return;
    dateTimer = setTimeout(saveDates, DATE_SAVE_DELAY_MS);
  }

  function saveDates() {
    clearTimeout(dateTimer);
    const changes = pendingDates;
    pendingDates = {};
    const changed = Object.entries(changes).some(
      ([field, value]) => task[field as keyof TaskChanges] !== value,
    );
    if (changed) onchange(changes);
  }

  // Wird das Panel entfernt (andere Aufgabe, Neuaufbau nach Fehler), keinen Zeitgeber
  // nachlaufen lassen: onchange gälte dann womöglich schon der nächsten Aufgabe.
  $effect(() => () => clearTimeout(dateTimer));

  function close() {
    // Beim Entfernen des Panels feuert blur nicht zuverlässig – offene Eingaben vorher sichern.
    saveTitle();
    saveNotes();
    saveDates();
    onclose();
  }

  async function closeTransfer() {
    showTransfer = false;
    await tick(); // solange der Dialog offen ist, nimmt der Knopf keinen Fokus an
    transferButton?.focus(); // nach dem Verschieben ist das Panel samt Knopf schon weg
  }

  function toggleLabel(id: number) {
    const ids = task.label_ids.includes(id)
      ? task.label_ids.filter((labelId) => labelId !== id)
      : [...task.label_ids, id];
    onchange({ label_ids: ids });
  }

  function onwindowkey(e: KeyboardEvent) {
    // Esc in Menüs, Dialogen und Eingabezeilen gehört diesen, nicht dem Panel.
    if (e.key !== 'Escape' || e.defaultPrevented || document.querySelector('dialog[open]')) return;
    close();
  }
</script>

<svelte:window onkeydown={onwindowkey} />

<aside class="panel" aria-label={L.taskDetails}>
  <header>
    <input
      class="title"
      bind:value={title}
      maxlength={TITLE_MAX}
      aria-label={L.taskTitle}
      onblur={saveTitle}
      onkeydown={(e) => {
        if (e.key === 'Enter') e.currentTarget.blur();
      }}
    />
    <button class="close" aria-label={L.closePanel} title={L.closePanel} onclick={close}>✕</button>
  </header>

  <div class="fields">
    <label>
      {L.bucket}
      <select value={task.bucket_id} onchange={(e) => onbucket(Number(e.currentTarget.value))}>
        {#each buckets as bucket (bucket.id)}
          <option value={bucket.id}>{bucket.name}</option>
        {/each}
      </select>
    </label>
    <label>
      {L.progress}
      <select
        value={task.progress}
        onchange={(e) => onchange({ progress: e.currentTarget.value as Progress })}
      >
        {#each PROGRESS_ORDER as progress (progress)}
          <option value={progress}>{L.progressLabels[progress]}</option>
        {/each}
      </select>
    </label>
    <label>
      {L.priority}
      <select
        value={task.priority}
        onchange={(e) => onchange({ priority: e.currentTarget.value as Priority })}
      >
        {#each PRIORITY_ORDER as priority (priority)}
          <option value={priority}>{L.priorityLabels[priority]}</option>
        {/each}
      </select>
    </label>
    <label>
      {L.startDate}
      <input
        type="date"
        value={task.start_date ?? ''}
        max={task.due_date ?? undefined}
        onchange={(e) => changeDate('start_date', e.currentTarget.value)}
        onblur={saveDates}
      />
    </label>
    <label>
      {L.dueDate}
      <input
        type="date"
        value={task.due_date ?? ''}
        min={task.start_date ?? undefined}
        onchange={(e) => changeDate('due_date', e.currentTarget.value)}
        onblur={saveDates}
      />
    </label>
  </div>

  <RecurrenceField
    recurrence={task.recurrence}
    due={task.due_date}
    onchange={(recurrence) => {
      saveDates(); // ein noch wartendes Fälligkeitsdatum geht vor der Regel raus
      onchange({ recurrence });
    }}
  />

  <fieldset class="labels">
    <legend>{L.labelsTitle}</legend>
    {#each labels as label (label.id)}
      <button
        type="button"
        aria-pressed={task.label_ids.includes(label.id)}
        style:--label={colorCss(label.color)}
        onclick={() => toggleLabel(label.id)}>{label.name}</button
      >
    {:else}
      <p class="muted">{L.noLabelsHint}</p>
    {/each}
  </fieldset>

  <label class="notes">
    {L.notes}
    <textarea bind:value={notes} maxlength={NOTES_MAX} rows="6" onblur={saveNotes}></textarea>
  </label>

  <LinkList links={task.links} onopen={onlinkopen} onsave={onlinksave} ondelete={onlinkdelete} />

  <Checklist
    items={task.checklist_items}
    onadd={onchecklistadd}
    onupdate={onchecklistupdate}
    ondelete={onchecklistdelete}
  />

  <footer>
    <button bind:this={transferButton} onclick={() => (showTransfer = true)}>{L.transfer}</button>
    <button class="danger" onclick={ondelete}>{L.deleteTask}</button>
  </footer>
</aside>

{#if showTransfer}
  <TransferDialog
    {task}
    {plans}
    {ontransfer}
    onclose={closeTransfer}
  />
{/if}

<style>
  .panel {
    position: relative; /* Bezugsrahmen für .sr-only, wie im Board */
    /* Wächst mit dem Fenster; im kleinsten Fenster (900 px) bleibt daneben Platz fürs Board. */
    flex: 0 0 clamp(22rem, 40vw, 44rem);
    display: flex;
    flex-direction: column;
    gap: 1rem;
    padding: 1rem;
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 8px;
    overflow-y: auto;
  }
  header { display: flex; gap: 0.5rem; align-items: center; }
  .title { flex: 1; font-size: 1.1rem; font-weight: 600; }
  .close { background: none; border-color: transparent; }
  .fields { display: grid; grid-template-columns: repeat(auto-fit, minmax(max(9rem, 30%), 1fr)); gap: 0.6rem; }
  label { display: flex; flex-direction: column; gap: 0.25rem; font-size: 0.85rem; color: var(--muted); }
  label > :global(select), label > :global(input), textarea { color: var(--text); font-size: 0.95rem; }
  .labels { border: none; padding: 0; margin: 0; display: flex; flex-wrap: wrap; gap: 0.35rem; }
  .labels legend { font-size: 0.85rem; color: var(--muted); margin-bottom: 0.3rem; padding: 0; }
  .labels button {
    font-size: 0.85rem;
    padding: 0.15rem 0.55rem;
    border-left: 3px solid var(--label);
  }
  .labels button[aria-pressed='true'] {
    background: color-mix(in srgb, var(--label) 22%, var(--panel));
    font-weight: 600;
  }
  .notes textarea { resize: vertical; }
  footer { margin-top: auto; display: flex; flex-wrap: wrap; gap: 0.5rem; }
</style>
