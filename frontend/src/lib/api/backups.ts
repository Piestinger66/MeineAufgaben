// API für Sicherungen: auflisten, anlegen, löschen, wiederherstellen (auch aus Datei).
import type { BackupInfo, BackupList, RestoreResult } from '../types';
import { request, requestRaw } from './client';

const path = (name: string) => `/backups/${encodeURIComponent(name)}`;

export const listBackups = (): Promise<BackupList> => request('GET', '/backups');
export const createBackup = (): Promise<BackupInfo> => request('POST', '/backups');
export const deleteBackup = (name: string): Promise<void> => request('DELETE', path(name));
export const restoreBackup = (name: string): Promise<RestoreResult> =>
  request('POST', `${path(name)}/restore`);
/** Sicherung von außerhalb: die Datei geht als roher Body (kein Multipart) an den Server. */
export const restoreFromFile = (file: Blob): Promise<RestoreResult> =>
  requestRaw('POST', '/backups/restore', file, 'application/zip');
