import { afterEach, describe, expect, it, vi } from 'vitest';
import { L } from '../labels.de';
import { ApiError, errorFromResponse, request, requestBlob } from './client';

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });

describe('requestBlob', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('liefert die Datei', async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response('BEGIN:VCALENDAR'));
    vi.stubGlobal('fetch', fetchMock);
    expect(await (await requestBlob('/datei')).text()).toBe('BEGIN:VCALENDAR');
    expect(fetchMock.mock.calls[0][0]).toBe('/api/datei');
    expect(fetchMock.mock.calls[0][1].headers).toEqual({ 'X-MeineAufgaben': '1' });
  });

  it('meldet Fehler des Backends statt sie als Datei zu liefern', async () => {
    const body = { detail: { code: 'nothing_to_export', message: 'Nichts fällig.' } };
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(json(body, 422)));
    await expect(requestBlob('/datei')).rejects.toMatchObject({
      code: 'nothing_to_export',
      message: 'Nichts fällig.',
    });
  });
});

describe('request', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('schickt bei jeder Anfrage den Pflicht-Header', async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(null, { status: 204 }));
    vi.stubGlobal('fetch', fetchMock);
    await request('DELETE', '/plans/3');
    expect(fetchMock.mock.calls[0][0]).toBe('/api/plans/3');
    expect(fetchMock.mock.calls[0][1].headers).toEqual({ 'X-MeineAufgaben': '1' });
  });

  it('schickt JSON mit passendem Content-Type', async () => {
    const fetchMock = vi.fn().mockResolvedValue(json({ id: 1 }, 201));
    vi.stubGlobal('fetch', fetchMock);
    const result = await request<{ id: number }>('POST', '/plans', { name: 'Haushalt' });
    expect(result).toEqual({ id: 1 });
    const init = fetchMock.mock.calls[0][1];
    expect(init.headers).toEqual({ 'X-MeineAufgaben': '1', 'Content-Type': 'application/json' });
    expect(init.body).toBe('{"name":"Haushalt"}');
  });

  it('liefert bei 204 undefined', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(null, { status: 204 })));
    expect(await request('DELETE', '/plans/3')).toBeUndefined();
  });

  it('meldet Fehler des Backends', async () => {
    const body = { detail: { code: 'no_session', message: 'Keine gültige Sitzung.' } };
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(json(body, 401)));
    await expect(request('GET', '/info')).rejects.toMatchObject({
      status: 401,
      code: 'no_session',
      message: 'Keine gültige Sitzung.',
    });
  });

  it('meldet fehlende Verbindung verständlich', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')));
    await expect(request('GET', '/info')).rejects.toMatchObject({
      status: 0,
      code: 'network',
      message: L.errors.network,
    });
  });
});

describe('errorFromResponse', () => {
  it('fasst Pydantic-Validierungsfehler zusammen', () => {
    const error = errorFromResponse(422, {
      detail: [{ msg: 'Value error, Name fehlt' }, { msg: 'Farbe unbekannt' }],
    });
    expect(error).toBeInstanceOf(ApiError);
    expect(error.message).toBe('Name fehlt Farbe unbekannt');
  });

  it('hat eine Meldung, auch wenn die Antwort kein JSON ist', () => {
    expect(errorFromResponse(500, null).message).toBe(L.errors.status(500));
  });
});
