// API für Einstellungen: Darstellung, gemerkte Ansicht je Plan und zuletzt offene Ansicht
// (Plan, „Übersicht“ oder „Kalender“).
import type { CalendarView, PlanView, Theme, ViewMode } from '../types';
import { request } from './client';

export const getTheme = (): Promise<{ theme: Theme }> => request('GET', '/settings/theme');
export const setTheme = (theme: Theme): Promise<{ theme: Theme }> =>
  request('PUT', '/settings/theme', { theme });
export const getPlanView = (planId: number): Promise<PlanView> =>
  request('GET', `/settings/plans/${planId}/view`);
export const setPlanView = (planId: number, view: PlanView): Promise<PlanView> =>
  request('PUT', `/settings/plans/${planId}/view`, view);
export const getCurrentView = (): Promise<{ view: ViewMode }> =>
  request('GET', '/settings/current-view');
export const setCurrentView = (view: ViewMode): Promise<{ view: ViewMode }> =>
  request('PUT', '/settings/current-view', { view });
export const getCalendarView = (): Promise<CalendarView> =>
  request('GET', '/settings/calendar-view');
export const setCalendarView = (view: CalendarView): Promise<CalendarView> =>
  request('PUT', '/settings/calendar-view', view);
