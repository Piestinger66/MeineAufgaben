// API für die Kalenderdatei.
import { requestBlob } from './client';

export const getCalendarFile = (planIds: readonly number[]): Promise<Blob> =>
  requestBlob(`/calendar/export?${planIds.map((id) => `plan_id=${id}`).join('&')}`);
