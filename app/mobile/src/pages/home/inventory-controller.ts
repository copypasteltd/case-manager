import { checkedInventory, mergeInventory, type InventoryItem, type InventoryKind, type WorkInventory } from '../../../../packages/contracts/src/work-inventory';
import { MobileError, Scope } from '../../platform/session';
import { cancelledRead, changedAuthority, isReadCancellation, scopedRead, systemReadClock, type ReadEnvironment } from './read-lifetime';

export const INVENTORY_LIFETIME_MS = 30000;
export type InventoryPhase = 'initial_loading' | 'ready' | 'paging' | 'expired' | 'error' | 'cancelled';
export interface InventorySnapshot {
  phase: InventoryPhase;
  pages: WorkInventory[];
  items: InventoryItem[];
  error?: unknown;
}
export function inventoryBusy(state: InventorySnapshot) {
  return state.phase === 'initial_loading' || state.phase === 'paging';
}
type Cycle = { scope: Scope; epoch: number; deadline: number; clearTimer(): void };

// Independent of React/Taro: every request and every accepted page belongs to
// one 30-second authority window. Paging never extends that window.
export class InventoryController {
  private state: InventorySnapshot = { phase: 'cancelled', pages: [], items: [] };
  private listeners = new Set<() => void>();
  private cycle?: Cycle;
  private active = false;
  private unsubscribe?: () => void;
  private clock;
  private createScope;
  constructor(readonly kind: InventoryKind, private environment: ReadEnvironment) {
    this.clock = environment.clock ?? systemReadClock;
    this.createScope = environment.createScope ?? (() => new Scope());
  }
  getSnapshot = () => this.state;
  subscribe = (listener: () => void) => { this.listeners.add(listener); return () => { this.listeners.delete(listener); }; };
  private publish(phase: InventoryPhase, pages: WorkInventory[] = [], items: InventoryItem[] = [], error?: unknown) {
    this.state = { phase, pages, items, error };
    for (const listener of this.listeners) listener();
  }
  private stop(phase: InventoryPhase, error?: unknown) {
    const cycle = this.cycle; this.cycle = undefined;
    cycle?.clearTimer();
    this.publish(phase, [], [], error);
    if (cycle && !cycle.scope.closed) cycle.scope.close();
  }
  private current(cycle: Cycle) {
    if (!this.active || this.cycle !== cycle) return false;
    const client = this.environment.client;
    if (!client.authenticated || client.epoch !== cycle.epoch) { this.stop('error', changedAuthority()); return false; }
    if (this.clock.now() >= cycle.deadline) { this.expire(cycle); return false; }
    if (cycle.scope.closed) { this.stop('cancelled', cancelledRead()); return false; }
    return true;
  }
  private expire(cycle: Cycle) {
    if (this.cycle === cycle) this.stop('expired', new MobileError('INVENTORY_EXPIRED', '已满30秒，旧列表已收起；请从首页重新核对当前待办。'));
  }
  show() {
    if (this.active) return Promise.resolve();
    this.active = true;
    this.unsubscribe = this.environment.client.subscribe(() => {
      const cycle = this.cycle;
      if (cycle && (!this.environment.client.authenticated || this.environment.client.epoch !== cycle.epoch)) this.stop('error', changedAuthority());
    });
    return this.reset();
  }
  hide() {
    this.active = false;
    this.unsubscribe?.(); this.unsubscribe = undefined;
    this.stop('cancelled', cancelledRead());
  }
  dispose() { this.hide(); this.listeners.clear(); }
  cancel() { if (this.active) this.stop('cancelled', cancelledRead()); }
  async reset() {
    if (!this.active) return;
    this.stop('initial_loading');
    const client = this.environment.client;
    if (!client.authenticated) { this.stop('error', new MobileError('LOGIN_REQUIRED', '请重新登录工作空间。')); return; }
    const cycle: Cycle = { scope: this.createScope(), epoch: client.epoch, deadline: this.clock.now() + INVENTORY_LIFETIME_MS, clearTimer: () => {} };
    this.cycle = cycle;
    cycle.scope.own(() => {
      if (this.cycle !== cycle) return;
      // A scoped body may reach its actual deadline before a backgrounded timer.
      // Preserve expiry as the terminal reason instead of overwriting it with cancel.
      if (this.clock.now() >= cycle.deadline) this.expire(cycle);
      else this.stop('cancelled', cancelledRead());
    });
    cycle.clearTimer = this.clock.schedule(() => this.expire(cycle), INVENTORY_LIFETIME_MS);
    await this.readPage(cycle);
  }
  async more() {
    const cycle = this.cycle;
    if (!cycle || !this.current(cycle) || this.state.phase !== 'ready') return;
    const cursor = this.state.pages[this.state.pages.length - 1]?.next_cursor;
    if (!cursor) return;
    this.publish('paging', this.state.pages, this.state.items);
    await this.readPage(cycle, cursor);
  }
  private async readPage(cycle: Cycle, cursor?: string) {
    if (!this.current(cycle)) return;
    try {
      const path = '/dashboard/work-items/' + this.kind + '?limit=20' + (cursor ? '&cursor=' + encodeURIComponent(cursor) : '');
      const value = await scopedRead(cycle.scope, () => this.environment.client.request<WorkInventory>(path, { scope: cycle.scope }), this.clock, cycle.deadline - this.clock.now());
      if (!this.current(cycle)) return;
      const page = checkedInventory(value, this.kind);
      const pages = cursor ? [...this.state.pages, page] : [page];
      const items = mergeInventory(pages, this.kind);
      if (this.current(cycle)) this.publish('ready', pages, items);
    } catch (error) {
      if (!this.current(cycle)) return;
      this.stop(isReadCancellation(error) ? 'cancelled' : 'error', error);
    }
  }
}
