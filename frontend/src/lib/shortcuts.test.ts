import { describe, expect, it } from 'vitest';
import { shortcutFor } from './shortcuts';

const key = (k: string, fields: Record<string, unknown> = {}) => ({
  key: k, ctrlKey: false, altKey: false, metaKey: false, defaultPrevented: false,
  target: { tagName: 'BODY' }, ...fields,
}) as unknown as KeyboardEvent;

describe('shortcutFor', () => {
  it('N und /', () => {
    expect(shortcutFor(key('n'), false)).toBe('new-task');
    expect(shortcutFor(key('N'), false)).toBe('new-task');
    expect(shortcutFor(key('/'), false)).toBe('search');
    expect(shortcutFor(key('x'), false)).toBeNull();
  });
  it('nicht beim Tippen', () => {
    for (const tagName of ['INPUT', 'TEXTAREA', 'SELECT']) {
      expect(shortcutFor(key('n', { target: { tagName } }), false)).toBeNull();
    }
    expect(shortcutFor(key('n', { target: { tagName: 'DIV', isContentEditable: true } }), false))
      .toBeNull();
  });
  it('Strg+P druckt, auch beim Tippen', () => {
    expect(shortcutFor(key('p', { ctrlKey: true }), false)).toBe('print');
    expect(shortcutFor(key('P', { ctrlKey: true, target: { tagName: 'INPUT' } }), false)).toBe('print');
    expect(shortcutFor(key('p'), false)).toBeNull();
    expect(shortcutFor(key('p', { ctrlKey: true, shiftKey: true }), false)).toBeNull();
    expect(shortcutFor(key('p', { ctrlKey: true, altKey: true }), false)).toBeNull();
    expect(shortcutFor(key('p', { ctrlKey: true }), true)).toBeNull();
  });
  it('nicht mit Strg/Alt, bei offenem Dialog oder schon behandelt', () => {
    expect(shortcutFor(key('n', { ctrlKey: true }), false)).toBeNull();
    expect(shortcutFor(key('n', { altKey: true }), false)).toBeNull();
    expect(shortcutFor(key('n', { defaultPrevented: true }), false)).toBeNull();
    expect(shortcutFor(key('n'), true)).toBeNull();
  });
});
