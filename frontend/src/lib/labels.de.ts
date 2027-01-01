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
  appName: 'Meine Aufgaben',
  version: (version: string) => `Version ${version}`,

  plans: 'Pläne',
  noPlans: 'Noch keine Pläne.',
  newPlan: 'Neuer Plan',
  newPlanName: 'Name des neuen Plans',
  archivedPlans: (count: number) => `Archiviert (${count})`,
  noPlanSelected: 'Lege links einen Plan an oder wähle einen aus.',

  myTasks: 'Übersicht',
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

  // Schnellerfassung (Plan 12)
  quickAddPlaceholder: 'Neue Aufgabe…',
  quickAddHint: 'Neue Aufgabe (Taste N)',
  quickAddPlan: 'Plan für die neue Aufgabe',
  quickAddDay: (day: string) => `Neue Aufgabe am ${day}`,
  quickAddNoPlan: 'Zuerst einen Plan anlegen',
  tomorrow: 'Morgen',

  calendar: 'Kalender',
  calendarModes: { month: 'Monat', week: 'Woche' },
  previousPeriod: { month: 'Voriger Monat', week: 'Vorige Woche' },
  nextPeriod: { month: 'Nächster Monat', week: 'Nächste Woche' },
  today: 'Heute',
  calendarPlans: 'Pläne im Kalender',
  plansShown: (shown: number, total: number) => `Pläne (${shown} von ${total})`,
  moreTasks: (count: number) => `+${count} mehr`,
  moreTasksOn: (count: number, day: string) => `${count} weitere am ${day} – Woche öffnen`,
  startsOnly: 'nur Beginn, keine Fälligkeit',
  noMatchesInPeriod: 'In diesem Zeitraum passt keine offene Aufgabe zur Suche.',

  // Kalenderdatei (Plan 14)
  calendarExport: 'Exportieren …',
  calendarExportTitle: 'Als Kalenderdatei speichern',
  calendarExportInfo: 'Gespeichert werden offene Aufgaben mit Fälligkeit aus diesen Plänen:',
  calendarExportHint:
    'Die Datei ist eine Momentaufnahme: Was du hier später erledigst oder löschst, bleibt im ' +
    'anderen Kalender stehen. Importiere sie am besten in einen eigenen Kalender „Aufgaben“, ' +
    'den du zum Aufräumen löschen und neu befüllen kannst.',
  calendarExportSave: 'Speichern …',
  planWithCount: (plan: string, count: number) => `${plan} (${count})`,

  // Drucken (Plan 15)
  print: 'Drucken …',
  printHint: 'Drucken oder als PDF speichern (Strg+P)',
  printTitle: 'Drucken oder als PDF speichern',
  printDetails: 'Notizen und Checklisten',
  printCompleted: 'Erledigte Aufgaben',
  printCount: (count: number) =>
    count === 0
      ? 'Keine Aufgabe zum Drucken.'
      : count === 1
        ? 'Gedruckt wird 1 Aufgabe.'
        : `Gedruckt werden ${count} Aufgaben.`,
  printDate: (date: string) => `Stand ${date}`,
  printFiltered: (shown: number, total: number) => `Gefiltert: ${shown} von ${total} Aufgaben`,
  plan: 'Plan',

  planMenu: 'Planmenü',
  planName: 'Name des Plans',
  rename: 'Umbenennen',
  color: 'Farbe',
  manageLabels: 'Bezeichnungen …',
  archive: 'Archivieren',
  unarchive: 'Wiederherstellen',
  archivedBadge: 'Archiviert',
  deleteCompleted: 'Erledigte löschen',
  deleteCompletedCount: (count: number) => `Erledigte löschen (${count})`,
  confirmDeleteCompleted: (name: string, count: number, filtering: boolean) =>
    (count === 1
      ? `Die erledigte Aufgabe in „${name}“ endgültig löschen?`
      : `${count} erledigte Aufgaben in „${name}“ endgültig löschen?`) +
    (filtering ? ' Das gilt auch für Aufgaben, die Filter oder Suche gerade ausblenden.' : ''),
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
  links: 'Links',
  addLink: 'Link hinzufügen',
  linkTarget: 'Adresse oder Pfad',
  linkTargetHint: 'https://…, OneNote-Link oder C:\\…',
  linkName: 'Name des Links',
  linkNameHint: 'Name (optional)',
  oneNoteLink: 'OneNote-Notiz',
  protonMailLink: 'E-Mail in Proton',
  linkCount: (count: number) => (count === 1 ? '1 Link' : `${count} Links`),
  linksFull: (max: number) => `Höchstens ${max} Links.`,
  editLink: (label: string) => `Link „${label}“ ändern`,
  deleteLink: (label: string) => `Link „${label}“ entfernen`,
  taskDetails: 'Aufgabendetails',
  closePanel: 'Details schließen',
  transfer: 'Verschieben / Kopieren …',
  transferTitle: 'Verschieben oder kopieren',
  transferPlan: 'Zielplan',
  transferNewBucket: 'Zu erledigen (neu)',
  transferSamePlan: 'Innerhalb des Plans verschiebst du die Aufgabe über das Feld „Bucket“.',
  transferActions: { move: 'Verschieben', copy: 'Kopieren' },
  transferred: {
    move: (plan: string) => `Nach „${plan}“ verschoben.`,
    copy: (plan: string) => `In „${plan}“ kopiert.`,
  },
  showTask: 'Anzeigen',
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
    'Beim Start sichert Meine Aufgaben einmal am Tag automatisch (die letzten 14 bleiben) und vor jedem Update.',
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
  /** Was „Wie Windows“ gerade bewirkt – sonst sieht es genauso aus wie „Hell“ bzw. „Dunkel“. */
  themeSystemNow: (dark: boolean) => (dark ? 'dunkel' : 'hell'),
  themeSystemHint: 'Wechselt automatisch mit der Windows-Einstellung.',

  // Ansagen beim Ziehen per Tastatur (svelte-dnd-action, siehe lib/dnd.ts).
  dnd: {
    dragStarted: ({ itemLabel, position, count }) =>
      `${itemLabel} aufgenommen, Position ${position} von ${count}. Pfeiltasten verschieben, Tab wechselt zum nächsten Bucket oder Tag, Leertaste legt ab.`,
    movedToPosition: ({ itemLabel, zoneLabel, position, count }) =>
      `${itemLabel} in ${zoneLabel}, Position ${position} von ${count}.`,
    movedToZoneStart: ({ itemLabel, zoneLabel }) => `${itemLabel} an den Anfang von ${zoneLabel}.`,
    movedToZoneEnd: ({ itemLabel, zoneLabel }) => `${itemLabel} ans Ende von ${zoneLabel}.`,
    dropped: ({ itemLabel, zoneLabel, position, count }) =>
      `${itemLabel} abgelegt in ${zoneLabel}, Position ${position} von ${count}.`,
    zoneActiveInstruction: 'Tab wechselt zum nächsten Bucket oder Tag, Leertaste legt die Aufgabe hier ab.',
    zoneDragDisabledInstruction: 'Hier kann nichts abgelegt werden.',
  } as AriaStrings,
  // Wiederholung (Plan 8)
  repeat: 'Wiederholen',
  recurrencePresets: {
    none: 'Nie',
    daily: 'Täglich',
    workdays: 'An Werktagen',
    weekly: 'Wöchentlich',
    biweekly: 'Alle 2 Wochen',
    monthly: 'Monatlich',
    yearly: 'Jährlich',
    custom: 'Benutzerdefiniert …',
  },
  every: 'Alle',
  recurUnitTitle: 'Einheit',
  recurUnits: { day: 'Tage', week: 'Wochen', month: 'Monate', year: 'Jahre' },
  weekdaysShort: ['Mo', 'Di', 'Mi', 'Do', 'Fr', 'Sa', 'So'],
  weekdaysTitle: 'Wochentage',
  endsOn: 'Endet am',
  recurs: 'wiederholt sich',
  nextTaskCreated: (date: string) => `Nächste Aufgabe am ${date} angelegt`,
  seriesEnded: 'Letzte Aufgabe der Serie erledigt',
  nextTaskSkipped:
    'Erledigt – eine neue Aufgabe konnte nicht angelegt werden: Der Plan hat die Höchstzahl an Aufgaben erreicht.',
  recurrenceRemoved: 'Ohne Fälligkeit keine Wiederholung – die Wiederholung wurde entfernt.',
  add: 'Hinzufügen',
  save: 'Speichern',
  cancel: 'Abbrechen',
  close: 'Schließen',
  startup: 'Start und Erinnerung',
  startWithWindows: 'Mit Windows starten',
  startWithWindowsHint:
    'Meine Aufgaben startet bei der Anmeldung unsichtbar und zeigt sein Symbol neben der Uhr. Das X am Fenster blendet es aus; beendet wird über das Symbol.',
  startWithWindowsUnavailable: 'Nur im Programmfenster verfügbar.',
  dailyReminder: 'Tägliche Erinnerung um',
  reminderTime: 'Uhrzeit der Erinnerung',
  dailyReminderHint:
    'Einmal am Tag eine Windows-Benachrichtigung, wenn Aufgaben heute fällig oder überfällig sind. Ein Klick darauf öffnet die Übersicht.',
  delete: 'Löschen',

  errors: {
    unknown: 'Unbekannter Fehler.',
    network: 'Keine Verbindung zum Programm – bitte Meine Aufgaben neu starten.',
    status: (status: number) => `Fehler ${status} vom Programm.`,
  },
} as const;
