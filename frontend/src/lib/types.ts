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

export type Progress = 'not_started' | 'in_progress' | 'completed';
export type Priority = 'urgent' | 'important' | 'medium' | 'low';

export interface ChecklistItem {
  id: number;
  text: string;
  done: boolean;
}

/** Verweis auf Webseite, OneNote-Notiz, Datei oder Ordner. name leer = aus dem Ziel. */
export interface TaskLink {
  id: number;
  name: string;
  target: string;
}

export interface LinkInput {
  target: string;
  name: string;
}

export type RecurUnit = 'day' | 'week' | 'month' | 'year';

/** Wiederholung. weekdays: 0 = Mo … 6 = So, nur bei Wochen; null = Wochentag der Fälligkeit. */
export interface Recurrence {
  unit: RecurUnit;
  interval: number;
  weekdays: number[] | null;
  until: string | null;
  /** nur in Antworten: gemerkter Monatstag */
  month_day?: number | null;
}

export interface Task {
  id: number;
  uid: string;
  plan_id: number;
  bucket_id: number;
  title: string;
  notes: string;
  progress: Progress;
  priority: Priority;
  /** JJJJ-MM-TT oder null */
  start_date: string | null;
  due_date: string | null;
  sort_order: number;
  completed_at: string | null;
  label_ids: number[];
  checklist_items: ChecklistItem[];
  links: TaskLink[];
  recurrence: Recurrence | null;
}

/** Antwort auf eine Änderung: die Aufgabe und was die Wiederholung dabei ausgelöst hat. */
export interface TaskUpdateResult extends Task {
  next_task: Task | null;
  removed_task_id: number | null;
  series_ended: boolean;
  next_task_skipped: boolean;
}

export interface TaskChanges {
  title?: string;
  notes?: string;
  progress?: Progress;
  priority?: Priority;
  start_date?: string | null;
  due_date?: string | null;
  label_ids?: number[];
  /** null = Wiederholung entfernen */
  recurrence?: Recurrence | null;
}

export interface ChecklistChanges {
  text?: string;
  done?: boolean;
}

export type Theme = 'system' | 'light' | 'dark';
export type ViewKind = 'board' | 'list';
/** Zuletzt offene Ansicht: ein Plan, „Übersicht“ oder „Kalender“. */
export type ViewMode = 'plan' | 'my_tasks' | 'calendar';
export type CalendarMode = 'month' | 'week';

/** Gemerkte Kalenderansicht (backend: schemas.CalendarView). */
export interface CalendarView {
  mode: CalendarMode;
  hidden_plan_ids: number[];
  /** beim Export abgewählt */
  export_excluded_plan_ids: number[];
}

export type DueFilter = 'overdue' | 'today' | 'this_week' | 'no_date';
export type SortColumn = 'bucket' | 'title' | 'progress' | 'priority' | 'start_date' | 'due_date';

export interface TaskFilter {
  due: DueFilter[];
  priority: Priority[];
  progress: Progress[];
  label_ids: number[];
}

export interface TaskSort {
  column: SortColumn;
  direction: 'asc' | 'desc';
}

/** Je Plan gemerkt (backend: schemas.PlanView). Der Suchtext gehört nicht dazu. */
export interface PlanView {
  view: ViewKind;
  sort: TaskSort;
  filter: TaskFilter;
}

export interface BackupInfo {
  name: string;
  created: string; // ISO ohne Zeitzone, lokale Zeit des Rechners
  reason: string | null; // null = von Hand
  size: number; // Bytes
  tasks: number | null; // null = Sicherung beschädigt
}

export interface BackupList {
  folder: string;
  backups: BackupInfo[];
}

export interface RestoreResult {
  safety_backup: string;
}

/** Tägliche Erinnerung (backend: schemas.ReminderSetting). time: HH:MM, Ortszeit. */
export interface ReminderSetting {
  enabled: boolean;
  time: string;
}

/** Häkchen im Druckdialog (backend: schemas.PrintOptions). */
export interface PrintOptions {
  /** Notizen und Checklisten */
  details: boolean;
  completed: boolean;
}

/** „Mit Windows starten“. available: false im Browserbetrieb – dann kein Schalter. */
export interface AutostartState {
  available: boolean;
  enabled: boolean;
}

export type TransferKind = 'move' | 'copy';

/** Ziel beim Verschieben und Kopieren; ohne Bucket nimmt der Server den ersten. */
export interface TransferTarget {
  plan_id: number;
  bucket_id: number | null;
}
