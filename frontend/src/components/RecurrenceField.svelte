<script lang="ts">
  // Feld „Wiederholen“ im Seitenpanel. Alle Regeln stehen in lib/recurrence.ts.
  import { L } from '../lib/labels.de';
  import {
    PRESETS,
    UNITS,
    presetOf,
    recurrenceFor,
    summary,
    toggleWeekday,
    weekdayOf,
    withInterval,
    withUnit,
    withUntil,
    type Preset,
  } from '../lib/recurrence';
  import type { RecurUnit, Recurrence } from '../lib/types';

  interface Props {
    recurrence: Recurrence | null;
    due: string | null;
    onchange: (recurrence: Recurrence | null) => void;
  }
  let { recurrence: saved, due, onchange }: Props = $props();

  // Eigener Stand: Folgt der gespeicherten Regel, übernimmt aber jede Eingabe sofort. Sonst
  // baute eine schnelle zweite Eingabe (weiterer Wochentag, Intervall) auf dem alten Stand auf,
  // bevor die Antwort des Programms da ist, und überschriebe die erste.
  let recurrence = $derived(saved);

  function set(next: Recurrence | null) {
    recurrence = next;
    onchange(next);
  }

  // „Benutzerdefiniert“ bleibt offen, auch wenn die Regel wie eine feste Auswahl aussieht
  // (z. B. nach „Alle 1 Wochen“). Das Panel wird je Aufgabe neu aufgebaut ({#key}).
  let customOpen = $state(false);
  const preset = $derived<Preset>(customOpen && recurrence ? 'custom' : presetOf(recurrence));

  // Ohne gewählte Tage gilt der Wochentag der Fälligkeit – so zeigen es auch die Knöpfe.
  const selectedDays = $derived(recurrence?.weekdays ?? (due ? [weekdayOf(due)] : []));

  function choose(value: Preset) {
    customOpen = value === 'custom';
    set(recurrenceFor(value, recurrence));
  }

  // Enddatum wie die Datumsfelder im Panel: Das Feld meldet jede getippte Ziffer – erst
  // speichern, wenn eine Weile nichts kam oder das Feld verlassen wird.
  const UNTIL_SAVE_DELAY_MS = 800;
  let pendingUntil: string | null | undefined;
  let untilTimer: ReturnType<typeof setTimeout> | undefined;

  function changeUntil(value: string) {
    pendingUntil = value || null;
    clearTimeout(untilTimer);
    if (value && Number(value.slice(0, 4)) < 1000) return; // Jahr noch unvollständig
    untilTimer = setTimeout(saveUntil, UNTIL_SAVE_DELAY_MS);
  }

  function saveUntil() {
    clearTimeout(untilTimer);
    const until = pendingUntil;
    pendingUntil = undefined;
    if (until === undefined || !recurrence || until === recurrence.until) return;
    if (until && Number(until.slice(0, 4)) < 1000) return; // unfertig verlassen: verwerfen
    set(withUntil(recurrence, until));
  }

  $effect(() => () => clearTimeout(untilTimer));
</script>

<div class="recurrence">
  <label>
    {L.repeat}
    <select value={preset} onchange={(e) => choose(e.currentTarget.value as Preset)}>
      {#each PRESETS as p (p)}
        <option value={p}>{L.recurrencePresets[p]}</option>
      {/each}
    </select>
  </label>

  {#if recurrence && preset === 'custom'}
    {const rule = $derived(recurrence)}
    <div class="custom">
      <label class="interval">
        {L.every}
        <input
          type="number"
          min="1"
          max="99"
          value={recurrence.interval}
          onchange={(e) => set(withInterval(rule, e.currentTarget.valueAsNumber))}
        />
      </label>
      <label class="unit">
        <span class="sr-only">{L.recurUnitTitle}</span>
        <select
          value={recurrence.unit}
          onchange={(e) => set(withUnit(rule, e.currentTarget.value as RecurUnit))}
        >
          {#each UNITS as unit (unit)}
            <option value={unit}>{L.recurUnits[unit]}</option>
          {/each}
        </select>
      </label>
      {#if recurrence.unit === 'week'}
        <div class="days" role="group" aria-label={L.weekdaysTitle}>
          {#each L.weekdaysShort as name, day (day)}
            <button
              type="button"
              aria-pressed={selectedDays.includes(day)}
              onclick={() => set(toggleWeekday(rule, day, due))}>{name}</button
            >
          {/each}
        </div>
      {/if}
    </div>
  {/if}

  {#if recurrence}
    <label>
      {L.endsOn}
      <input
        type="date"
        value={recurrence.until ?? ''}
        min={due ?? undefined}
        onchange={(e) => changeUntil(e.currentTarget.value)}
        onblur={saveUntil}
      />
    </label>
    <p class="summary">{summary(recurrence, due)}</p>
  {/if}
</div>

<style>
  .recurrence { display: flex; flex-direction: column; gap: 0.6rem; }
  label {
    display: flex;
    flex-direction: column;
    gap: 0.25rem;
    font-size: 0.85rem;
    color: var(--muted);
  }
  label > :global(select),
  label > :global(input) { color: var(--text); font-size: 0.95rem; }
  .custom { display: flex; flex-wrap: wrap; align-items: end; gap: 0.5rem; }
  .interval input { width: 4.5rem; }
  .unit { flex: 1; }
  .days { display: flex; flex-wrap: wrap; gap: 0.25rem; width: 100%; }
  .days button { min-width: 2.2rem; padding: 0.15rem 0.35rem; font-size: 0.85rem; }
  .days button[aria-pressed='true'] {
    background: var(--accent);
    border-color: var(--accent);
    color: white;
    font-weight: 600;
  }
  .summary { margin: 0; font-size: 0.85rem; color: var(--muted); }
</style>
