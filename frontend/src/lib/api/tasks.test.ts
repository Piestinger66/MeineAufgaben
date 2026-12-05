import { afterEach, describe, expect, it, vi } from 'vitest';
import * as api from './tasks';

describe('API für Aufgaben', () => {
  afterEach(() => vi.unstubAllGlobals());

  it.each([
    ['listTasks', () => api.listTasks(3), 'GET', '/api/plans/3/tasks', undefined],
    ['createTask', () => api.createTask(5, 'A'), 'POST', '/api/buckets/5/tasks', { title: 'A' }],
    [
      'updateTask',
      () => api.updateTask(7, { due_date: null }),
      'PATCH',
      '/api/tasks/7',
      { due_date: null },
    ],
    ['deleteTask', () => api.deleteTask(7), 'DELETE', '/api/tasks/7', undefined],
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
});
