import { Scope, type Schemas } from '../../platform/session';
import { workbenchKinds } from '../../../../packages/contracts/src/workbench';
import { followupKinds } from '../../../../packages/contracts/src/followups';
import type { WorkInventory } from '../../../../packages/contracts/src/work-inventory';
import type { HomeValues } from './home-controller';
import type { ReadClient, ReadClock } from './read-lifetime';

export const id = (value: number) => '00000000-0000-4000-8000-' + String(value).padStart(12, '0');
export const asOf = '2026-12-01T00:00:00Z';
export class FakeClock implements ReadClock {
  private time = Date.parse(asOf);
  private sequence = 0;
  private tasks = new Map<number, { at: number; run(): void }>();
  now = () => this.time;
  schedule = (run: () => void, delay: number) => {
    const sequence = ++this.sequence;
    this.tasks.set(sequence, { at: this.time + delay, run });
    return () => { this.tasks.delete(sequence); };
  };
  get pendingTimers() { return this.tasks.size; }
  advance(milliseconds: number) {
    const end = this.time + milliseconds;
    for (;;) {
      const next = [...this.tasks].filter(([, task]) => task.at <= end).sort((a, b) => a[1].at - b[1].at || a[0] - b[0])[0];
      if (!next) break;
      this.time = next[1].at; this.tasks.delete(next[0]); next[1].run();
    }
    this.time = end;
  }
  elapseWithoutTimers(milliseconds: number) { this.time += milliseconds; }
}
export interface PendingRead {
  path: string;
  scope?: Scope;
  aborts: number;
  resolve(value: unknown): void;
  reject(error: unknown): void;
}
// Intentionally ignores abort: these controllers must settle/hide old data even
// if the platform transport does not reject or a reply arrives after cancellation.
export class FakeReadClient implements ReadClient {
  authenticated = true;
  epoch = 1;
  pending: PendingRead[] = [];
  scopes: Scope[] = [];
  private listeners = new Set<() => void>();
  subscribe = (listener: () => void) => { this.listeners.add(listener); return () => { this.listeners.delete(listener); }; };
  get listenerCount() { return this.listeners.size; }
  notify() { for (const listener of this.listeners) listener(); }
  change(epoch: number, authenticated = true) { this.epoch = epoch; this.authenticated = authenticated; this.notify(); }
  createScope = () => { const scope = new Scope(); this.scopes.push(scope); return scope; };
  request<T>(path: string, options: Parameters<ReadClient['request']>[1] = {}): Promise<T> {
    let resolve!: (value: unknown) => void, reject!: (error: unknown) => void;
    const promise = new Promise<unknown>((accept, fail) => { resolve = accept; reject = fail; });
    const entry: PendingRead = { path, scope: options.scope, aborts: 0, resolve, reject };
    const release = options.scope?.own(() => { entry.aborts++; });
    void promise.then(() => release?.(), () => release?.());
    this.pending.push(entry);
    return promise as Promise<T>;
  }
  latest(path: string) {
    const entry = [...this.pending].reverse().find(read => read.path === path);
    if (!entry) throw new Error('Fixture expected request: ' + path);
    return entry;
  }
}
export async function flushReads() { for (let i = 0; i < 12; i++) await Promise.resolve(); }
export function meFixture(clock: ReadClock, change: Partial<Schemas['Me']> = {}): Schemas['Me'] {
  return { user: { id: id(10), version: 1, display_name: '合成经办人', status: 'active' }, actions: ['project.read', 'request.read'], authorization_version: 1,
    session_expires_at: new Date(clock.now() + 3600000).toISOString(), mfa_verified_at: null, ...change };
}
export function homeValues(): HomeValues {
  return {
    dashboard: { as_of: asOf, active_projects: 2, my_open_tasks: 0, my_overdue_tasks: 0, participating_tasks: 0, unassigned_tasks: 0, tasks: [] },
    notifications: { as_of: asOf, unread_count: 2, attention_count: 1, count_complete: true },
    business: { as_of: asOf, business_date: '2026-12-01', contract_through: '2026-12-31', contract_timezone: 'Asia/Hong_Kong', scope: 'my_readable_work', groups: workbenchKinds.map(kind => ({ kind, count: 0, has_more: false, items: [] })) },
    followups: { as_of: asOf, scope: 'my_readable_followups', groups: followupKinds.map(kind => ({ kind, count: 0, has_more: false, items: [] })) },
  };
}
export const homePaths = { dashboard: '/dashboard', notifications: '/notifications/summary', business: '/dashboard/business', followups: '/dashboard/followups' } as const;
export function inventoryPage(change: Partial<WorkInventory> = {}): WorkInventory {
  return { kind: 'my_tasks', scope: 'my_readable_inventory', as_of: asOf, basis_sha256: 'a'.repeat(64), count: 2, next_cursor: 'page-two',
    items: [{ id: id(3), project_id: id(1), revision_id: null, related_id: null, version: 1, title: '合成当前任务', state: 'todo', updated_at: asOf, due_on: null }], ...change };
}
export function inventoryTail(): WorkInventory {
  const first = inventoryPage();
  return { ...first, next_cursor: null, items: [{ ...first.items[0], id: id(2), title: '合成后续任务' }] };
}
