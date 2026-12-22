<script lang="ts">
  // Aufklappfeld am Kalendertag: neue Aufgabe, fällig an diesem Tag. Enter legt an und lässt das
  // Feld offen; Esc, ein Klick daneben oder das Verlassen mit Tab schließt.
  import { onMount } from 'svelte';
  import PlanSelect from './PlanSelect.svelte';
  import { L } from '../lib/labels.de';
  import { TITLE_MAX } from '../lib/limits';
  import { pickPlan, restoredTitle } from '../lib/quickAdd';
  import type { PlanSummary } from '../lib/types';

  interface Props {
    label: string;
    /** angebotene (aktive und eingeblendete) Pläne */
    plans: PlanSummary[];
    preferred: number | null;
    /** Kopf des Tages samt „+“: Klicks und Fokus darin gelten nicht als „daneben“ */
    anchor: HTMLElement | undefined;
    /** öffnet nach oben bzw. nach links, damit das Raster nichts abschneidet */
    above: boolean;
    toLeft: boolean;
    /** true, wenn angelegt – sonst kommt der Titel zurück ins Feld */
    oncreate: (planId: number, title: string) => Promise<boolean>;
    /** refocus: Fokus zurück auf das „+“ (Esc) */
    onclose: (refocus: boolean) => void;
  }
  let { label, plans, preferred, anchor, above, toLeft, oncreate, onclose }: Props = $props();

  let title = $state('');
  let titleField = $state<HTMLInputElement>();
  let planId = $derived(pickPlan(plans, preferred));

  onMount(() => {
    titleField?.focus();
    const outside = (target: EventTarget | null) =>
      target instanceof Node && !anchor?.contains(target);
    const onpointerdown = (e: PointerEvent) => {
      if (outside(e.target)) onclose(false);
    };
    // relatedTarget ist null, wenn nur das Fenster den Fokus verliert – dann offen lassen.
    const onfocusout = (e: FocusEvent) => {
      if (outside(e.relatedTarget)) onclose(false);
    };
    // capture: svelte-dnd-action hält Ereignisse auf Aufgaben teils an.
    window.addEventListener('pointerdown', onpointerdown, true);
    anchor?.addEventListener('focusout', onfocusout);
    return () => {
      window.removeEventListener('pointerdown', onpointerdown, true);
      anchor?.removeEventListener('focusout', onfocusout);
    };
  });

  async function submit() {
    const text = title.trim();
    if (!text || planId === null) return;
    // Sofort leeren: Man kann gleich weitertippen, und ein zweites Enter legt nicht doppelt an.
    title = '';
    if (!(await oncreate(planId, text))) title = restoredTitle(text, title);
  }

  function onkeydown(e: KeyboardEvent) {
    if (e.key === 'Escape') {
      e.preventDefault(); // TaskPanel ignoriert behandelte Esc
      onclose(true);
    }
  }

  function ontitlekey(e: KeyboardEvent) {
    if (e.key !== 'Enter') return;
    e.preventDefault();
    submit();
  }
</script>

<!-- svelte-ignore a11y_interactive_supports_focus (der Fokus liegt immer in den Feldern) -->
<div class="popup" class:above class:left={toLeft} role="dialog" aria-label={label} {onkeydown}>
  <input
    bind:this={titleField}
    bind:value={title}
    type="text"
    maxlength={TITLE_MAX}
    placeholder={L.quickAddPlaceholder}
    aria-label={L.taskTitle}
    onkeydown={ontitlekey}
  />
  <PlanSelect {plans} bind:value={planId} />
</div>

<style>
  .popup {
    position: absolute;
    /* neben dem Tag, damit die neue Aufgabe darin zu sehen ist */
    top: 0;
    left: calc(100% + 0.5rem);
    z-index: 10;
    width: 15rem;
    display: flex;
    flex-direction: column;
    gap: 0.4rem;
    padding: 0.5rem;
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 6px;
    box-shadow: 0 4px 16px rgb(0 0 0 / 0.2);
  }
  .above { top: auto; bottom: 0; }
  .left { left: auto; right: calc(100% + 0.5rem); }
  input { width: 100%; }
</style>
