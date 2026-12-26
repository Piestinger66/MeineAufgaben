<script lang="ts">
  // Druckansicht: nur auf dem Papier sichtbar. Sie muss direkt unter #app stehen, die Regeln zum
  // Ein- und Ausblenden stehen in app.css.
  import { L } from '../lib/labels.de';
  import type { PrintDocument } from '../lib/print';
  import { dueState, formatDate } from '../lib/tasks';

  interface Props {
    doc: PrintDocument;
    today: string;
    /** Notizen und Checklisten */
    details: boolean;
  }
  let { doc, today, details }: Props = $props();
  const columns = $derived(doc.placeLabel === null ? 5 : 6);
</script>

<div class="print-sheet">
  <header>
    <h1>{doc.title}</h1>
    <span>{L.printDate(formatDate(today))}</span>
  </header>
  {#if doc.filtered}<p>{L.printFiltered(doc.filtered.shown, doc.filtered.total)}</p>{/if}

  {#each doc.sections as section, index (index)}
    {#if section.title !== null}
      <h2>{L.groupWithCount(section.title, section.rows.length)}</h2>
    {/if}
    <table>
      <colgroup>
        <col class="box" /><col />
        {#if doc.placeLabel !== null}<col class="place" />{/if}
        <col class="priority" /><col class="due" /><col class="labels" />
      </colgroup>
      {#if section.title === null}
        <!-- wiederholt der Browser auf jeder Seite -->
        <thead>
          <tr>
            <th></th>
            <th>{L.columns.title}</th>
            {#if doc.placeLabel !== null}<th>{doc.placeLabel}</th>{/if}
            <th>{L.columns.priority}</th>
            <th>{L.columns.due_date}</th>
            <th>{L.columns.labels}</th>
          </tr>
        </thead>
      {/if}
      <tbody>
        {#each section.rows as { task, place, labels } (task.id)}
          {const more = $derived(details && (task.notes.trim() !== '' || task.checklist_items.length > 0))}
          <tr class={['task', { more }]}>
            <td>{task.progress === 'completed' ? '☑' : '☐'}</td>
            <td>{task.title}</td>
            {#if doc.placeLabel !== null}<td>{place}</td>{/if}
            <td>{L.priorityLabels[task.priority]}</td>
            <td class={{ overdue: dueState(task, today) === 'overdue' }}>
              {task.due_date ? formatDate(task.due_date) : ''}
            </td>
            <td>{labels}</td>
          </tr>
          {#if more}
            <tr class="details">
              <td></td>
              <td colspan={columns - 1}>
                {#if task.notes.trim() !== ''}<div class="notes">{task.notes}</div>{/if}
                {#each task.checklist_items as item (item.id)}
                  <div class="item"><span>{item.done ? '☑' : '☐'}</span><span>{item.text}</span></div>
                {/each}
              </td>
            </tr>
          {/if}
        {/each}
      </tbody>
    </table>
  {/each}
</div>

<style>
  .print-sheet { font-size: 10pt; line-height: 1.35; }
  header { display: flex; justify-content: space-between; align-items: baseline; gap: 1rem; }
  h1 { font-size: 16pt; margin: 0; min-width: 0; overflow-wrap: anywhere; }
  header span { flex: none; }
  p { margin: 0.2rem 0 0; }
  h2 { font-size: 11pt; margin: 1rem 0 0.2rem; break-after: avoid; overflow-wrap: anywhere; }
  /* Feste Spalten: So stehen sie in allen Abschnitten untereinander. */
  table { width: 100%; table-layout: fixed; border-collapse: collapse; }
  header + table, p + table { margin-top: 0.8rem; }
  .box { width: 6mm; }
  .place { width: 32mm; }
  .priority { width: 20mm; }
  .due { width: 23mm; }
  .labels { width: 34mm; }
  th, td { text-align: left; vertical-align: top; padding: 1mm 2mm 1mm 0; overflow-wrap: anywhere; }
  th { border-bottom: 1.5px solid var(--text); }
  .task td { border-top: 1px solid var(--border); }
  .task { break-inside: avoid; }
  .task.more { break-after: avoid; } /* Notizen nicht vom Titel trennen */
  .overdue { font-weight: 700; }
  .details td { padding-top: 0; padding-bottom: 2mm; }
  .notes { white-space: pre-wrap; }
  .item { display: flex; gap: 1.5mm; break-inside: avoid; }
</style>
