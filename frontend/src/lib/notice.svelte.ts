// Kurze Meldung unten (z. B. „Nächste Aufgabe am … angelegt“), verschwindet von selbst.
// Auf Wunsch mit einem Knopf (z. B. „Anzeigen“), dann bleibt sie länger stehen.
export const NOTICE_MS = 4000;
export const ACTION_NOTICE_MS = 8000;

export interface NoticeAction {
  label: string;
  run: () => void;
}

export class Notice {
  /** Text der Meldungsleiste; null = keine Leiste. */
  message = $state<string | null>(null);
  action = $state.raw<NoticeAction | null>(null);
  private readonly ms: number;
  private readonly actionMs: number;
  private timer: ReturnType<typeof setTimeout> | undefined;

  constructor(ms = NOTICE_MS, actionMs = ACTION_NOTICE_MS) {
    this.ms = ms;
    this.actionMs = actionMs;
  }

  /** Zeigt die Meldung; eine neue ersetzt die alte und startet die Frist neu. */
  show(message: string, action: NoticeAction | null = null): void {
    clearTimeout(this.timer);
    this.message = message;
    this.action = action;
    this.timer = setTimeout(() => this.hide(), action ? this.actionMs : this.ms);
  }

  /** Knopf gedrückt: Meldung weg, dann ausführen. */
  act(): void {
    const action = this.action;
    this.hide();
    action?.run();
  }

  private hide(): void {
    clearTimeout(this.timer);
    this.message = null;
    this.action = null;
  }
}
