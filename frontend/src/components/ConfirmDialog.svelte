<script lang="ts">
  // Rückfrage vor endgültigen Aktionen. Wird vom Aufrufer per {#if} ein- und ausgeblendet.
  import { L } from '../lib/labels.de';

  interface Props {
    message: string;
    confirmLabel: string;
    onconfirm: () => void;
    oncancel: () => void;
  }
  let { message, confirmLabel, onconfirm, oncancel }: Props = $props();

  let dialog = $state<HTMLDialogElement>();
  $effect(() => {
    dialog?.showModal();
  });
</script>

<dialog
  bind:this={dialog}
  aria-label={confirmLabel}
  oncancel={(e) => {
    e.preventDefault();
    oncancel();
  }}
>
  <p>{message}</p>
  <div class="actions">
    <button onclick={oncancel}>{L.cancel}</button>
    <button class="danger" onclick={onconfirm}>{confirmLabel}</button>
  </div>
</dialog>
