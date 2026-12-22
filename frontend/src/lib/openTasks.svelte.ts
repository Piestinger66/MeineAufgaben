// Offene Aufgaben aller aktiven Pläne mit allem, was man daran ändern kann – gemeinsam für
// „Übersicht“ und „Kalender“. Jede Ansicht hat ihr eigenes Exemplar; gelöscht wird über den
// einen PendingDelete der App.
import * as myTasksApi from './api/myTasks';
import * as plansApi from './api/plans';
import * as settingsApi from './api/settings';
import * as taskApi from './api/tasks';
import { moveChanges } from './calendar';
import { L } from './labels.de';
import type { PendingDelete } from './pendingDelete.svelte';
import { applyUpdate, orderWithTaskOnTop, toggleCompleted } from './tasks';
import { planIsGone, sendTransfer } from './transfer';
import type {
  ChecklistChanges,
  LinkInput,
  PlanDetail,
  Task,
  TaskChanges,
  TransferKind,
  TransferTarget,
} from './types';
import { matchesSearch } from './view';

export interface OpenTasksDeps {
  deletion: PendingDelete;
  /** führt aus und zeigt Fehler in der Hinweisleiste der App */
  attempt: (action: () => Promise<void>) => Promise<void>;
  /** kurze Meldung der App (z. B. „Nächste Aufgabe am … angelegt“) */
  notify: (message: string) => void;
  /** lädt die Planliste der App neu */
  refreshPlans: () => Promise<void>;
  /** Hinweis „Nach … verschoben“ mit „Anzeigen“ */
  announceTransfer: (kind: TransferKind, task: Task) => void;
}

export class OpenTasks {
  tasks = $state<Task[]>([]);
  loaded = $state(false);
  query = $state('');
  /** hier abgehakt – bleiben bis zum Verlassen der Ansicht stehen */
  keep = $state<number[]>([]);
  openTaskId = $state<number | null>(null);
  /** hier neu angelegt – erscheinen auch bei laufender Suche, bis man die Ansicht verlässt */
  added = $state<number[]>([]);
  /** zuletzt angelegte Aufgabe – leuchtet kurz auf */
  fresh = $state<number | null>(null);
  /** Vorauswahl der Planwahl (den Rückfall löst der Server auf) */
  preferredPlanId = $state<number | null>(null);
  /** Fälligkeit beim Öffnen des Panels (die Übersicht gruppiert danach) */
  frozen = $state<{ id: number; due: string | null } | null>(null);
  /** zählt hoch, wenn eine Änderung scheitert: Panel neu aufbauen */
  panelKey = $state(0);
  /** Buckets und Bezeichnungen fürs Panel, je Plan */
  private details = $state<Record<number, PlanDetail>>({});
  private readonly deps: OpenTasksDeps;

  constructor(deps: OpenTasksDeps) {
    this.deps = deps;
  }

  get visible(): Task[] {
    const hidden = this.deps.deletion.hiddenId;
    return this.tasks.filter(
      (t) => t.id !== hidden && (this.added.includes(t.id) || matchesSearch(t, this.query)),
    );
  }
  get openTask(): Task | null {
    return this.tasks.find((t) => t.id === this.openTaskId) ?? null;
  }
  get openPlan(): PlanDetail | null {
    return this.openTask ? (this.details[this.openTask.plan_id] ?? null) : null;
  }

  reload = async () => {
    this.tasks = await myTasksApi.listMyTasks();
    this.loaded = true;
  };

  loadPreferred = async () => {
    this.preferredPlanId = (await settingsApi.getQuickAddPlan()).plan_id;
  };

  /** Schnellerfassung. true, wenn angelegt – sonst behält das Eingabefeld den Titel. */
  create = async (planId: number, title: string, due: string | null) => {
    let created = false;
    await this.deps.attempt(async () => {
      let task: Task;
      try {
        task = await taskApi.createTaskInPlan(planId, title, due);
      } catch (e) {
        if (planIsGone(e)) {
          await Promise.all([this.deps.refreshPlans(), this.loadPreferred()]).catch(() => {});
        }
        throw e;
      }
      // Ein Neuladen während der Anfrage kann die Aufgabe schon gebracht haben.
      this.tasks = [...this.tasks.filter((t) => t.id !== task.id), task];
      this.added = [...this.added, task.id];
      this.fresh = task.id;
      this.preferredPlanId = planId;
      created = true;
    });
    return created;
  };

  /** Bei Fehler: Server-Stand neu laden, Panel zurücksetzen, Fehler weiterreichen. */
  private async orReload(action: () => Promise<void>) {
    try {
      await action();
    } catch (e) {
      await this.reload().catch(() => {});
      this.panelKey += 1;
      throw e;
    }
  }

  private keepIfCompleted(task: Task) {
    // Auch im Panel auf „Erledigt“ gesetzt: bleibt stehen wie beim Abhaken.
    if (task.progress === 'completed' && !this.keep.includes(task.id)) {
      this.keep = [...this.keep, task.id];
    }
  }

