/** Aktion, die erst nach einer Wartezeit läuft und bis dahin abgebrochen werden kann
 *  (Aufgabe löschen mit „Rückgängig“). Es wartet höchstens eine: Eine neue führt die
 *  wartende sofort aus. */
export class DelayedAction {
  private readonly ms: number;
  private timer: ReturnType<typeof setTimeout> | null = null;
  private pending: (() => unknown) | null = null;

  constructor(ms: number) {
    this.ms = ms;
  }

  get waiting(): boolean {
    return this.pending !== null;
  }

  schedule(run: () => unknown): void {
    this.flush();
    this.pending = run;
    this.timer = setTimeout(() => this.flush(), this.ms);
  }

  /** Wartende Aktion sofort ausführen; gibt ihr Ergebnis zurück (undefined, wenn keine wartet). */
  flush(): unknown {
    const run = this.pending;
    this.clear();
    return run?.();
  }

  cancel(): void {
    this.clear();
  }

  private clear(): void {
    if (this.timer !== null) clearTimeout(this.timer);
    this.timer = null;
    this.pending = null;
  }
}
