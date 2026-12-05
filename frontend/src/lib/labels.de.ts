// Alle Oberflächentexte an einer Stelle (docs/design.md, Abschnitt „Oberfläche“).
export const L = {
  appName: 'MeineAufgaben',
  plans: 'Pläne',
  noPlans: 'Noch keine Pläne.',
  version: (version: string) => `Version ${version}`,
  errors: {
    unknown: 'Unbekannter Fehler.',
    network: 'Keine Verbindung zum Programm – bitte MeineAufgaben neu starten.',
    status: (status: number) => `Fehler ${status} vom Programm.`,
  },
} as const;
