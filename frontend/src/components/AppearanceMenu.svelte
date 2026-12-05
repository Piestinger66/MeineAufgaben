<script lang="ts">
  // Unten in der Seitenleiste: Wie Windows / Hell / Dunkel.
  import { L } from '../lib/labels.de';
  import { THEMES } from '../lib/theme';
  import type { Theme } from '../lib/types';
  import Menu from './Menu.svelte';

  interface Props {
    theme: Theme;
    onchange: (theme: Theme) => void;
  }
  let { theme, onchange }: Props = $props();

  // Sichtbarer Text = zugänglicher Name (Menu setzt aria-label und title aus label).
  const label = $derived(`${L.appearance}: ${L.themeLabels[theme]}`);
</script>

<Menu {label} plain up>
  {#snippet button()}<span>{label}</span>{/snippet}
  {#snippet children(close)}
    {#each THEMES as option (option)}
      <button
        role="menuitemradio"
        aria-checked={theme === option}
        onclick={() => {
          close();
          onchange(option);
        }}
      >
        <span class="check" aria-hidden="true">{theme === option ? '✓' : ''}</span>
        {L.themeLabels[option]}
      </button>
    {/each}
  {/snippet}
</Menu>

<style>
  /* feste Spalte für das Häkchen, damit die Texte untereinander stehen */
  .check { display: inline-block; width: 1.1em; }
</style>
