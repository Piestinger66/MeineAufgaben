// Datenformen der API (backend/meineaufgaben/schemas.py).
import type { ColorKey } from './colors';

export interface Bucket {
  id: number;
  name: string;
  sort_order: number;
}

export interface Label {
  id: number;
  name: string;
  color: ColorKey;
}

export interface PlanSummary {
  id: number;
  name: string;
  color: ColorKey;
  archived: boolean;
}

export interface PlanDetail extends PlanSummary {
  buckets: Bucket[];
  labels: Label[];
}

export interface PlanChanges {
  name?: string;
  color?: ColorKey;
  archived?: boolean;
}

export interface LabelChanges {
  name?: string;
  color?: ColorKey;
}
