// API für Einstellungen: Darstellung und gemerkte Ansicht je Plan.
import type { PlanView, Theme } from '../types';
import { request } from './client';

export const getTheme = (): Promise<{ theme: Theme }> => request('GET', '/settings/theme');
export const setTheme = (theme: Theme): Promise<{ theme: Theme }> =>
  request('PUT', '/settings/theme', { theme });
export const getPlanView = (planId: number): Promise<PlanView> =>
  request('GET', `/settings/plans/${planId}/view`);
export const setPlanView = (planId: number, view: PlanView): Promise<PlanView> =>
  request('PUT', `/settings/plans/${planId}/view`, view);
