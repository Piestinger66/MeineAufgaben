import { afterEach, describe, expect, it, vi } from 'vitest';
import { getCalendarFile } from './api/calendarExport';
import { exportCounts, exportFileName } from './calendarExport';
import type { Task } from './types';

const task = (id: number, plan_id: number, fields: Partial<Task> = {}) =>
  ({ id, plan_id, due_date: '2026-12-31', progress: 'not_started', ...fields }) as Task;

describe('exportCounts', () => {
  it('zählt je Plan nur offene Aufgaben mit Fälligkeit', () => {
    const tasks = [
      task(1, 1),
      task(2, 1, { progress: 'in_progress' }),
      task(3, 1, { due_date: null }),
      task(4, 2, { progress: 'completed' }),
      task(5, 3),
    ];
    expect([...exportCounts(tasks, null)]).toEqual([[1, 2], [3, 1]]);
  });

  it('lässt die gerade gelöschte Aufgabe weg', () => {
    expect(exportCounts([task(1, 1), task(2, 1)], 2).get(1)).toBe(1);
  });
});

it('benennt die Datei nach dem Tag', () => {
  expect(exportFileName('2026-12-22')).toBe('aufgaben-2026-12-22.ics');
});

describe('getCalendarFile', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('nennt jeden gewählten Plan', async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response('x'));
    vi.stubGlobal('fetch', fetchMock);
    await getCalendarFile([3, 5]);
    expect(fetchMock.mock.calls[0][0]).toBe('/api/calendar/export?plan_id=3&plan_id=5');
  });
});
