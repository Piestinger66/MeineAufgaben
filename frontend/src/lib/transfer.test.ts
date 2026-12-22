import { beforeEach, describe, expect, it, vi } from 'vitest';
import { ApiError } from './api/client';
import * as taskApi from './api/tasks';
import { lastTarget, pickTarget, sendTransfer } from './transfer';
import type { PlanSummary, Task } from './types';

vi.mock('./api/tasks');

const plan = (id: number, archived = false): PlanSummary => ({
  id, name: `Plan ${id}`, color: 'blau', archived,
});

describe('pickTarget', () => {
  const plans = [plan(1), plan(2, true), plan(3), plan(4)];

  it.each([
    ['zuletzt gewählter Plan', plans, 1, 4, 4],
    ['ohne Vorgeschichte der erste andere aktive', plans, 1, null, 3],
    ['zuletzt gewählter ist archiviert', plans, 1, 2, 3],
    ['zuletzt gewählter ist der eigene', plans, 3, 3, 1],
    ['nur der eigene Plan', [plan(1)], 1, null, 1],
    ['kein aktiver Plan', [plan(2, true)], 2, null, null],
  ])('%s', (_name, offered, own, last, expected) => {
    expect(pickTarget(offered, own, last)).toBe(expected);
  });
});

describe('sendTransfer', () => {
  const refresh = vi.fn();
  const target = { plan_id: 3, bucket_id: null };

  beforeEach(() => {
    vi.resetAllMocks();
    refresh.mockResolvedValue(undefined);
  });

  it('verschiebt oder kopiert und merkt den Zielplan', async () => {
    vi.mocked(taskApi.moveTask).mockResolvedValue({ id: 7 } as Task);
    vi.mocked(taskApi.copyTask).mockResolvedValue({ id: 8 } as Task);
    expect((await sendTransfer('move', 7, target, refresh)).id).toBe(7);
    expect((await sendTransfer('copy', 7, target, refresh)).id).toBe(8);
    expect(lastTarget()).toBe(3);
    expect(refresh).not.toHaveBeenCalled();
  });

  it.each([
    [new ApiError(404, 'not_found', 'weg'), 1],
    [new ApiError(422, 'plan_archived', 'archiviert'), 1],
    [new ApiError(422, 'too_many_tasks', 'voll'), 0],
  ])('reicht Fehler weiter und lädt nur bei veralteter Planliste neu', async (error, times) => {
    vi.mocked(taskApi.moveTask).mockRejectedValue(error);
    await expect(sendTransfer('move', 7, { plan_id: 9, bucket_id: null }, refresh)).rejects.toBe(error);
    expect(refresh).toHaveBeenCalledTimes(times);
    expect(lastTarget()).not.toBe(9);
  });
});
