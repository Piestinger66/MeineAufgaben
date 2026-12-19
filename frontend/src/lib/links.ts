// Anzeige von Links. Welche Ziele erlaubt sind, entscheidet allein das Backend
// (backend/meineaufgaben/domain/links.py).
import { L } from './labels.de';
import type { TaskLink } from './types';

export type LinkKind = 'web' | 'onenote' | 'mail' | 'file';

/** Adresse einer einzelnen Mail in Proton Mail – der Server öffnet sie in der Proton-App. */
const PROTON_MAIL = /^https:\/\/mail\.proton\.me\/u\/\d+\/[^/?#]+\/[\w-]{40,}/i;

export function linkKind(target: string): LinkKind {
  if (PROTON_MAIL.test(target)) return 'mail';
  if (/^https?:/i.test(target)) return 'web';
  if (/^onenote:/i.test(target)) return 'onenote';
  return /\.(eml|msg)$/i.test(target) ? 'mail' : 'file';
}

function decode(text: string): string {
  try {
    return decodeURIComponent(text);
  } catch {
    return text; // z. B. ein einzelnes %
  }
}

/** Eigener Name oder, wenn keiner vergeben ist, das Lesbare am Ziel. */
export function linkLabel(link: TaskLink): string {
  if (link.name) return link.name;
  const { target } = link;
  if (PROTON_MAIL.test(target)) return L.protonMailLink;
  switch (linkKind(target)) {
    case 'web':
      return target.replace(/^https?:\/\/(www\.)?/i, '').replace(/\/$/, '');
    case 'onenote': {
      // onenote:…/Abschnitt.one#Seitentitel&section-id=…
      const fragment = target.split('#')[1] ?? '';
      return decode(fragment.split('&')[0]) || L.oneNoteLink;
    }
    default:
      return target.split('\\').filter(Boolean).length > 1
        ? target.slice(target.lastIndexOf('\\') + 1)
        : target;
  }
}

/** OneNote kopiert oft zwei Zeilen: erst den Weblink, dann den onenote:-Link fürs Programm. */
export function pickPasted(text: string): string {
  const lines = text
    .split(/[\r\n]+/)
    .map((line) => line.trim())
    .filter(Boolean);
  return lines.find((line) => /^onenote:/i.test(line)) ?? lines[0] ?? '';
}
