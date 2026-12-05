<script lang="ts">
  // Eingabefeld für Namen: Enter oder Verlassen speichert, Escape bricht ab.
  // Leere Eingabe = Abbrechen (der Server würde sie ohnehin ablehnen).
  import { untrack } from 'svelte';

  interface Props {
    value?: string;
    label: string;
    maxlength: number;
    onsave: (value: string) => void;
    oncancel: () => void;
  }
  let { value = '', label, maxlength, onsave, oncancel }: Props = $props();

  let text = $state(untrack(() => value));
  let input = $state<HTMLInputElement>();
  let done = false; // Enter und das folgende blur dürfen nicht doppelt speichern

  $effect(() => {
    input?.focus();
    input?.select();
  });

  function finish(save: boolean) {
    if (done) return;
    done = true;
    const trimmed = text.trim();
    if (save && trimmed && trimmed !== value) onsave(trimmed);
    else oncancel();
  }

  function onkeydown(e: KeyboardEvent) {
    if (e.key === 'Enter') {
      e.preventDefault();
      finish(true);
    } else if (e.key === 'Escape') {
      e.preventDefault();
      e.stopPropagation();
      finish(false);
    }
  }
</script>

<input
  bind:this={input}
  bind:value={text}
  {maxlength}
  aria-label={label}
  placeholder={label}
  {onkeydown}
  onblur={() => finish(true)}
/>

<style>
  input { width: 100%; }
</style>
