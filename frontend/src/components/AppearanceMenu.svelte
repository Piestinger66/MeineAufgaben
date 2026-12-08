<script lang="ts">
  // Unten in der Seitenleiste: Wie Windows / Hell / Dunkel.
  import { L } from '../lib/labels.de';
  import { THEMES, themeLabel } from '../lib/theme';
  import type { Theme } from '../lib/types';
  import Menu from './Menu.svelte';

  interface Props {
    theme: Theme;
    onchange: (theme: Theme) => void;
  }
  let { theme, onchange }: Props = $props();

  // Was Windows gerade vorgibt; ändert sich sofort mit, wenn Windows umschaltet.
  // (data-theme ändert nur color-scheme, nicht diese Abfrage – sie zeigt immer Windows.)
  const query = window.matchMedia('(prefers-color-scheme: dark)');
  let systemDark = $state(query.matches);
  $effect(() => {
    const update = () => (systemDark = query.matches);
    query.addEventListener('change', update);
    return () => query.removeEventListener('change', update);
  });

  // Menu setzt aria-label und title aus label („Darstellung: Wie Windows (hell)“). Sichtbar steht
  // nur der hintere Teil hinter ◐, damit die Fußzeile einzeilig bleibt; er ist im Namen enthalten.
  const current = $derived(themeLabel(theme, systemDark));
  const label = $derived(`${L.appearance}: ${current}`);
</script>

<Menu {label} plain up>
  {#snippet button()}<span class="current"><span aria-hidden="true">◐</span> {current}</span>{/snippet}
  {#snippet children(close)}
    {#each THEMES as option (option)}
      <button
        role="menuitemradio"
        aria-checked={theme === option}
        aria-describedby={option === 'system' ? 'theme-system-hint' : undefined}
        onclick={() => {
          close();
          onchange(option);
        }}
      >
        <span class="check" aria-hidden="true">{theme === option ? '✓' : ''}</span>
        <span class="text">
          {themeLabel(option, systemDark)}
          {#if option === 'system'}
            <span id="theme-system-hint" class="hint muted">{L.themeSystemHint}</span>
          {/if}
        </span>
      </button>
    {/each}
  {/snippet}
</Menu>

<style>
  /* feste Spalte für das Häkchen, damit die Texte (und der Hinweis) untereinander stehen */
  button { display: flex; align-items: baseline; }
  .check { flex: 0 0 1.1em; }
  .text { display: flex; flex-direction: column; }
  .hint { font-size: 0.8rem; }
  .current { white-space: nowrap; }
</style>
