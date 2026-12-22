// Einziger Zugang des Frontends zur HTTP-API.
import { L } from '../labels.de';

/** Pflicht-Header für alle Anfragen – ändernde Anfragen ohne ihn lehnt das Backend ab. */
export const APP_HEADERS = { 'X-MeineAufgaben': '1' } as const;

export class ApiError extends Error {
  readonly status: number;
  readonly code: string | null;

  constructor(status: number, code: string | null, message: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

/** Übersetzt eine Fehlerantwort des Backends in eine verständliche Meldung. */
export function errorFromResponse(status: number, body: unknown): ApiError {
  const detail = (body as { detail?: unknown } | null)?.detail;
  if (detail && typeof detail === 'object' && !Array.isArray(detail) && 'message' in detail) {
    const { code, message } = detail as { code?: string; message: string };
    return new ApiError(status, code ?? null, message);
  }
  if (Array.isArray(detail)) {
    // Pydantic-Validierungsfehler: eigene Meldungen tragen den Vorspann "Value error, ".
    const message = detail
      .map((item) => String((item as { msg?: unknown }).msg ?? '').replace(/^Value error, /, ''))
      .filter(Boolean)
      .join(' ');
    return new ApiError(status, 'validation', message || L.errors.status(status));
  }
  return new ApiError(status, null, L.errors.status(status));
}

type Method = 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE';

/** keepalive: Anfrage läuft weiter, auch wenn die Seite gerade entladen wird. */
export interface RequestOptions {
  keepalive?: boolean;
}

export async function request<T>(
  method: Method,
  path: string,
  body?: unknown,
  options: RequestOptions = {},
): Promise<T> {
  if (body === undefined) return send<T>(method, path, { ...APP_HEADERS }, undefined, options);
  return send<T>(
    method,
    path,
    { ...APP_HEADERS, 'Content-Type': 'application/json' },
    JSON.stringify(body),
    options,
  );
}

/** Roher Body (z. B. eine hochgeladene Datei) statt JSON. */
export function requestRaw<T>(method: Method, path: string, body: Blob, contentType: string) {
  return send<T>(method, path, { ...APP_HEADERS, 'Content-Type': contentType }, body);
}

/** Antwort als Datei statt JSON. */
export async function requestBlob(path: string): Promise<Blob> {
  return (await fetchOk('GET', path, { ...APP_HEADERS })).blob();
}

async function send<T>(
  method: Method,
  path: string,
  headers: Record<string, string>,
  body?: BodyInit,
  options: RequestOptions = {},
): Promise<T> {
  const response = await fetchOk(method, path, headers, body, options);
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

/** Wirft ApiError, wenn der Server nicht erreichbar ist oder einen Fehler meldet. */
async function fetchOk(
  method: Method,
  path: string,
  headers: Record<string, string>,
  body?: BodyInit,
  options: RequestOptions = {},
): Promise<Response> {
  let response: Response;
  try {
    response = await fetch(`/api${path}`, { method, headers, body, ...options });
  } catch {
    throw new ApiError(0, 'network', L.errors.network);
  }
  if (!response.ok) {
    throw errorFromResponse(response.status, await response.json().catch(() => null));
  }
  return response;
}

export interface AppInfo {
  version: string;
}

export const getInfo = (): Promise<AppInfo> => request('GET', '/info');
