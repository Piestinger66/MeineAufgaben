// API für Pläne, Buckets, Bezeichnungen und den zuletzt geöffneten Plan.
import type { ColorKey } from '../colors';
import type {
  Bucket,
  Label,
  LabelChanges,
  PlanChanges,
  PlanDetail,
  PlanSummary,
} from '../types';
import { request } from './client';

export const listPlans = (): Promise<PlanSummary[]> => request('GET', '/plans');
export const getPlan = (id: number): Promise<PlanDetail> => request('GET', `/plans/${id}`);
export const createPlan = (data: { name: string; color?: ColorKey }): Promise<PlanDetail> =>
  request('POST', '/plans', data);
export const updatePlan = (id: number, changes: PlanChanges): Promise<PlanDetail> =>
  request('PATCH', `/plans/${id}`, changes);
export const deletePlan = (id: number): Promise<void> => request('DELETE', `/plans/${id}`);

export const createBucket = (planId: number, name: string): Promise<Bucket> =>
  request('POST', `/plans/${planId}/buckets`, { name });
export const renameBucket = (id: number, name: string): Promise<Bucket> =>
  request('PATCH', `/buckets/${id}`, { name });
export const deleteBucket = (id: number): Promise<void> => request('DELETE', `/buckets/${id}`);
export const reorderBuckets = (planId: number, ids: number[]): Promise<Bucket[]> =>
  request('PUT', `/plans/${planId}/bucket-order`, { ids });

export const createLabel = (planId: number, name: string, color: ColorKey): Promise<Label> =>
  request('POST', `/plans/${planId}/labels`, { name, color });
export const updateLabel = (id: number, changes: LabelChanges): Promise<Label> =>
  request('PATCH', `/labels/${id}`, changes);
export const deleteLabel = (id: number): Promise<void> => request('DELETE', `/labels/${id}`);

export const getCurrentPlan = (): Promise<{ plan_id: number | null }> =>
  request('GET', '/settings/current-plan');
export const setCurrentPlan = (planId: number | null): Promise<{ plan_id: number | null }> =>
  request('PUT', '/settings/current-plan', { plan_id: planId });
