// API für Einstellungen: Darstellung, gemerkte Ansicht je Plan, zuletzt offene Ansicht
// (Plan, „Übersicht“ oder „Kalender“), tägliche Erinnerung und Autostart.
import type {
  AutostartState,
  CalendarView,
  PlanView,
  PrintOptions,
  ReminderSetting,
  Theme,
  ViewMode,
} from '../types';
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
/** Vorauswahl der Schnellerfassung; gemerkt wird sie beim Anlegen (createTaskInPlan). */
export const getQuickAddPlan = (): Promise<{ plan_id: number | null }> =>
  request('GET', '/settings/quick-add-plan');
export const getReminder = (): Promise<ReminderSetting> => request('GET', '/settings/reminder');
export const setReminder = (value: ReminderSetting): Promise<ReminderSetting> =>
  request('PUT', '/settings/reminder', value);
export const getPrintOptions = (): Promise<PrintOptions> =>
  request('GET', '/settings/print-options');
export const setPrintOptions = (value: PrintOptions): Promise<PrintOptions> =>
  request('PUT', '/settings/print-options', value);
export const getAutostart = (): Promise<AutostartState> => request('GET', '/settings/autostart');
export const setAutostart = (enabled: boolean): Promise<AutostartState> =>
  request('PUT', '/settings/autostart', { enabled });
