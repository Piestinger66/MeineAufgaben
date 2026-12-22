<script lang="ts">
  // Auswahl des Plans für die Schnellerfassung; der Farbpunkt zeigt die gewählte Planfarbe.
  import { colorCss } from '../lib/colors';
  import { L } from '../lib/labels.de';
  import type { PlanSummary } from '../lib/types';

  interface Props {
    plans: PlanSummary[];
    value: number | null;
  }
  let { plans, value = $bindable() }: Props = $props();

  const current = $derived(plans.find((plan) => plan.id === value));
</script>

<span class="plan-select">
  <span class="dot" style:background={current ? colorCss(current.color) : 'transparent'}></span>
  <select
    bind:value
    disabled={plans.length === 0}
    aria-label={L.quickAddPlan}
    title={L.quickAddPlan}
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
