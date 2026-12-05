import { describe, expect, it } from 'vitest';
import { formatCreated, formatSize, reasonLabel } from './backups';

describe('formatSize', () => {
  it.each([
    [0, '1 KB'],
    [512, '1 KB'],
    [18342, '18 KB'],
    [1023 * 1024, '1023 KB'],
    [2_500_000, '2,4 MB'],
  ])('%d Bytes → %s', (bytes, text) => {
    expect(formatSize(bytes)).toBe(text);
  });
});

describe('formatCreated', () => {
  it('zeigt Datum und Uhrzeit ohne Zeitzonen-Umrechnung', () => {
    expect(formatCreated('2026-12-05T08:15:00')).toBe('05.12.2026, 08:15');
  });

  it('lässt Unerwartetes unverändert', () => {
    expect(formatCreated('gestern')).toBe('gestern');
  });
});

describe('reasonLabel', () => {
  it.each([
    [null, 'Von Hand'],
    ['start', 'Beim Start'],
    ['vor-update', 'Vor Update'],
    ['vor-wiederherstellen', 'Vor Wiederherstellen'],
    ['vor-beispiel', 'Vor Beispielplan'],
    ['unbekannt', 'Automatisch'],
  ])('%s → %s', (reason, text) => {
    expect(reasonLabel(reason)).toBe(text);
  });
});
