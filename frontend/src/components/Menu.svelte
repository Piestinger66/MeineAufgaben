<script lang="ts">
  // Aufklappmenü: Knopf + Liste von Einträgen. Schließt bei Klick daneben und mit Escape.
  // Einträge liefert der Aufrufer als Snippet; es bekommt close() zum Schließen.
  import type { Snippet } from 'svelte';

  interface Props {
    label: string;
    align?: 'left' | 'right';
    plain?: boolean;
    button: Snippet;
    children: Snippet<[() => void]>;
  }
  let { label, align = 'left', plain = false, button, children }: Props = $props();

  let open = $state(false);
  let root = $state<HTMLElement>();
  const close = () => (open = false);

  function onwindowclick(e: MouseEvent) {
    if (open && root && !root.contains(e.target as Node)) open = false;
  }
  function onwindowkey(e: KeyboardEvent) {
    if (open && e.key === 'Escape') open = false;
  }
</script>

<svelte:window onclick={onwindowclick} onkeydown={onwindowkey} />

<div class="menu-root" bind:this={root}>
  <button
    class="trigger"
    class:plain
    aria-haspopup="menu"
    aria-expanded={open}
    aria-label={label}
    title={label}
    onclick={() => (open = !open)}
  >
    {@render button()}
  </button>
  {#if open}
    <div class="menu" class:right={align === 'right'} role="menu">{@render children(close)}</div>
  {/if}
</div>

<style>
  .menu-root { position: relative; }
  .trigger { display: flex; align-items: center; gap: 0.35rem; }
  .plain { background: none; border-color: transparent; }
  .plain:hover { border-color: var(--border); }
  .right { left: auto; right: 0; }
</style>
