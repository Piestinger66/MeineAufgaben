import { afterEach, describe, expect, it, vi } from 'vitest';
import * as api from './backups';

function mockFetch(body: unknown = {}, status = 200) {
  const fetchMock = vi
    .fn()
    .mockResolvedValue(
      status === 204 ? new Response(null, { status }) : new Response(JSON.stringify(body), { status }),
    );
  vi.stubGlobal('fetch', fetchMock);
  return fetchMock;
}

const NAME = 'aufgaben-20261205-120000-start.zip';

describe('API für Sicherungen', () => {
  afterEach(() => vi.unstubAllGlobals());

  it.each([
    ['listBackups', () => api.listBackups(), 'GET', '/api/backups'],
    ['createBackup', () => api.createBackup(), 'POST', '/api/backups'],
    ['deleteBackup', () => api.deleteBackup(NAME), 'DELETE', `/api/backups/${NAME}`],
    ['restoreBackup', () => api.restoreBackup(NAME), 'POST', `/api/backups/${NAME}/restore`],
  ])('%s', async (_name, call, method, url) => {
    const fetchMock = mockFetch({}, method === 'DELETE' ? 204 : 200);
    await call();
    expect(fetchMock.mock.calls[0][0]).toBe(url);
    expect(fetchMock.mock.calls[0][1].method).toBe(method);
    expect(fetchMock.mock.calls[0][1].headers).toEqual({ 'X-MeineAufgaben': '1' });
  });

  it('kodiert den Namen in der Adresse', async () => {
    const fetchMock = mockFetch({}, 204);
    await api.deleteBackup('a/b?c');
    expect(fetchMock.mock.calls[0][0]).toBe('/api/backups/a%2Fb%3Fc');
  });

  it('lädt eine Datei als rohen Body hoch', async () => {
    const fetchMock = mockFetch({ safety_backup: NAME });
    const file = new Blob(['PK'], { type: 'application/x-zip-compressed' });
    const result = await api.restoreFromFile(file);
    expect(result).toEqual({ safety_backup: NAME });
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe('/api/backups/restore');
    expect(init.method).toBe('POST');
    expect(init.body).toBe(file);
    expect(init.headers).toEqual({ 'X-MeineAufgaben': '1', 'Content-Type': 'application/zip' });
  });

  it('meldet Fehler beim Hochladen', async () => {
    const body = { detail: { code: 'invalid_backup', message: 'Keine Sicherung.' } };
    mockFetch(body, 422);
    await expect(api.restoreFromFile(new Blob(['x']))).rejects.toMatchObject({
      status: 422,
      code: 'invalid_backup',
      message: 'Keine Sicherung.',
    });
  });
});
