import { beforeEach, describe, expect, it, vi } from 'vitest';
import { ApiError } from './api/client';
import * as myTasksApi from './api/myTasks';
import * as plansApi from './api/plans';
import * as settingsApi from './api/settings';
import * as taskApi from './api/tasks';
import { OpenTasks } from './openTasks.svelte';
import { PendingDelete } from './pendingDelete.svelte';
import type { Task, TaskUpdateResult } from './types';

vi.mock('./api/myTasks');
vi.mock('./api/plans');
vi.mock('./api/settings');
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
  const refreshPlans = vi.fn();
  const announceTransfer = vi.fn();
  let errors: unknown[];
  let store: OpenTasks;

  beforeEach(async () => {
    vi.resetAllMocks();
    errors = [];
    store = new OpenTasks({
      deletion: new PendingDelete(5000),
      attempt: (action) => action().catch((e) => void errors.push(e)),
      notify,
      refreshPlans,
      announceTransfer,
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

  describe('Schnellerfassung', () => {
    it('legt an, fügt ein, merkt den Plan und zeigt die Aufgabe trotz Suche', async () => {
      vi.mocked(taskApi.createTaskInPlan).mockResolvedValue(
        task({ id: 7, title: 'Zahnarzt', plan_id: 3, due_date: null }),
      );
      store.query = 'Müll';
      expect(await store.create(3, 'Zahnarzt', null)).toBe(true);
      expect(taskApi.createTaskInPlan).toHaveBeenCalledExactlyOnceWith(3, 'Zahnarzt', null);
      expect(store.visible.map((t) => t.id)).toEqual([2, 7]);
      expect(store.fresh).toBe(7);
      expect(store.preferredPlanId).toBe(3);
    });

    it('zeigt die Aufgabe nur einmal, wenn ein Neuladen sie schon gebracht hat', async () => {
      vi.mocked(taskApi.createTaskInPlan).mockResolvedValue(task({ id: 2, title: 'Müll' }));
      await store.create(1, 'Müll', null);
      expect(store.tasks.map((t) => t.id)).toEqual([1, 2]);
    });

    it('lässt bei Fehler alles, wie es war', async () => {
      vi.mocked(taskApi.createTaskInPlan).mockRejectedValue(new Error('voll'));
      expect(await store.create(3, 'Zahnarzt', null)).toBe(false);
      expect(store.tasks).toHaveLength(2);
      expect(errors).toHaveLength(1);
      expect(refreshPlans).not.toHaveBeenCalled();
    });

    it.each([
      ['gelöscht', new ApiError(404, 'not_found', 'weg')],
      ['archiviert', new ApiError(422, 'plan_archived', 'archiviert')],
    ])('lädt Pläne und Vorauswahl neu, wenn der Plan %s ist', async (_name, error) => {
      vi.mocked(taskApi.createTaskInPlan).mockRejectedValue(error);
      vi.mocked(settingsApi.getQuickAddPlan).mockResolvedValue({ plan_id: 5 });
      expect(await store.create(3, 'Zahnarzt', null)).toBe(false);
      expect(refreshPlans).toHaveBeenCalledOnce();
      expect(store.preferredPlanId).toBe(5);
      expect(errors).toEqual([error]);
    });

    it('lädt die Vorauswahl', async () => {
      vi.mocked(settingsApi.getQuickAddPlan).mockResolvedValue({ plan_id: 5 });
      await store.loadPreferred();
      expect(store.preferredPlanId).toBe(5);
    });
  });

  describe('Verschieben und Kopieren', () => {
    const detail = (id: number) => ({
      id, name: `Plan ${id}`, color: 'blau' as const, archived: false, buckets: [], labels: [],
    });
    const target = { plan_id: 3, bucket_id: null };

    beforeEach(async () => {
      refreshPlans.mockResolvedValue(undefined);
      vi.mocked(plansApi.getPlan).mockImplementation(async (id) => detail(id));
      await store.open(store.tasks[0]);
    });

    it('Verschieben: Aufgabe wechselt den Plan, das Panel schließt', async () => {
      const moved = task({ plan_id: 3 });
      vi.mocked(taskApi.moveTask).mockResolvedValue(moved);
      await store.transfer('move', target);
      expect(taskApi.moveTask).toHaveBeenCalledExactlyOnceWith(1, target);
      expect(store.tasks.map((t) => [t.id, t.plan_id])).toEqual([[1, 3], [2, 1]]);
      expect(store.openTaskId).toBeNull();
      expect(announceTransfer).toHaveBeenCalledExactlyOnceWith('move', moved);
    });

    it('Kopieren: Kopie erscheint trotz Suche, das Original bleibt offen', async () => {
      vi.mocked(taskApi.copyTask).mockResolvedValue(task({ id: 7, plan_id: 3 }));
      store.query = 'Müll';
      await store.transfer('copy', target);
      expect(store.visible.map((t) => t.id)).toEqual([2, 7]);
      expect(store.openTaskId).toBe(1);
      expect(store.fresh).toBe(7);
    });

    it('Kopieren im eigenen Plan lässt das Panel stehen', async () => {
      vi.mocked(taskApi.copyTask).mockResolvedValue(task({ id: 7 }));
      await store.transfer('copy', { plan_id: 1, bucket_id: null });
      expect(store.openPlan?.id).toBe(1);
    });

    it('lädt den Zielplan danach frisch (neue Bezeichnungen, neuer Bucket)', async () => {
      vi.mocked(taskApi.moveTask).mockResolvedValue(task({ plan_id: 3 }));
      await store.transfer('move', target);
      await store.open(store.tasks[0]);
      vi.mocked(taskApi.copyTask).mockResolvedValue(task({ id: 7, plan_id: 1 }));
      vi.mocked(plansApi.getPlan).mockClear();
      await store.transfer('copy', { plan_id: 1, bucket_id: null });
      await store.open(store.tasks[1]);
      expect(plansApi.getPlan).toHaveBeenCalledExactlyOnceWith(1);
    });

    it('Fehler: alles bleibt, der Dialog bekommt ihn', async () => {
      const error = new ApiError(422, 'too_many_tasks', 'voll');
      vi.mocked(taskApi.moveTask).mockRejectedValue(error);
      await expect(store.transfer('move', target)).rejects.toBe(error);
      expect(store.tasks[0].plan_id).toBe(1);
      expect(store.openTaskId).toBe(1);
      expect([errors, announceTransfer.mock.calls]).toEqual([[], []]);
    });
  });
});
