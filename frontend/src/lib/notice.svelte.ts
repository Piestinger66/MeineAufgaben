// Kurze Meldung unten (z. B. „Nächste Aufgabe am … angelegt“), verschwindet von selbst.
export const NOTICE_MS = 4000;

export class Notice {
  /** Text der Meldungsleiste; null = keine Leiste. */
  message = $state<string | null>(null);
  private readonly ms: number;
  private timer: ReturnType<typeof setTimeout> | undefined;

  constructor(ms = NOTICE_MS) {
    this.ms = ms;
  }

  /** Zeigt die Meldung; eine neue ersetzt die alte und startet die Frist neu. */
  show(message: string): void {
    clearTimeout(this.timer);
    this.message = message;
    this.timer = setTimeout(() => (this.message = null), this.ms);
  }
}