  private replace(updated: Task) {
    this.tasks = this.tasks.map((t) => (t.id === updated.id ? updated : t));
    this.keepIfCompleted(updated);
  }

  // Nachfolgerin erscheint an ihrem Termin, eine zurückgenommene verschwindet. tasks erst nach
  // der Antwort lesen (sonst überschriebe sie eine andere Antwort).
  change = (id: number, changes: TaskChanges) =>
    this.deps.attempt(() =>
      this.orReload(async () => {
        const before = this.tasks.find((t) => t.id === id);
        const result = await taskApi.updateTask(id, changes);
        const applied = applyUpdate(this.tasks, result, before);
        this.tasks = applied.tasks;
        this.keepIfCompleted(result);
        if (applied.message) this.deps.notify(applied.message);
      }),
    );

  toggle = (task: Task) => {
    const progress = toggleCompleted(task.progress);
    this.replace({ ...task, progress }); // sofort sichtbar
    return this.change(task.id, { progress });
  };

  /** Im Kalender auf einen anderen Tag gezogen. */
  moveToDay = (id: number, day: string) => {
    const task = this.tasks.find((t) => t.id === id);
    const changes = task && moveChanges(task, day);
    if (!changes) return Promise.resolve();
    this.replace({ ...task, ...changes } as Task); // sofort sichtbar
    return this.change(id, changes);
  };

  open = (task: Task) =>
    this.deps.attempt(() =>
      this.orReload(async () => {
        if (!this.details[task.plan_id]) {
          const plan = await plansApi.getPlan(task.plan_id);
          this.details = { ...this.details, [task.plan_id]: plan };
        }
        this.frozen = { id: task.id, due: task.due_date };
        this.openTaskId = task.id;
      }),
    );

  close = () => {
    this.openTaskId = null;
    this.frozen = null;
  };

  // Die vollständige Reihenfolge des Ziel-Buckets kennt nur der Server: frisch laden.
  moveToBucket = (task: Task, bucketId: number) =>
    this.deps.attempt(() =>
      this.orReload(async () => {
        const all = await taskApi.listTasks(task.plan_id);
        const moved = await taskApi.orderBucket(
          bucketId,
          orderWithTaskOnTop(all, bucketId, task.id),
        );
        const updated = moved.find((t) => t.id === task.id);
        if (updated) this.replace(updated);
      }),
    );

  addChecklistItem = (taskId: number, text: string) =>
    this.deps.attempt(async () => this.replace(await taskApi.addChecklistItem(taskId, text)));
  updateChecklistItem = (itemId: number, changes: ChecklistChanges) =>
    this.deps.attempt(() =>
      this.orReload(async () => this.replace(await taskApi.updateChecklistItem(itemId, changes))),
    );
  deleteChecklistItem = (itemId: number) =>
    this.deps.attempt(async () => this.replace(await taskApi.deleteChecklistItem(itemId)));

  openLink = (linkId: number) => this.deps.attempt(() => taskApi.openLink(linkId));
  /** true, wenn gespeichert – sonst behält das Formular die Eingabe. */
  saveLink = async (taskId: number, linkId: number | null, input: LinkInput) => {
    let saved = false;
    await this.deps.attempt(async () => {
      this.replace(
        linkId === null
          ? await taskApi.addLink(taskId, input)
          : await taskApi.updateLink(linkId, input),
      );
      saved = true;
    });
    return saved;
  };
  deleteLink = (linkId: number) =>
    this.deps.attempt(async () => this.replace(await taskApi.deleteLink(linkId)));

  remove = (task: Task) => {
    this.close();
    this.deps.deletion.schedule(task.id, L.taskDeleted(task.title), () => {
      this.tasks = this.tasks.filter((t) => t.id !== task.id);
      return this.deps.attempt(() => this.orReload(() => taskApi.deleteTask(task.id)));
    });
  };

  /** Geöffnete Aufgabe verschieben oder kopieren. Wirft Fehler – der Dialog zeigt sie an. */
  transfer = async (kind: TransferKind, target: TransferTarget) => {
    const source = this.openTask;
    if (!source) return;
    const result = await sendTransfer(kind, source.id, target, this.deps.refreshPlans);
    if (kind === 'move') {
      this.replace(result);
      if (this.openTaskId === source.id) this.close();
    } else {
      this.tasks = [...this.tasks.filter((t) => t.id !== result.id), result];
      this.added = [...this.added, result.id];
      this.fresh = result.id;
    }
    // Im Zielplan können Bucket und Bezeichnungen neu sein: beim nächsten Öffnen frisch laden.
    // Nicht beim Plan der offenen Aufgabe – ohne seine Details verschwände das Panel.
    if (result.plan_id !== this.openTask?.plan_id) {
      const { [result.plan_id]: _stale, ...rest } = this.details;
      this.details = rest;
    }
    this.deps.announceTransfer(kind, result);
  };
}
