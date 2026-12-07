// Alle Oberflächentexte an einer Stelle (docs/design.md, Abschnitt „Oberfläche“).
import type { AriaStrings } from 'svelte-dnd-action';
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

  myTasks: 'Meine Aufgaben',
  dueGroups: {
    overdue: 'Überfällig',
    today: 'Heute',
    this_week: 'Diese Woche',
    later: 'Später',
    no_date: 'Ohne Datum',
  },
  groupWithCount: (name: string, count: number) => `${name} (${count})`,
  noOpenTasks: 'Keine offenen Aufgaben.',
  noSearchMatches: 'Keine offene Aufgabe passt zur Suche.',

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

  addTask: 'Aufgabe hinzufügen',
  taskTitle: 'Titel der Aufgabe',
  completedTasks: (count: number) => `Erledigt (${count})`,
  markDone: (title: string) => `„${title}“ als erledigt markieren`,
  markOpen: (title: string) => `„${title}“ wieder öffnen`,
  progress: 'Fortschritt',
  progressLabels: { not_started: 'Nicht begonnen', in_progress: 'In Arbeit', completed: 'Erledigt' },
  priority: 'Priorität',
  priorityLabels: { urgent: 'Dringend', important: 'Wichtig', medium: 'Mittel', low: 'Niedrig' },
  bucket: 'Bucket',
  startDate: 'Beginnt am',
  dueDate: 'Fällig am',
  dueOn: (date: string) => `Fällig am ${date}`,
  overdue: (date: string) => `Überfällig seit ${date}`,
  dueToday: 'Heute fällig',
  notes: 'Notizen',
  noLabelsHint: 'Bezeichnungen legst du im Planmenü an.',
  checklist: 'Checkliste',
  checklistItem: 'Eintrag der Checkliste',
  newChecklistItem: 'Eintrag hinzufügen',
  checklistFull: (max: number) => `Höchstens ${max} Einträge.`,
  checklistCount: (done: number, total: number) => `${done} von ${total} erledigt`,
  deleteChecklistItem: (text: string) => `Eintrag „${text}“ löschen`,
  taskDetails: 'Aufgabendetails',
  closePanel: 'Details schließen',
  deleteTask: 'Aufgabe löschen',
  taskDeleted: (title: string) => `Aufgabe „${title}“ gelöscht.`,
  undo: 'Rückgängig',

  viewLabel: 'Ansicht',
  viewLabels: { board: 'Board', list: 'Liste' },
  search: 'Suchen',
  searchHint: 'Suchen in Titel und Notizen (Taste /)',
  filter: 'Filter',
  filterWithCount: (count: number) => `Filter (${count})`,
  filterDue: 'Fälligkeit',
  dueLabels: {
    overdue: 'Überfällig',
    today: 'Heute',
    this_week: 'Diese Woche',
    no_date: 'Ohne Datum',
  },
  clearFilter: 'Filter und Suche löschen',
  filterActive: (shown: number, total: number) => `Filter aktiv: ${shown} von ${total} Aufgaben.`,
  dragOff: 'Ziehen ist aus, solange Filter oder Suche aktiv sind.',
  noMatches: 'Keine Treffer.',
  columns: {
    title: 'Titel',
    bucket: 'Bucket',
    progress: 'Fortschritt',
    priority: 'Priorität',
    start_date: 'Beginnt',
    due_date: 'Fällig',
    labels: 'Bezeichnungen',
  },
  appearance: 'Darstellung',

  backups: 'Sicherungen',
  backupFolder: 'Ordner',
  backupNow: 'Jetzt sichern',
  noBackups: 'Noch keine Sicherungen.',
  backupDate: 'Datum',
  backupReason: 'Anlass',
  backupTasks: 'Aufgaben',
  backupSize: 'Größe',
  backupActions: 'Aktionen',
  backupDamaged: 'beschädigt',
  backupReasons: {
    manual: 'Von Hand',
    start: 'Beim Start',
    'vor-update': 'Vor Update',
    'vor-wiederherstellen': 'Vor Wiederherstellen',
    'vor-beispiel': 'Vor Beispielplan',
    other: 'Automatisch',
  },
  backupsHint:
    'Beim Start sichert MeineAufgaben einmal am Tag automatisch (die letzten 14 bleiben) und vor jedem Update.',
  restore: 'Wiederherstellen',
  restoreNamed: (created: string, reason: string) =>
    `Stand vom ${created} (${reason}) wiederherstellen`,
  deleteBackupNamed: (created: string, reason: string) =>
    `Sicherung vom ${created} (${reason}) löschen`,
  restoreFromFile: 'Aus Datei wiederherstellen …',
  confirmRestore: (created: string) =>
    `Stand vom ${created} wiederherstellen? Alle Pläne werden ersetzt. Der jetzige Stand wird vorher gesichert.`,
  confirmRestoreFile: (file: string) =>
    `Sicherung „${file}“ wiederherstellen? Alle Pläne werden ersetzt. Der jetzige Stand wird vorher gesichert.`,
  confirmDeleteBackup: (created: string) => `Sicherung vom ${created} endgültig löschen?`,
  pleaseWait: 'Bitte warten …',
  themeLabels: { system: 'Wie Windows', light: 'Hell', dark: 'Dunkel' },

  // Ansagen beim Ziehen per Tastatur (svelte-dnd-action, siehe lib/dnd.ts).
  dnd: {
    dragStarted: ({ itemLabel, position, count }) =>
      `${itemLabel} aufgenommen, Position ${position} von ${count}. Pfeiltasten verschieben, Tab wechselt den Bucket, Leertaste legt ab.`,
    movedToPosition: ({ itemLabel, zoneLabel, position, count }) =>
      `${itemLabel} in ${zoneLabel}, Position ${position} von ${count}.`,
    movedToZoneStart: ({ itemLabel, zoneLabel }) => `${itemLabel} an den Anfang von ${zoneLabel}.`,
    movedToZoneEnd: ({ itemLabel, zoneLabel }) => `${itemLabel} ans Ende von ${zoneLabel}.`,
    dropped: ({ itemLabel, zoneLabel, position, count }) =>
      `${itemLabel} abgelegt in ${zoneLabel}, Position ${position} von ${count}.`,
    zoneActiveInstruction: 'Tab wechselt den Bucket, Leertaste legt die Aufgabe hier ab.',
    zoneDragDisabledInstruction: 'Hier kann nichts abgelegt werden.',
  } as AriaStrings,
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
