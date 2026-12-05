<script lang="ts">
  // Auswahl aus der festen Palette als Radiogruppe (per Tastatur und Screenreader bedienbar).
  import { COLOR_KEYS, colorCss, type ColorKey } from '../lib/colors';
  import { COLOR_LABELS, L } from '../lib/labels.de';

  interface Props {
    value: ColorKey;
    onchange: (color: ColorKey) => void;
  }
  let { value, onchange }: Props = $props();
</script>

<div class="swatches" role="radiogroup" aria-label={L.color}>
  {#each COLOR_KEYS as key (key)}
    <button
      type="button"
      role="radio"
      aria-checked={key === value}
      aria-label={COLOR_LABELS[key]}
      title={COLOR_LABELS[key]}
      class="swatch"
      class:selected={key === value}
      style:background={colorCss(key)}
      onclick={() => onchange(key)}
    ></button>
  {/each}
</div>

<style>
  .swatches { display: flex; flex-wrap: wrap; gap: 0.3rem; }
  .swatch {
    width: 1.4rem;
    height: 1.4rem;
    padding: 0;
    border-radius: 50%;
    border: 2px solid transparent;
  }
  .selected { border-color: var(--text); box-shadow: inset 0 0 0 2px var(--panel); }
</style>
