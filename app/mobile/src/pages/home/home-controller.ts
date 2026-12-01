import { checkedWorkbench, type WorkbenchSummary } from '../../../../packages/contracts/src/workbench';
import { checkedFollowups, type FollowupSummary } from '../../../../packages/contracts/src/followups';
import { MobileError, Scope, type Schemas } from '../../platform/session';
import { cancelledRead, changedAuthority, isAuthorityError, isReadCancellation, scopedRead, systemReadClock, type ReadEnvironment } from './read-lifetime';

export interface HomeValues {
  dashboard: Schemas['Dashboard'];
  notifications: Schemas['NotificationSummary'];
  business: WorkbenchSummary;
  followups: FollowupSummary;
}
export const homeSections = ['dashboard', 'notifications', 'business', 'followups'] as const;
export type HomeSection = typeof homeSections[number];
export interface HomeSectionState<T> { phase: 'idle' | 'loading' | 'ready' | 'error' | 'cancelled'; value?: T; error?: unknown }
export type HomeSections = { [K in HomeSection]: HomeSectionState<HomeValues[K]> };
export interface HomeSnapshot {
  phase: 'checking' | 'ready' | 'error' | 'cancelled';
  me?: Schemas['Me'];
  sections: HomeSections;
  error?: unknown;
  checking?: HomeSection;
  revision: number;
}
type Cycle = { scope: Scope; epoch: number; authority?: string; clearExpiry(): void };
const emptySections = (): HomeSections => ({ dashboard: { phase: 'idle' }, notifications: { phase: 'idle' }, business: { phase: 'idle' }, followups: { phase: 'idle' } });
const paths: Record<HomeSection, string> = { dashboard: '/dashboard', notifications: '/notifications/summary', business: '/dashboard/business', followups: '/dashboard/followups' };
const count = (value: unknown) => Number.isSafeInteger(value) && (value as number) >= 0;
const dated = (value: unknown) => typeof value === 'string' && Number.isFinite(Date.parse(value));
function checkedMe(me: Schemas['Me'], now: number) {
  if (!me || !me.user || typeof me.user.id !== 'string' || !me.user.id || typeof me.user.display_name !== 'string' ||
    !Array.isArray(me.actions) || me.actions.some(action => typeof action !== 'string') ||
    !Number.isSafeInteger(me.authorization_version) || me.authorization_version < 1 || !dated(me.session_expires_at)) {
    throw new MobileError('INVALID_RESPONSE', '当前权限资料未能核实，请重新读取工作台。');
  }
  if (Date.parse(me.session_expires_at) <= now) throw new MobileError('SESSION_CHANGED', '当前会话已到期，请重新登录。');
  return me;
}
function authority(me: Schemas['Me'], epoch: number) {
  return JSON.stringify([epoch, me.user.id, me.authorization_version, [...new Set(me.actions)].sort()]);
}
function checkedSection<K extends HomeSection>(key: K, value: HomeValues[K]): HomeValues[K] {
  if (key === 'business') return checkedWorkbench(value as WorkbenchSummary) as HomeValues[K];
  if (key === 'followups') return checkedFollowups(value as FollowupSummary) as HomeValues[K];
  if (key === 'dashboard') {
    const dashboard = value as Schemas['Dashboard'];
    if (!dashboard || !dated(dashboard.as_of) || !count(dashboard.active_projects) || !count(dashboard.my_open_tasks) || !count(dashboard.my_overdue_tasks) ||
      (dashboard.participating_tasks !== undefined && !count(dashboard.participating_tasks)) || (dashboard.unassigned_tasks !== undefined && !count(dashboard.unassigned_tasks)) || !Array.isArray(dashboard.tasks)) {
      throw new MobileError('INVALID_RESPONSE', '任务概览尚未核实，请重新读取此区域。');
    }
  } else {
    const notifications = value as Schemas['NotificationSummary'];
    if (!notifications || !dated(notifications.as_of) || !count(notifications.unread_count) || !count(notifications.attention_count) || typeof notifications.count_complete !== 'boolean') {
      throw new MobileError('INVALID_RESPONSE', '通知摘要尚未核实，请重新读取此区域。');
    }
  }
  return value;
}

