<script lang="ts">
  // Hinweis unten mit „Rückgängig“ – App blendet ihn nach Ablauf der Frist aus.
  import { L } from '../lib/labels.de';

  interface Props {
    message: string;
    onundo: () => void;
  }
  let { message, onundo }: Props = $props();
</script>

<div class="undo" role="status">
  <span>{message}</span>
  <button onclick={onundo}>{L.undo}</button>
</div>

<style>
  .undo {
    position: fixed;
    bottom: 1.25rem;
    left: 50%;
    translate: -50% 0;
    z-index: 30;
    display: flex;
    align-items: center;
    gap: 1rem;
    padding: 0.6rem 0.9rem;
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 8px;
    box-shadow: 0 4px 16px rgb(0 0 0 / 0.25);
  }
</style>
