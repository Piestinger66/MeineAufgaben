<script lang="ts">
  // Seitenpanel für „Übersicht“ und „Kalender“: verbindet TaskPanel mit dem gemeinsamen Zustand.
  import type { OpenTasks } from '../lib/openTasks.svelte';
  import type { PlanSummary } from '../lib/types';
  import TaskPanel from './TaskPanel.svelte';

  let { store, plans }: { store: OpenTasks; plans: PlanSummary[] } = $props();

  const task = $derived(store.openTask);
  const plan = $derived(store.openPlan);
</script>

{#if task && plan}
  {#key `${task.id}-${store.panelKey}`}
    <TaskPanel
      {task}
      buckets={plan.buckets}
      labels={plan.labels}
      onchange={(changes) => task && store.change(task.id, changes)}
      onbucket={(bucketId) => task && store.moveToBucket(task, bucketId)}
      onchecklistadd={(text) => task && store.addChecklistItem(task.id, text)}
      onchecklistupdate={store.updateChecklistItem}
      onchecklistdelete={store.deleteChecklistItem}
      onlinkopen={store.openLink}
      onlinksave={async (linkId, input) => (task ? store.saveLink(task.id, linkId, input) : false)}
      onlinkdelete={store.deleteLink}
      ondelete={() => task && store.remove(task)}
      {plans}
      ontransfer={store.transfer}
      onclose={store.close}
    />
  {/key}
{/if}
