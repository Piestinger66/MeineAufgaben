<script lang="ts">
  // Links einer Aufgabe: öffnen, hinzufügen, ändern, entfernen. Das Ziel steht nie in einem
  // href: Geöffnet wird über den Server, der es vorher prüft.
  import { L } from '../lib/labels.de';
  import { LINK_TARGET_MAX, MAX_LINKS, TITLE_MAX } from '../lib/limits';
  import { linkKind, linkLabel, pickPasted } from '../lib/links';
  import type { LinkInput, TaskLink } from '../lib/types';

  interface Props {
    links: TaskLink[];
    onopen: (id: number) => void;
    /** id null = neuer Link. Liefert false, wenn das Speichern scheitert. */
    onsave: (id: number | null, input: LinkInput) => Promise<boolean>;
    ondelete: (id: number) => void;
  }
  let { links, onopen, onsave, ondelete }: Props = $props();

  const ICONS = { web: '🌐', onenote: '📓', mail: '✉', file: '📄' } as const;

  let editing: number | 'new' | null = $state(null);
  let target = $state('');
  let name = $state('');
  let saving = $state(false);
  const full = $derived(links.length >= MAX_LINKS);

  function edit(link: TaskLink | null) {
    editing = link?.id ?? 'new';
    target = link?.target ?? '';
    name = link?.name ?? '';
  }

  async function save(e: SubmitEvent) {
    e.preventDefault();
    if (!target.trim() || editing === null || saving) return;
    saving = true;
    // Bei Ablehnung (z. B. Tippfehler im Pfad) bleibt das Formular mit der Eingabe offen.
    const saved = await onsave(editing === 'new' ? null : editing, { target, name });
    saving = false;
    if (saved) editing = null;
  }

  function paste(e: ClipboardEvent) {
    const text = e.clipboardData?.getData('text/plain') ?? '';
    if (!/[\r\n]/.test(text)) return; // einzeilig: normal einfügen
    e.preventDefault();
    target = pickPasted(text);
  }

  function cancelOnEscape(e: KeyboardEvent) {
    if (e.key !== 'Escape') return;
    e.preventDefault(); // Esc schließt nur das Formular, nicht das Panel
    editing = null;
  }

  // Block statt Kurzform: Ein Attachment darf nur eine Aufräumfunktion oder nichts liefern.
  const focus = (node: HTMLInputElement) => {
    node.focus();
  };
</script>

{#snippet form()}
  <form onsubmit={save}>
    <input
      {@attach focus}
      bind:value={target}
      maxlength={LINK_TARGET_MAX}
      placeholder={L.linkTargetHint}
      aria-label={L.linkTarget}
      onpaste={paste}
      onkeydown={cancelOnEscape}
    />
    <input
      bind:value={name}
      maxlength={TITLE_MAX}
      placeholder={L.linkNameHint}
      aria-label={L.linkName}
      onkeydown={cancelOnEscape}
    />
    <div class="buttons">
      <button type="button" onclick={() => (editing = null)}>{L.cancel}</button>
      <button type="submit" disabled={saving || !target.trim()}>{L.save}</button>
    </div>
  </form>
{/snippet}

<section aria-labelledby="links-title">
  <h3 id="links-title">{L.links}</h3>
  {#if links.length}
    <ul>
      {#each links as link (link.id)}
        <li>
          {#if editing === link.id}
            {@render form()}
          {:else}
            <button class="open" title={link.target} onclick={() => onopen(link.id)}>
              <span class="icon" aria-hidden="true">{ICONS[linkKind(link.target)]}</span>
              <span class="label">{linkLabel(link)}</span>
            </button>
            <button
              class="tool"
              aria-label={L.editLink(linkLabel(link))}
              title={L.editLink(linkLabel(link))}
              onclick={() => edit(link)}>✎</button
            >
            <button
              class="tool"
              aria-label={L.deleteLink(linkLabel(link))}
              title={L.deleteLink(linkLabel(link))}
              onclick={() => ondelete(link.id)}>✕</button
            >
          {/if}
        </li>
      {/each}
    </ul>
  {/if}
  {#if editing === 'new'}
    {@render form()}
  {:else if full}
    <p class="muted">{L.linksFull(MAX_LINKS)}</p>
  {:else}
    <button onclick={() => edit(null)}>{L.addLink}</button>
  {/if}
</section>

<style>
  h3 { font-size: 0.95rem; margin: 0 0 0.4rem; }
  ul { list-style: none; margin: 0 0 0.5rem; padding: 0; display: flex; flex-direction: column; gap: 0.25rem; }
  li { display: flex; align-items: start; gap: 0.2rem; }
  .open {
    flex: 1;
    min-width: 0;
    display: flex;
    gap: 0.4rem;
    padding: 0.2rem 0.3rem;
    text-align: left;
    background: none;
    border-color: transparent;
    color: var(--accent);
  }
  .icon { flex: 0 0 1.3rem; text-align: center; }
  .open:hover .label { text-decoration: underline; }
  .label { min-width: 0; overflow-wrap: anywhere; }
  .tool { background: none; border-color: transparent; color: var(--muted); padding: 0.1rem 0.4rem; }
  form { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 0.4rem; }
  .buttons { display: flex; justify-content: flex-end; gap: 0.4rem; }
  p { margin: 0; }
</style>
