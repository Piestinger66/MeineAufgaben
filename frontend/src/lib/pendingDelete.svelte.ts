// Aufgabe löschen mit „Rückgängig“ – gemeinsam für Plan und „Meine Aufgaben“. Es wartet im
// ganzen Programm höchstens eine Löschung; flushOnLeave leert genau diese eine Stelle.
import { DelayedAction } from './delayed';

export class PendingDelete {
  /** Gerade gelöschte (noch nicht abgeschickte) Aufgabe – die Ansichten blenden sie aus. */
  hiddenId = $state<number | null>(null);
  /** Text der Rückgängig-Leiste; null = keine Leiste. */
  message = $state<string | null>(null);
  private readonly action: DelayedAction;

  constructor(ms: number) {
    this.action = new DelayedAction(ms);
  }

  /** run löscht wirklich (API) – erst nach der Frist oder bei flush. */
  schedule(taskId: number, message: string, run: () => unknown): void {
    // DelayedAction führt eine noch wartende Löschung vorher aus (die räumt ihren Zustand ab).
    this.action.schedule(() => {
      this.reset();
      return run();
    });
    this.hiddenId = taskId;
    this.message = message;
  }

  flush(): unknown {
    return this.action.flush();
  }

  undo(): void {
    this.action.cancel();
    this.reset();
  }

  private reset(): void {
    this.hiddenId = null;
    this.message = null;
  }
}
