import { afterEach, describe, expect, it, vi } from 'vitest';
import * as api from './settings';
import { DEFAULT_VIEW } from '../view';

describe('API für Einstellungen', () => {
  afterEach(() => vi.unstubAllGlobals());

  it.each([
    ['getTheme', () => api.getTheme(), 'GET', '/api/settings/theme', undefined],
    ['setTheme', () => api.setTheme('dark'), 'PUT', '/api/settings/theme', { theme: 'dark' }],
    ['getPlanView', () => api.getPlanView(4), 'GET', '/api/settings/plans/4/view', undefined],
    [
      'setPlanView',
      () => api.setPlanView(4, DEFAULT_VIEW),
      'PUT',
      '/api/settings/plans/4/view',
      DEFAULT_VIEW,
    ],
    ['getCurrentView', () => api.getCurrentView(), 'GET', '/api/settings/current-view', undefined],
    [
      'setCurrentView',
      () => api.setCurrentView('my_tasks'),
      'PUT',
      '/api/settings/current-view',
      { view: 'my_tasks' },
    ],
    ['getCalendarView', () => api.getCalendarView(), 'GET', '/api/settings/calendar-view', undefined],
    ['getQuickAddPlan', () => api.getQuickAddPlan(), 'GET', '/api/settings/quick-add-plan', undefined],
    ['getReminder', () => api.getReminder(), 'GET', '/api/settings/reminder', undefined],
    [
      'setReminder',
      () => api.setReminder({ enabled: false, time: '06:45' }),
      'PUT',
      '/api/settings/reminder',
      { enabled: false, time: '06:45' },
    ],
    ['getPrintOptions', () => api.getPrintOptions(), 'GET', '/api/settings/print-options', undefined],
    [
      'setPrintOptions',
      () => api.setPrintOptions({ details: true, completed: false }),
      'PUT',
      '/api/settings/print-options',
      { details: true, completed: false },
    ],
    ['getAutostart', () => api.getAutostart(), 'GET', '/api/settings/autostart', undefined],
    ['setAutostart', () => api.setAutostart(true), 'PUT', '/api/settings/autostart', { enabled: true }],
    [
      'setCalendarView',
      () => api.setCalendarView({ mode: 'week', hidden_plan_ids: [3], export_excluded_plan_ids: [4] }),
      'PUT',
      '/api/settings/calendar-view',
      { mode: 'week', hidden_plan_ids: [3], export_excluded_plan_ids: [4] },
    ],
  ] as const)('%s', async (_name, call, method, url, body) => {
    const fetchMock = vi.fn().mockResolvedValue(new Response('{}', { status: 200 }));
    vi.stubGlobal('fetch', fetchMock);
    await call();
    const [calledUrl, init] = fetchMock.mock.calls[0];
    expect(calledUrl).toBe(url);
    expect(init.method).toBe(method);
    expect(init.body === undefined ? undefined : JSON.parse(init.body)).toEqual(body);
  });
});