// /me is a common authority gate, never an optional section. Only ordinary GET
// failures are isolated; a permission/session error invalidates every section.
export class HomeController {
  private state: HomeSnapshot = { phase: 'cancelled', sections: emptySections(), revision: 0 };
  private listeners = new Set<() => void>();
  private cycle?: Cycle;
  private flights: Partial<Record<HomeSection, Scope>> = {};
  private active = false;
  private unsubscribe?: () => void;
  private clock;
  private createScope;
  constructor(private environment: ReadEnvironment) {
    this.clock = environment.clock ?? systemReadClock;
    this.createScope = environment.createScope ?? (() => new Scope());
  }
  getSnapshot = () => this.state;
  subscribe = (listener: () => void) => { this.listeners.add(listener); return () => { this.listeners.delete(listener); }; };
  private publish(value: HomeSnapshot) { this.state = value; for (const listener of this.listeners) listener(); }
  private section<K extends HomeSection>(key: K, value: HomeSectionState<HomeValues[K]>) {
    this.publish({ ...this.state, sections: { ...this.state.sections, [key]: value } });
  }
  private stop(phase: HomeSnapshot['phase'], error?: unknown) {
    const cycle = this.cycle; this.cycle = undefined; this.flights = {};
    cycle?.clearExpiry();
    this.publish({ phase, error, sections: emptySections(), revision: this.state.revision + 1 });
    if (cycle && !cycle.scope.closed) cycle.scope.close();
  }
  private current(cycle: Cycle) {
    if (!this.active || this.cycle !== cycle) return false;
    if (!this.environment.client.authenticated || this.environment.client.epoch !== cycle.epoch) { this.stop('error', changedAuthority()); return false; }
    if (cycle.scope.closed) { this.stop('cancelled', cancelledRead()); return false; }
    if (this.state.me && Date.parse(this.state.me.session_expires_at) <= this.clock.now()) { this.stop('error', changedAuthority()); return false; }
    return true;
  }
  private bindMe(cycle: Cycle, me: Schemas['Me']) {
    const key = authority(me, cycle.epoch);
    if (cycle.authority && cycle.authority !== key) { this.stop('error', changedAuthority()); return false; }
    cycle.authority = key;
    cycle.clearExpiry();
    cycle.clearExpiry = this.clock.schedule(() => {
      if (this.cycle === cycle) this.stop('error', new MobileError('SESSION_CHANGED', '会话已到期；旧工作台资料已收起，请重新登录。'));
    }, Math.min(Date.parse(me.session_expires_at) - this.clock.now(), 2147483647));
    return true;
  }
  private async readMe(cycle: Cycle) {
    const scope = this.createScope(), release = cycle.scope.own(() => scope.close());
    try {
      return checkedMe(await scopedRead(scope, () => this.environment.client.request<Schemas['Me']>('/me', { scope }), this.clock), this.clock.now());
    } finally { release(); scope.close(); }
  }
  show() {
    if (this.active) return Promise.resolve();
    this.active = true;
    this.unsubscribe = this.environment.client.subscribe(() => {
      const cycle = this.cycle;
      if (cycle && (!this.environment.client.authenticated || this.environment.client.epoch !== cycle.epoch)) this.stop('error', changedAuthority());
    });
    return this.reload();
  }
  hide() {
    this.active = false;
    this.unsubscribe?.(); this.unsubscribe = undefined;
    this.stop('cancelled', cancelledRead());
  }
  dispose() { this.hide(); this.listeners.clear(); }
  cancelGate() { if (this.active) this.stop('cancelled', cancelledRead()); }
  async reload() {
    if (!this.active) return;
    this.stop('checking');
    const client = this.environment.client;
    if (!client.authenticated) { this.stop('error', new MobileError('LOGIN_REQUIRED', '请重新登录工作空间。')); return; }
    const cycle: Cycle = { scope: this.createScope(), epoch: client.epoch, clearExpiry: () => {} };
    this.cycle = cycle;
    cycle.scope.own(() => { if (this.cycle === cycle) this.stop('cancelled', cancelledRead()); });
    try {
      const me = await this.readMe(cycle);
      if (!this.current(cycle) || !this.bindMe(cycle, me)) return;
      this.publish({ ...this.state, phase: 'ready', me, error: undefined });
      await Promise.all(homeSections.map(key => this.readSection(cycle, key)));
    } catch (error) {
      if (this.cycle === cycle && this.active) this.stop(isReadCancellation(error) ? 'cancelled' : 'error', error);
    }
  }
  async retry(key: HomeSection) {
    const cycle = this.cycle;
    if (!cycle || !this.current(cycle) || this.state.phase !== 'ready' || this.state.checking || this.state.sections[key].phase === 'loading') return;
    this.publish({ ...this.state, checking: key });
    const scope = this.createScope(), release = cycle.scope.own(() => scope.close());
    try {
      // A retry does not inherit authority merely from an earlier successful
      // card. Compare a fresh /me before retrying this one read-only endpoint.
      const me = checkedMe(await scopedRead(scope, () => this.environment.client.request<Schemas['Me']>('/me', { scope }), this.clock), this.clock.now());
      if (!this.current(cycle) || !this.bindMe(cycle, me)) return;
      this.publish({ ...this.state, me, checking: undefined });
      await this.readSection(cycle, key);
    } catch (error) {
      if (this.current(cycle)) this.stop(isReadCancellation(error) ? 'cancelled' : 'error', error);
    } finally { release(); scope.close(); }
  }
  cancel(key: HomeSection) {
    const scope = this.flights[key];
    if (!scope) return;
    delete this.flights[key];
    this.section(key, { phase: 'cancelled', error: cancelledRead() });
    scope.close();
  }
  private async readSection<K extends HomeSection>(cycle: Cycle, key: K) {
    if (!this.current(cycle)) return;
    const scope = this.createScope();
    this.flights[key] = scope;
    const release = cycle.scope.own(() => scope.close());
    scope.own(() => {
      if (this.flights[key] === scope && this.current(cycle)) this.section(key, { phase: 'cancelled', error: cancelledRead() });
    });
    this.section(key, { phase: 'loading' });
    try {
      const raw = await scopedRead(scope, () => this.environment.client.request<HomeValues[K]>(paths[key], { scope }), this.clock);
      if (!this.current(cycle) || this.flights[key] !== scope || scope.closed) return;
      this.section(key, { phase: 'ready', value: checkedSection(key, raw) });
    } catch (error) {
      if (!this.current(cycle) || this.flights[key] !== scope) return;
      if (isAuthorityError(error)) { this.stop('error', error); return; }
      this.section(key, { phase: isReadCancellation(error) ? 'cancelled' : 'error', error });
    } finally {
      if (this.flights[key] === scope) delete this.flights[key];
      release(); scope.close();
    }
  }
}
