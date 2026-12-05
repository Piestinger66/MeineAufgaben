// Anzeige von Sicherungen im Dialog „Sicherungen“.
import { L } from './labels.de';

/** Größe in KB (mindestens 1) bzw. ab 1 MB mit einer Nachkommastelle. */
export function formatSize(bytes: number): string {
  const kb = bytes / 1024;
  if (kb < 1024) return `${Math.max(1, Math.round(kb))} KB`;
  return `${(kb / 1024).toFixed(1).replace('.', ',')} MB`;
}

/** „2026-12-05T08:15:00“ → „05.12.2026, 08:15“. Der Server liefert lokale Zeit ohne Zone –
 *  daher Text zerlegen statt new Date() (das würde je nach Zone umrechnen). */
export function formatCreated(iso: string): string {
  const match = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})/.exec(iso);
  if (!match) return iso;
  const [, year, month, day, hour, minute] = match;
  return `${day}.${month}.${year}, ${hour}:${minute}`;
}

export function reasonLabel(reason: string | null): string {
  if (reason === null) return L.backupReasons.manual;
  return (L.backupReasons as Record<string, string>)[reason] ?? L.backupReasons.other;
}
