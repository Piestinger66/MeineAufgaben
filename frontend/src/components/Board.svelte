<script lang="ts">
  // Buckets als Spalten. Aufgaben folgen in Plan 3.
  import { L } from '../lib/labels.de';
  import { NAME_MAX } from '../lib/limits';
  import type { Bucket, PlanDetail } from '../lib/types';
  import InlineEdit from './InlineEdit.svelte';
  import Menu from './Menu.svelte';

  interface Props {
    plan: PlanDetail;
    onadd: (name: string) => void;
    onrename: (id: number, name: string) => void;
    onmove: (id: number, direction: -1 | 1) => void;
    ondelete: (bucket: Bucket) => void;
  }
  let { plan, onadd, onrename, onmove, ondelete }: Props = $props();

  let adding = $state(false);
  let renamingId = $state<number | null>(null);
</script>

<div class="board">
  {#each plan.buckets as bucket, index (bucket.id)}
    <section class="bucket" aria-label={bucket.name}>
      <header>
        {#if renamingId === bucket.id}
          <InlineEdit
            value={bucket.name}
            label={L.bucketName}
            maxlength={NAME_MAX}
            onsave={(name) => {
              renamingId = null;
              onrename(bucket.id, name);
            }}
            oncancel={() => (renamingId = null)}
          />
        {:else}
          <h2>{bucket.name}</h2>
          <Menu label={L.bucketMenu(bucket.name)} align="right" plain>
            {#snippet button()}<span aria-hidden="true">⋯</span>{/snippet}
            {#snippet children(close)}
              <button role="menuitem" onclick={() => { close(); renamingId = bucket.id; }}>
                {L.rename}
              </button>
              <button
                role="menuitem"
                disabled={index === 0}
                onclick={() => { close(); onmove(bucket.id, -1); }}
              >
                {L.moveLeft}
              </button>
              <button
                role="menuitem"
                disabled={index === plan.buckets.length - 1}
                onclick={() => { close(); onmove(bucket.id, 1); }}
              >
                {L.moveRight}
              </button>
              <hr />
              <button role="menuitem" class="danger" onclick={() => { close(); ondelete(bucket); }}>
                {L.deleteBucket}
              </button>
            {/snippet}
          </Menu>
        {/if}
      </header>
      <p class="muted empty">{L.noTasks}</p>
    </section>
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
    display: flex;
    align-items: flex-start;
    gap: 1rem;
    overflow-x: auto;
    padding-bottom: 1rem;
    min-height: 0;
  }
  .bucket, .add-bucket { flex: 0 0 17rem; }
  .bucket { background: var(--sidebar); border-radius: 8px; padding: 0.6rem; }
  header { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; }
  h2 { font-size: 1rem; margin: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .empty { font-size: 0.9rem; margin: 0.75rem 0 0.25rem; }
  .add { background: none; border-color: transparent; color: var(--accent); }
</style>
