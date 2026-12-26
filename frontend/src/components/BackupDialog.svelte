<script lang="ts">
  // Sicherungen verwalten: von Hand sichern, wiederherstellen (auch aus Datei), löschen.
  // Spricht selbst mit der API; nach dem Wiederherstellen meldet er onrestored – die App lädt
  // dann komplett neu, weil sich alle Pläne geändert haben können.
  import { onMount } from 'svelte';
  import * as api from '../lib/api/backups';
  import { ApiError } from '../lib/api/client';
  import { formatCreated, formatSize, reasonLabel } from '../lib/backups';
  import { L } from '../lib/labels.de';
  import type { BackupInfo } from '../lib/types';
  import ConfirmDialog from './ConfirmDialog.svelte';

  interface Props {
    onrestored: () => void;
    onclose: () => void;
  }
  let { onrestored, onclose }: Props = $props();

  interface Confirmation {
    message: string;
    label: string;
    run: () => Promise<void>;
  }

  let dialog = $state<HTMLDialogElement>();
  let fileInput = $state<HTMLInputElement>();
  let folder = $state('');
  let backups = $state<BackupInfo[]>([]);
  let loaded = $state(false);
  let busy = $state(false);
  let error = $state<string | null>(null);
  let confirmation = $state<Confirmation | null>(null);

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
    } finally {
      busy = false;
    }
  }

  async function load() {
    const list = await api.listBackups();
    folder = list.folder;
    backups = list.backups;
    loaded = true;
  }

  onMount(() => {
    attempt(load);
  });

  const backupNow = () =>
    attempt(async () => {
      await api.createBackup();
      await load();
    });

  function askRestore(backup: BackupInfo) {
    confirmation = {
      message: L.confirmRestore(formatCreated(backup.created)),
      label: L.restore,
      run: async () => {
        await api.restoreBackup(backup.name);
        onrestored();
      },
    };
  }

  function askDelete(backup: BackupInfo) {
    confirmation = {
      message: L.confirmDeleteBackup(formatCreated(backup.created)),
      label: L.delete,
      run: async () => {
        await api.deleteBackup(backup.name);
        await load();
      },
    };
  }

  function pickedFile(input: HTMLInputElement) {
    const file = input.files?.[0];
    input.value = ''; // dieselbe Datei soll sich erneut wählen lassen
    if (!file) return;
    confirmation = {
      message: L.confirmRestoreFile(file.name),
      label: L.restore,
      run: async () => {
        await api.restoreFromFile(file);
        onrestored();
      },
    };
  }

  function confirm() {
    const pending = confirmation;
    confirmation = null;
    if (pending) attempt(pending.run);
  }
</script>

<dialog
  bind:this={dialog}
  aria-labelledby="backups-title"
  aria-busy={busy}
  oncancel={(e) => {
    e.preventDefault();
    if (!busy) onclose();
  }}
>
  <h2 id="backups-title">{L.backups}</h2>
  <p class="muted hint">{L.backupsHint}</p>
  {#if folder}
    <p class="folder"><span class="muted">{L.backupFolder}:</span> <code>{folder}</code></p>
  {/if}

  {#if error}<p class="error" role="alert">{error}</p>{/if}
  <p class="status" aria-live="polite">{busy ? L.pleaseWait : ''}</p>

  <div class="toolbar">
    <button onclick={backupNow} disabled={busy}>{L.backupNow}</button>
    <button onclick={() => fileInput?.click()} disabled={busy}>{L.restoreFromFile}</button>
    <input
      bind:this={fileInput}
      type="file"
      accept=".zip,application/zip"
      hidden
      onchange={(e) => pickedFile(e.currentTarget)}
    />
  </div>

  {#if loaded && backups.length === 0}
    <p class="muted">{L.noBackups}</p>
  {:else if backups.length > 0}
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th scope="col">{L.backupDate}</th>
            <th scope="col">{L.backupReason}</th>
            <th scope="col" class="number">{L.backupTasks}</th>
            <th scope="col" class="number">{L.backupSize}</th>
            <th scope="col"><span class="sr-only">{L.backupActions}</span></th>
          </tr>
        </thead>
        <tbody>
          {#each backups as backup (backup.name)}
            {const created = $derived(formatCreated(backup.created))}
            {const reason = $derived(reasonLabel(backup.reason))}
            <tr>
              <td>{created}</td>
              <td>{reason}</td>
              <td class={['number', { damaged: backup.tasks === null }]}>
                {backup.tasks ?? L.backupDamaged}
              </td>
              <td class="number">{formatSize(backup.size)}</td>
              <td class="row-actions">
                <button
                  aria-label={L.restoreNamed(created, reason)}
                  title={L.restoreNamed(created, reason)}
                  disabled={busy || backup.tasks === null}
                  onclick={() => askRestore(backup)}>{L.restore}</button
                >
                <button
                  class="danger"
                  aria-label={L.deleteBackupNamed(created, reason)}
                  title={L.deleteBackupNamed(created, reason)}
                  disabled={busy}
                  onclick={() => askDelete(backup)}>{L.delete}</button
                >
              </td>
            </tr>
          {/each}
        </tbody>
      </table>
    </div>
  {/if}

  <div class="actions">
    <button onclick={onclose} disabled={busy}>{L.close}</button>
  </div>
</dialog>

{#if confirmation}
  <ConfirmDialog
    message={confirmation.message}
    confirmLabel={confirmation.label}
    onconfirm={confirm}
    oncancel={() => (confirmation = null)}
  />
{/if}

<style>
  dialog { max-width: 46rem; width: min(46rem, 92vw); }
  h2 { margin-top: 0; }
  .hint { font-size: 0.9rem; }
  .folder { font-size: 0.9rem; overflow-wrap: anywhere; }
  code { user-select: all; }
  .error { color: var(--danger); }
  .status { min-height: 1.2em; margin: 0.25rem 0; font-size: 0.9rem; }
  .toolbar { display: flex; gap: 0.5rem; flex-wrap: wrap; margin-bottom: 0.75rem; }
  .table-wrap { max-height: 50vh; overflow-y: auto; }
  table { width: 100%; border-collapse: collapse; font-size: 0.9rem; }
  th, td { text-align: left; padding: 0.35rem 0.5rem; border-bottom: 1px solid var(--border); }
  th { position: sticky; top: 0; background: var(--panel); }
  .number { text-align: right; white-space: nowrap; }
  .damaged { color: var(--danger); }
  .row-actions { display: flex; gap: 0.35rem; justify-content: flex-end; }
  .row-actions button { padding: 0.2rem 0.6rem; }
</style>
