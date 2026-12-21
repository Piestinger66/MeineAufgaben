<script lang="ts">
  // „Start und Erinnerung“: Mit Windows starten und tägliche Erinnerung. Jede Änderung wird
  // sofort gespeichert. Den Autostart setzt das Programmfenster in der Windows-Registry; im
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

  $effect(() => {
    dialog?.showModal();
  });

  async function attempt(action: () => Promise<void>) {
    error = null;
    busy = true;
    try {
      await action();
    } catch (e) {
      error = e instanceof ApiError ? e.message : L.errors.unknown;
      // echten Stand zurückholen (z. B. wenn Windows den Autostart abgelehnt hat)
      [autostart, reminder] = await Promise.all([
        api.getAutostart().catch(() => autostart),
        api.getReminder().catch(() => reminder),
      ]);
    } finally {
      busy = false;
    }
  }

  onMount(() => {
    attempt(async () => {
      [autostart, reminder] = await Promise.all([api.getAutostart(), api.getReminder()]);
      loaded = true;
    });
  });

  const toggleAutostart = (enabled: boolean) =>
    attempt(async () => {
      autostart = await api.setAutostart(enabled);
    });

  const saveReminder = (changes: Partial<ReminderSetting>) =>
    attempt(async () => {
      reminder = await api.setReminder({ ...reminder, ...changes });
    });
</script>

<dialog
  bind:this={dialog}
  aria-labelledby="startup-title"
  aria-busy={busy}
  oncancel={(e) => {
    e.preventDefault();
    onclose();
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
          disabled={busy}
          aria-describedby="reminder-hint"
          onchange={(e) => saveReminder({ enabled: e.currentTarget.checked })}
        />
        {L.dailyReminder}
      </label>
      <input
        type="time"
        aria-label={L.reminderTime}
        value={reminder.time}
        disabled={!reminder.enabled || busy}
        required
        onchange={(e) => {
          const time = e.currentTarget.value;
          if (time && time !== reminder.time) saveReminder({ time });
        }}
      />
    </div>
    <p id="reminder-hint" class="hint muted">{L.dailyReminderHint}</p>
  {/if}

  {#if error}<p class="error" role="alert">{error}</p>{/if}

  <div class="actions">
    <button onclick={onclose}>{L.close}</button>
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
