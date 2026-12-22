<script lang="ts">
  // Eingabezeile der Übersicht: neue Aufgabe mit Plan und (freiwilliger) Fälligkeit. Enter legt
  // an; Plan und Datum bleiben für die nächste Aufgabe stehen.
  import PlanSelect from './PlanSelect.svelte';
  import { L } from '../lib/labels.de';
  import { TITLE_MAX } from '../lib/limits';
  import { pickPlan, restoredTitle, tomorrow } from '../lib/quickAdd';
  import type { PlanSummary } from '../lib/types';

  interface Props {
    /** angebotene (aktive) Pläne */
    plans: PlanSummary[];
    preferred: number | null;
    today: string;
    /** true, wenn angelegt – sonst kommt der Titel zurück ins Feld */
    oncreate: (planId: number, title: string, due: string | null) => Promise<boolean>;
  }
  let { plans, preferred, today, oncreate }: Props = $props();

  let title = $state('');
  let due = $state('');
  let titleField = $state<HTMLInputElement>();
  let dueField = $state<HTMLInputElement>();

  // Gilt, bis der Nutzer wählt; ändern sich Pläne oder Vorauswahl, wird neu bestimmt
  // (beschreibbares $derived).
  let planId = $derived(pickPlan(plans, preferred));

  const shortcuts = $derived([
    { label: L.today, day: today },
    { label: L.tomorrow, day: tomorrow(today) },
  ]);

  export function focus() {
    titleField?.focus();
  }

  async function submit() {
    const text = title.trim();
    if (!text || planId === null) return;
    // Halb getipptes Datum: Das Feld liefert dann leer – nicht stillschweigend ohne Datum anlegen.
    if (dueField && !dueField.reportValidity()) return;
    // Sofort leeren: Man kann gleich weitertippen, und ein zweites Enter legt nicht doppelt an.
    title = '';
    if (!(await oncreate(planId, text, due || null))) title = restoredTitle(text, title);
  }

  function onkeydown(e: KeyboardEvent) {
    if (e.key === 'Enter') {
      e.preventDefault();
      submit();
    } else if (e.key === 'Escape' && (title || due)) {
      e.preventDefault(); // TaskPanel ignoriert behandelte Esc – leert nur die Zeile
      title = '';
      due = '';
    }
  }

  function toggleDay(day: string) {
    due = due === day ? '' : day;
    focus();
  }
</script>

<div class="quick-add" role="group" aria-label={L.quickAddHint}>
  <input
    bind:this={titleField}
    bind:value={title}
    class="title"
    type="text"
    maxlength={TITLE_MAX}
    disabled={plans.length === 0}
    placeholder={plans.length ? L.quickAddPlaceholder : L.quickAddNoPlan}
    title={L.quickAddHint}
    aria-label={L.quickAddHint}
    {onkeydown}
  />
  <PlanSelect {plans} bind:value={planId} />
  <input
    bind:this={dueField}
    bind:value={due}
    type="date"
    min="1000-01-01"
    max="9999-12-31"
    disabled={plans.length === 0}
    title={L.dueDate}
    aria-label={L.dueDate}
    {onkeydown}
  />
  {#each shortcuts as { label, day } (label)}
    <button
      type="button"
      disabled={plans.length === 0}
      aria-pressed={due === day}
      onclick={() => toggleDay(day)}>{label}</button
    >
  {/each}
</div>

<style>
  .quick-add { display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem; }
  .title { flex: 1 1 16rem; min-width: 0; }
  button[aria-pressed='true'] { border-color: var(--accent); color: var(--accent); }
  input:disabled { opacity: 0.6; }
</style>
