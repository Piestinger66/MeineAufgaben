// API für die Ansicht „Meine Aufgaben“: offene Aufgaben aller aktiven Pläne.
import type { Task } from '../types';
import { request } from './client';

export const listMyTasks = (): Promise<Task[]> => request('GET', '/my-tasks');
