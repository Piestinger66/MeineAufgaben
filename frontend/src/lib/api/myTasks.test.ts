import { afterEach, describe, expect, it, vi } from 'vitest';
import { listMyTasks } from './myTasks';

describe('API für Meine Aufgaben', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('listMyTasks', async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response('[]', { status: 200 }));
    vi.stubGlobal('fetch', fetchMock);
    expect(await listMyTasks()).toEqual([]);
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe('/api/my-tasks');
    expect(init.method).toBe('GET');
  });
});
