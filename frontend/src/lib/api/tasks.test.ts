import { afterEach, describe, expect, it, vi } from 'vitest';
import * as api from './tasks';

describe('API für Aufgaben', () => {
  afterEach(() => vi.unstubAllGlobals());

  it.each([
    ['listTasks', () => api.listTasks(3), 'GET', '/api/plans/3/tasks', undefined],
    ['createTask', () => api.createTask(5, 'A'), 'POST', '/api/buckets/5/tasks', { title: 'A' }],
    [
      'createTaskInPlan',
      () => api.createTaskInPlan(3, 'A', '2026-12-23'),
      'POST',
      '/api/plans/3/tasks',
      { title: 'A', due_date: '2026-12-23' },
    ],
    [
      'createTaskInPlan ohne Datum',
      () => api.createTaskInPlan(3, 'A', null),
      'POST',
      '/api/plans/3/tasks',
      { title: 'A', due_date: null },
    ],
    [
      'updateTask',
      () => api.updateTask(7, { due_date: null }),
      'PATCH',
      '/api/tasks/7',
      { due_date: null },
    ],
    [
      'updateTask mit Wiederholung',
      () =>
        api.updateTask(7, {
          recurrence: { unit: 'week', interval: 2, weekdays: [0, 3], until: '2027-03-31' },
        }),
      'PATCH',
      '/api/tasks/7',
      { recurrence: { unit: 'week', interval: 2, weekdays: [0, 3], until: '2027-03-31' } },
    ],
    [
      'updateTask: Wiederholung entfernen',
      () => api.updateTask(7, { recurrence: null }),
      'PATCH',
      '/api/tasks/7',
      { recurrence: null },
    ],
    [
      'moveTask',
      () => api.moveTask(7, { plan_id: 3, bucket_id: 5 }),
      'POST',
      '/api/tasks/7/move',
      { plan_id: 3, bucket_id: 5 },
    ],
    [
      'copyTask',
      () => api.copyTask(7, { plan_id: 3, bucket_id: null }),
      'POST',
      '/api/tasks/7/copy',
      { plan_id: 3, bucket_id: null },
    ],
    ['deleteTask', () => api.deleteTask(7), 'DELETE', '/api/tasks/7', undefined],
    [
      'deleteCompletedTasks',
      () => api.deleteCompletedTasks(3),
      'DELETE',
      '/api/plans/3/completed-tasks',
      undefined,
    ],
    [
      'orderBucket',
      () => api.orderBucket(5, [2, 1]),
      'PUT',
      '/api/buckets/5/task-order',
      { ids: [2, 1] },
    ],
    [
      'addChecklistItem',
      () => api.addChecklistItem(7, 'X'),
      'POST',
      '/api/tasks/7/checklist',
      { text: 'X' },
    ],
    [
      'updateChecklistItem',
      () => api.updateChecklistItem(9, { done: true }),
      'PATCH',
      '/api/checklist/9',
      { done: true },
    ],
    ['deleteChecklistItem', () => api.deleteChecklistItem(9), 'DELETE', '/api/checklist/9', undefined],
    [
      'addLink',
      () => api.addLink(7, { target: 'https://x.example', name: '' }),
      'POST',
      '/api/tasks/7/links',
      { target: 'https://x.example', name: '' },
    ],
    [
      'updateLink',
      () => api.updateLink(9, { target: 'C:\\a.pdf', name: 'A' }),
      'PATCH',
      '/api/links/9',
      { target: 'C:\\a.pdf', name: 'A' },
    ],
    ['deleteLink', () => api.deleteLink(9), 'DELETE', '/api/links/9', undefined],
    ['openLink', () => api.openLink(9), 'POST', '/api/links/9/open', undefined],
  ] as const)('%s', async (_name, call, method, url, body) => {
    const fetchMock = vi.fn().mockResolvedValue(new Response('{}', { status: 200 }));
    vi.stubGlobal('fetch', fetchMock);
    await call();
    const [calledUrl, init] = fetchMock.mock.calls[0];
    expect(calledUrl).toBe(url);
    expect(init.method).toBe(method);
    expect(init.body === undefined ? undefined : JSON.parse(init.body)).toEqual(body);
    expect(init.headers['X-MeineAufgaben']).toBe('1');
  });

  it('deleteTask überlebt das Entladen der Seite (keepalive)', async () => {
    // Beim Schließen/Neuladen wird ein wartendes Löschen noch abgeschickt – ohne keepalive
    // bricht der Browser die Anfrage mit der Seite ab.
    const fetchMock = vi.fn().mockResolvedValue(new Response(null, { status: 204 }));
    vi.stubGlobal('fetch', fetchMock);
    await api.deleteTask(7);
    expect(fetchMock.mock.calls[0][1].keepalive).toBe(true);
  });

  it('andere Anfragen ohne keepalive', async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response('{}', { status: 200 }));
    vi.stubGlobal('fetch', fetchMock);
    await api.updateTask(7, { title: 'X' });
    expect(fetchMock.mock.calls[0][1].keepalive).toBeUndefined();
  });
});
