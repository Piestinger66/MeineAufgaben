<script lang="ts">
  // Aufklappmenü: Knopf + Liste von Einträgen. Schließt bei Klick daneben und mit Escape.
  // Einträge liefert der Aufrufer als Snippet; es bekommt close() zum Schließen.
  import type { Snippet } from 'svelte';

  interface Props {
    label: string;
    align?: 'left' | 'right';
    plain?: boolean;
    /** menu: Einträge sind Knöpfe; dialog: beliebiger Inhalt (z. B. Kontrollkästchen). */
    kind?: 'menu' | 'dialog';
    /** nach oben aufklappen (unten in der Seitenleiste) */
    up?: boolean;
    button: Snippet;
    children: Snippet<[() => void]>;
  }
  let { label, align = 'left', plain = false, kind = 'menu', up = false, button, children }: Props = $props();

  let open = $state(false);
  let root = $state<HTMLElement>();
  const close = () => (open = false);

  function onwindowclick(e: MouseEvent) {
    if (open && root && !root.contains(e.target as Node)) open = false;
  }
  function onwindowkey(e: KeyboardEvent) {
    if (open && e.key === 'Escape') {
      open = false;
      e.preventDefault(); // TaskPanel ignoriert behandelte Esc-Tasten
    }
  }
</script>

<svelte:window onclick={onwindowclick} onkeydown={onwindowkey} />

<div class="menu-root" bind:this={root}>
  <button
    class="trigger"
    class:plain
    aria-haspopup={kind}
    aria-expanded={open}
    aria-label={label}
    title={label}
    onclick={() => (open = !open)}
  >
    {@render button()}
  </button>
  {#if open}
    <div class="menu" class:right={align === 'right'} class:up role={kind} aria-label={label}>
      {@render children(close)}
    </div>
  {/if}
</div>

<style>
  .menu-root { position: relative; }
  .trigger { display: flex; align-items: center; gap: 0.35rem; }
  .plain { background: none; border-color: transparent; }
  .plain:hover { border-color: var(--border); }
  .right { left: auto; right: 0; }
  .up { top: auto; bottom: calc(100% + 0.25rem); }
</style>
