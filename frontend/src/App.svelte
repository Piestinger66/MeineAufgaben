<script lang="ts">
  import { onMount } from 'svelte';
  import { ApiError, getInfo } from './lib/api/client';
  import { L } from './lib/labels.de';

  let version = $state<string | null>(null);
  let error = $state<string | null>(null);

  onMount(async () => {
    try {
      version = (await getInfo()).version;
    } catch (e) {
      error = e instanceof ApiError ? e.message : L.errors.unknown;
    }
  });
</script>

<div class="layout">
  <aside class="sidebar">
    <h1>{L.appName}</h1>
    <h2>{L.plans}</h2>
    <p class="muted">{L.noPlans}</p>
    <footer class="muted">{#if version}{L.version(version)}{/if}</footer>
  </aside>
  <main>
    {#if error}<p class="error" role="alert">{error}</p>{/if}
  </main>
</div>

<style>
  .layout { display: grid; grid-template-columns: 240px 1fr; height: 100%; }
  .sidebar {
    display: flex;
    flex-direction: column;
    gap: 0.5rem;
    padding: 1rem;
    background: var(--sidebar);
    border-right: 1px solid var(--border);
  }
  h1 { font-size: 1.2rem; margin: 0 0 1rem; }
  h2 { font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.05em; margin: 0; }
  footer { margin-top: auto; font-size: 0.8rem; }
  main { padding: 1rem; overflow: auto; }
</style>
