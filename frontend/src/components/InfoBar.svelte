<script lang="ts">
  // Kurze Meldung unten, auf Wunsch mit Knopf (lib/notice.svelte.ts blendet sie aus).
  // Sitzt eine Zeile über der Rückgängig-Leiste, damit beide gleichzeitig sichtbar bleiben.
  import type { NoticeAction } from '../lib/notice.svelte';

  interface Props {
    message: string;
    action?: NoticeAction | null;
    onaction?: () => void;
  }
  let { message, action, onaction }: Props = $props();
</script>

<div class="info" role="status">
  <span>{message}</span>
  {#if action}<button onclick={onaction}>{action.label}</button>{/if}
</div>

<style>
  .info {
    position: fixed;
    bottom: 5.1rem;
    left: 50%;
    translate: -50% 0;
    z-index: 30;
    display: flex;
    align-items: center;
    gap: 1rem;
    max-width: min(36rem, calc(100vw - 2rem));
    padding: 0.6rem 0.9rem;
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 8px;
    box-shadow: 0 4px 16px rgb(0 0 0 / 0.25);
  }
</style>
