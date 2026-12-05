// Alle Oberflächentexte an einer Stelle (docs/design.md, Abschnitt „Oberfläche“).
import type { ColorKey } from './colors';

export const COLOR_LABELS: Record<ColorKey, string> = {
  blau: 'Blau',
  gruen: 'Grün',
  tuerkis: 'Türkis',
  lila: 'Lila',
  pink: 'Pink',
  rot: 'Rot',
  orange: 'Orange',
  gelb: 'Gelb',
  braun: 'Braun',
  grau: 'Grau',
};

export const L = {
  appName: 'MeineAufgaben',
  version: (version: string) => `Version ${version}`,

  plans: 'Pläne',
  noPlans: 'Noch keine Pläne.',
  newPlan: 'Neuer Plan',
  newPlanName: 'Name des neuen Plans',
  archivedPlans: (count: number) => `Archiviert (${count})`,
  noPlanSelected: 'Lege links einen Plan an oder wähle einen aus.',

  planMenu: 'Planmenü',
  planName: 'Name des Plans',
  rename: 'Umbenennen',
  color: 'Farbe',
  manageLabels: 'Bezeichnungen …',
  archive: 'Archivieren',
  unarchive: 'Wiederherstellen',
  archivedBadge: 'Archiviert',
  deletePlan: 'Plan löschen',
  confirmDeletePlan: (name: string) =>
    `Plan „${name}“ mit allen Buckets, Bezeichnungen und Aufgaben endgültig löschen?`,

  bucketName: 'Name des Buckets',
  addBucket: 'Bucket hinzufügen',
  bucketMenu: (name: string) => `Menü für Bucket „${name}“`,
  moveLeft: 'Nach links',
  moveRight: 'Nach rechts',
  deleteBucket: 'Bucket löschen',
  confirmDeleteBucket: (name: string) =>
    `Bucket „${name}“ mit allen Aufgaben darin endgültig löschen?`,
  noTasks: 'Noch keine Aufgaben.',

  labelsTitle: 'Bezeichnungen',
  noLabels: 'Noch keine Bezeichnungen.',
  labelName: 'Name der Bezeichnung',
  newLabel: 'Neue Bezeichnung',
  deleteLabel: (name: string) => `Bezeichnung „${name}“ löschen`,
  confirmDeleteLabel: (name: string) =>
    `Bezeichnung „${name}“ löschen? Sie verschwindet auch von allen Aufgaben.`,

  add: 'Hinzufügen',
  cancel: 'Abbrechen',
  close: 'Schließen',
  delete: 'Löschen',

  errors: {
    unknown: 'Unbekannter Fehler.',
    network: 'Keine Verbindung zum Programm – bitte MeineAufgaben neu starten.',
    status: (status: number) => `Fehler ${status} vom Programm.`,
  },
} as const;
