<script lang="ts">
  // „Start und Erinnerung“: Mit Windows starten und tägliche Erinnerung. Jede Änderung wird
  // sofort gespeichert, die Uhrzeit erst nach der Eingabe (siehe saveTime). Den Autostart setzt das Programmfenster in der Windows-Registry; im
  // Browserbetrieb ist der Schalter gesperrt.
  import { onMount } from 'svelte';
  import * as api from '../lib/api/settings';
  import { ApiError } from '../lib/api/client';
  import { L } from '../lib/labels.de';
  import type { AutostartState, ReminderSetting } from '../lib/types';

  interface Props {
    onclose: () => void;
  }
  let { onclose }: Props = $props();

  let dialog = $state<HTMLDialogElement>();
  let autostart = $state<AutostartState>({ available: false, enabled: false });
  let reminder = $state<ReminderSetting>({ enabled: true, time: '08:00' });
  let loaded = $state(false);
  let busy = $state(false);
  let error = $state<string | null>(null);
  let timeField = $state<HTMLInputElement>();
  /** laufendes Speichern der Erinnerung; false = fehlgeschlagen */
  let saving: Promise<boolean> = Promise.resolve(true);

  $effect(() => {
    dialog?.showModal();
  });

  async function attempt(action: () => Promise<void>): Promise<boolean> {
    error = null;
    try {
      await action();
      return true;
    } catch (e) {
      error = e instanceof ApiError ? e.message : L.errors.unknown;
      // echten Stand zurückholen (z. B. wenn Windows den Autostart abgelehnt hat)
      [autostart, reminder] = await Promise.all([
        api.getAutostart().catch(() => autostart),
        api.getReminder().catch(() => reminder),
      ]);
      return false;
    }
  }

  onMount(() => {
    attempt(async () => {
      [autostart, reminder] = await Promise.all([api.getAutostart(), api.getReminder()]);
      loaded = true;
    });
  });

  async function toggleAutostart(enabled: boolean) {
    busy = true;
    await attempt(async () => {
      autostart = await api.setAutostart(enabled);
    });
    busy = false;
  }

  // Ohne Sperre der Felder: Ein gesperrtes Feld verliert den Fokus, und der Klick, der das
  // Uhrzeitfeld verlässt, ginge verloren. Nacheinander, damit die letzte Änderung gewinnt.
  function saveReminder(changes: Partial<ReminderSetting>) {
    const next = { ...reminder, ...changes };
    reminder = next;
    saving = saving.then(() =>
      attempt(async () => {
        await api.setReminder(next);
      }),
    );
  }

  // Erst beim Verlassen des Feldes, mit Enter oder beim Schließen: Der Browser meldet „change“
  // nach jeder Ziffer – sonst würde beim Tippen von 0600 schon 00:00 gespeichert.
  function saveTime() {
    if (!timeField) return;
    const time = timeField.value;
    if (!time) timeField.value = reminder.time; // unvollständig: alte Uhrzeit zeigen
    else if (time !== reminder.time) saveReminder({ time });
  }

  async function close() {
    saveTime();
    const saved = await saving;
    saving = Promise.resolve(true); // nach einem Fehler schließt der nächste Versuch
    if (saved) onclose();
  }
</script>

<dialog
  bind:this={dialog}
  aria-labelledby="startup-title"
  aria-busy={busy}
  oncancel={(e) => {
    e.preventDefault();
    close();
  }}
>
  <h2 id="startup-title">{L.startup}</h2>

  {#if loaded}
    <label class="row">
      <input
        type="checkbox"
        checked={autostart.enabled}
        disabled={!autostart.available || busy}
        aria-describedby="autostart-hint"
        onchange={(e) => toggleAutostart(e.currentTarget.checked)}
      />
      {L.startWithWindows}
    </label>
    <p id="autostart-hint" class="hint muted">
      {autostart.available ? L.startWithWindowsHint : L.startWithWindowsUnavailable}
    </p>

    <div class="row">
      <label class="row">
        <input
          type="checkbox"
          checked={reminder.enabled}
          aria-describedby="reminder-hint"
          onchange={(e) => saveReminder({ enabled: e.currentTarget.checked })}
        />
        {L.dailyReminder}
      </label>
      <input
        bind:this={timeField}
        type="time"
        aria-label={L.reminderTime}
        value={reminder.time}
        disabled={!reminder.enabled}
        required
        onblur={saveTime}
        onkeydown={(e) => {
          if (e.key === 'Enter') saveTime();
        }}
      />
    </div>
    <p id="reminder-hint" class="hint muted">{L.dailyReminderHint}</p>
  {/if}

  {#if error}<p class="error" role="alert">{error}</p>{/if}

  <div class="actions">
    <button onclick={close}>{L.close}</button>
  </div>
</dialog>

<style>
  dialog { max-width: 32rem; width: min(32rem, 92vw); }
  h2 { margin-top: 0; }
  .row { display: flex; align-items: center; gap: 0.5rem; }
  .hint { font-size: 0.85rem; margin: 0.25rem 0 1rem 1.6rem; }
  .error { color: var(--danger); }
  .actions { display: flex; justify-content: flex-end; }
</style>
