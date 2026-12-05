import { afterEach, describe, expect, it, vi } from 'vitest';
import * as api from './plans';

function mockFetch(body: unknown = {}, status = 200) {
  const fetchMock = vi
    .fn()
    .mockResolvedValue(
      status === 204 ? new Response(null, { status }) : new Response(JSON.stringify(body), { status }),
    );
  vi.stubGlobal('fetch', fetchMock);
  return fetchMock;
}

describe('API für Pläne', () => {
  afterEach(() => vi.unstubAllGlobals());

  it.each([
    ['listPlans', () => api.listPlans(), 'GET', '/api/plans', undefined],
    ['getPlan', () => api.getPlan(3), 'GET', '/api/plans/3', undefined],
    ['createPlan', () => api.createPlan({ name: 'A' }), 'POST', '/api/plans', { name: 'A' }],
    [
      'updatePlan',
      () => api.updatePlan(3, { archived: true }),
      'PATCH',
      '/api/plans/3',
      { archived: true },
    ],
    ['createBucket', () => api.createBucket(3, 'B'), 'POST', '/api/plans/3/buckets', { name: 'B' }],
    ['renameBucket', () => api.renameBucket(5, 'C'), 'PATCH', '/api/buckets/5', { name: 'C' }],
    [
      'reorderBuckets',
      () => api.reorderBuckets(3, [2, 1]),
      'PUT',
      '/api/plans/3/bucket-order',
      { ids: [2, 1] },
    ],
    [
      'createLabel',
      () => api.createLabel(3, 'Steuer', 'rot'),
      'POST',
      '/api/plans/3/labels',
      { name: 'Steuer', color: 'rot' },
    ],
    ['updateLabel', () => api.updateLabel(4, { color: 'gelb' }), 'PATCH', '/api/labels/4', { color: 'gelb' }],
    ['getCurrentPlan', () => api.getCurrentPlan(), 'GET', '/api/settings/current-plan', undefined],
    [
      'setCurrentPlan',
      () => api.setCurrentPlan(3),
      'PUT',
      '/api/settings/current-plan',
      { plan_id: 3 },
    ],
  ])('%s', async (_name, call, method, url, body) => {
    const fetchMock = mockFetch();
    await call();
    const [calledUrl, init] = fetchMock.mock.calls[0];
    expect(calledUrl).toBe(url);
    expect(init.method).toBe(method);
    expect(init.body).toBe(body === undefined ? undefined : JSON.stringify(body));
  });

  it.each([
    ['deletePlan', () => api.deletePlan(3), '/api/plans/3'],
    ['deleteBucket', () => api.deleteBucket(5), '/api/buckets/5'],
    ['deleteLabel', () => api.deleteLabel(4), '/api/labels/4'],
  ])('%s', async (_name, call, url) => {
    const fetchMock = mockFetch(null, 204);
    expect(await call()).toBeUndefined();
    expect(fetchMock.mock.calls[0][0]).toBe(url);
    expect(fetchMock.mock.calls[0][1].method).toBe('DELETE');
  });
});
