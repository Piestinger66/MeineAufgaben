<script lang="ts">
  // Auswahl eines Plans (Schnellerfassung, Verschieben) mit Farbpunkt des gewählten.
  import { colorCss } from '../lib/colors';
  import { L } from '../lib/labels.de';
  import type { PlanSummary } from '../lib/types';

  interface Props {
    plans: PlanSummary[];
    value: number | null;
    label?: string;
  }
  let { plans, value = $bindable(), label = L.quickAddPlan }: Props = $props();

  const current = $derived(plans.find((plan) => plan.id === value));
</script>

<span class="plan-select">
  <span class="dot" style:background={current ? colorCss(current.color) : 'transparent'}></span>
  <select
    bind:value
    disabled={plans.length === 0}
    aria-label={label}
    title={label}
  >
    {#each plans as plan (plan.id)}
      <option value={plan.id}>{plan.name}</option>
    {/each}
  </select>
</span>

<style>
  .plan-select { display: inline-flex; align-items: center; gap: 0.4rem; min-width: 0; }
  .dot { flex: none; width: 0.7rem; height: 0.7rem; border-radius: 50%; }
  select { min-width: 0; max-width: 12rem; text-overflow: ellipsis; }
</style>
