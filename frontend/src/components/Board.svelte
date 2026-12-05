<script lang="ts">
  // Buckets als Spalten mit ihren Aufgaben; ganz rechts „Bucket hinzufügen“.
  import { L } from '../lib/labels.de';
  import { NAME_MAX } from '../lib/limits';
  import type { Bucket, PlanDetail, Task } from '../lib/types';
  import BucketColumn from './BucketColumn.svelte';
  import InlineEdit from './InlineEdit.svelte';

  interface Props {
    plan: PlanDetail;
    tasks: Task[];
    today: string;
    filtered: boolean;
    addRequest: number;
    onadd: (name: string) => void;
    onrename: (id: number, name: string) => void;
    onmove: (id: number, direction: -1 | 1) => void;
    ondelete: (bucket: Bucket) => void;
    onaddtask: (bucketId: number, title: string) => void;
    onreorder: (bucketId: number, ids: number[]) => void;
    ontoggle: (task: Task) => void;
    onopen: (task: Task) => void;
  }
  let {
    plan, tasks, today, filtered, addRequest, onadd, onrename, onmove, ondelete, onaddtask, onreorder, ontoggle, onopen,
  }: Props = $props();

  let adding = $state(false);
</script>

<div class="board">
  {#each plan.buckets as bucket, index (bucket.id)}
    <BucketColumn
      {bucket}
      first={index === 0}
      last={index === plan.buckets.length - 1}
      {tasks}
      labels={plan.labels}
      {today}
      {filtered}
      {addRequest}
      onrename={(name) => onrename(bucket.id, name)}
      onmove={(direction) => onmove(bucket.id, direction)}
      ondelete={() => ondelete(bucket)}
      onaddtask={(title) => onaddtask(bucket.id, title)}
      onreorder={(ids) => onreorder(bucket.id, ids)}
      {ontoggle}
      {onopen}
    />
  {/each}

  <div class="add-bucket">
    {#if adding}
      <InlineEdit
        label={L.bucketName}
        maxlength={NAME_MAX}
        onsave={(name) => {
          adding = false;
          onadd(name);
        }}
        oncancel={() => (adding = false)}
      />
    {:else}
      <button class="add" onclick={() => (adding = true)}>+ {L.addBucket}</button>
    {/if}
  </div>
</div>

<style>
  .board {
    /* Bezugsrahmen für absolut positionierte .sr-only-Texte der Karten – sonst ragen sie
       aus dem Scrollbereich und die ganze Seite scrollt waagrecht. */
    position: relative;
    flex: 1;
    min-width: 0;
    display: flex;
    align-items: flex-start;
    gap: 1rem;
    overflow: auto;
    padding-bottom: 1rem;
  }
  .add-bucket { flex: 0 0 17rem; }
  .add { background: none; border-color: transparent; color: var(--accent); }
</style>
