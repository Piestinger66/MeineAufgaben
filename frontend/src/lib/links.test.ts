import { describe, expect, it } from 'vitest';
import { linkKind, linkLabel, pickPasted } from './links';

const PROTON = `https://mail.proton.me/u/3/inbox/${'Ab-_'.repeat(21)}Ab==`;

const link = (target: string, name = '') => ({ id: 1, name, target });

describe('linkKind', () => {
  it.each([
    ['https://example.org', 'web'],
    ['HTTP://example.org', 'web'],
    ['onenote:https://d.docs.live.net/1/a.one', 'onenote'],
    ['C:\\Mails\\a.eml', 'mail'],
    ['C:\\Mails\\a.MSG', 'mail'],
    [PROTON, 'mail'],
    ['https://mail.proton.me/u/3/inbox', 'web'],
    ['C:\\Ablage\\Plan.pdf', 'file'],
    ['C:\\Ablage', 'file'],
  ] as const)('%s → %s', (target, kind) => {
    expect(linkKind(target)).toBe(kind);
  });
});

describe('linkLabel', () => {
  it.each([
    ['eigener Name', link('https://example.org', 'Angebot'), 'Angebot'],
    ['Webadresse ohne https und www', link('https://www.example.org/a/'), 'example.org/a'],
    ['Mail in Proton statt langer Kennung', link(PROTON), 'E-Mail in Proton'],
    ['Dateiname', link('C:\\Mails\\Angebot Maler.eml'), 'Angebot Maler.eml'],
    ['Laufwerk', link('Z:\\'), 'Z:\\'],
    [
      'Seitentitel aus OneNote',
      link('onenote:https://d.docs.live.net/1/Haus.one#Neues%20Dach&section-id={1}&end'),
      'Neues Dach',
    ],
    ['OneNote ohne Titel', link('onenote:https://d.docs.live.net/1/Haus.one'), 'OneNote-Notiz'],
    ['kaputte Kodierung', link('onenote:https://x.example/a.one#100%&end'), '100%'],
  ])('%s', (_name, value, expected) => {
    expect(linkLabel(value)).toBe(expected);
  });
});

describe('pickPasted', () => {
  it('nimmt bei OneNote (Weblink und onenote: in zwei Zeilen) den onenote-Link', () => {
    expect(pickPasted('https://onedrive.live.com/x\r\nonenote:https://d.docs.live.net/a.one\r\n')).toBe(
      'onenote:https://d.docs.live.net/a.one',
    );
  });
  it('nimmt sonst die erste Zeile mit Inhalt', () => {
    expect(pickPasted('\n "C:\\a.eml" \n"C:\\b.eml"')).toBe('"C:\\a.eml"');
    expect(pickPasted('')).toBe('');
  });
});
