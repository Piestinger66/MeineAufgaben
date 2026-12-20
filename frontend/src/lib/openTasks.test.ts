import { beforeEach, describe, expect, it, vi } from 'vitest';
import * as myTasksApi from './api/myTasks';
import * as taskApi from './api/tasks';
import { OpenTasks } from './openTasks.svelte';
import { PendingDelete } from './pendingDelete.svelte';
import type { Task, TaskUpdateResult } from './types';

vi.mock('./api/myTasks');
vi.mock('./api/plans');
vi.mock('./api/tasks');

function task(fields: Partial<Task> = {}): Task {
  return {
    id: 1, uid: 'u', plan_id: 1, bucket_id: 1, title: 'Aufgabe', notes: '',
    progress: 'not_started', priority: 'medium', start_date: null, due_date: '2026-12-20',
    sort_order: 0, completed_at: null, label_ids: [], checklist_items: [], links: [], recurrence: null,
    ...fields,
  };
}
const answer = (fields: Partial<TaskUpdateResult> = {}): TaskUpdateResult => ({
  ...task(fields),
  next_task: null, removed_task_id: null, series_ended: false, next_task_skipped: false,
  ...fields,
});

describe('OpenTasks', () => {
  const notify = vi.fn();
  let errors: unknown[];
  let store: OpenTasks;

  beforeEach(async () => {
    vi.resetAllMocks();
    errors = [];
    store = new OpenTasks({
      deletion: new PendingDelete(5000),
      attempt: (action) => action().catch((e) => void errors.push(e)),
      notify,
    });
    vi.mocked(myTasksApi.listMyTasks).mockResolvedValue([task(), task({ id: 2, title: 'Müll' })]);
    await store.reload();
  });

  it('verschiebt sofort und speichert dann', async () => {
    vi.mocked(taskApi.updateTask).mockResolvedValue(answer({ due_date: '2026-12-24' }));
    const saving = store.moveToDay(1, '2026-12-24');
    expect(store.openTask).toBeNull();
    expect(store.tasks[0].due_date).toBe('2026-12-24');
    await saving;
    expect(taskApi.updateTask).toHaveBeenCalledExactlyOnceWith(1, { due_date: '2026-12-24' });
  });

  it('fragt den Server nicht, wenn die Aufgabe auf ihrem Tag bleibt', async () => {
    await store.moveToDay(1, '2026-12-20');
    await store.moveToDay(99, '2026-12-24');
    expect(taskApi.updateTask).not.toHaveBeenCalled();
  });

  it('springt zurück, wenn der Server das Verschieben ablehnt', async () => {
    vi.mocked(taskApi.updateTask).mockRejectedValue(new Error('nein'));
    await store.moveToDay(1, '2026-12-24');
    expect(store.tasks[0].due_date).toBe('2026-12-20');
    expect([errors.length, store.panelKey]).toEqual([1, 1]);
  });

  it('Abhaken: bleibt stehen, Nachfolgerin kommt dazu, Meldung erscheint', async () => {
    vi.mocked(taskApi.updateTask).mockResolvedValue(
      answer({ progress: 'completed', next_task: task({ id: 3, due_date: '2026-12-27' }) }),
    );
    await store.toggle(store.tasks[0]);
    expect(store.keep).toEqual([1]);
    expect(store.tasks.map((t) => t.id)).toEqual([1, 2, 3]);
    expect(notify).toHaveBeenCalledOnce();
  });

  it('visible: Suche und gerade gelöschte Aufgabe', () => {
    store.query = 'müll';
    expect(store.visible.map((t) => t.id)).toEqual([2]);
    store.query = '';
    vi.useFakeTimers();
    store.remove(store.tasks[0]);
    expect(store.visible.map((t) => t.id)).toEqual([2]);
    vi.useRealTimers();
  });
});
