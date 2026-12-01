// Only reconciliation metadata lives here, in this tab's memory. Never persist
// request bodies, evidence, credentials, MFA acknowledgements or receipts.
export type FinanceRevisionBasis = Readonly<{ id: string; version: number; revision: string; hash: string }>;
export function financeRevisionBasis(value: { id: string; version: number; current_revision_id: string; content_hash: string }): FinanceRevisionBasis { return { id: value.id, version: value.version, revision: value.current_revision_id, hash: value.content_hash }; }
function validRevision(v: FinanceRevisionBasis) { const uuid = /^[a-f0-9]{8}-[a-f0-9]{4}-[1-8][a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/i; return uuid.test(v.id) && Number.isSafeInteger(v.version) && v.version > 0 && uuid.test(v.revision) && /^[a-f0-9]{64}$/.test(v.hash); }
export function financeConfirmationGuard(attempt: Pick<FinanceAttempt, 'current'>, currentSession: () => boolean) { return () => attempt.current() && currentSession(); }
export type FinanceIntentState = 'pending' | 'unknown' | 'confirmed' | 'blocked' | 'rejected';
export type FinanceIntent = Readonly<{
  source: string; commandKey: string; basis: string; path: string; method: 'POST' | 'PATCH';
  state: FinanceIntentState; resultPath?: string; requestID?: string; confirmedBasis?: FinanceRevisionBasis;
}>;
type Entry = { authority: string; view: FinanceIntent; controller: AbortController; attached: boolean };
export type FinanceAttempt = {
  readonly key: string; readonly signal: AbortSignal;
  current(): boolean; confirm(resultPath: string, basis?: FinanceRevisionBasis): boolean;
  fail(state: 'unknown' | 'blocked' | 'rejected', requestID?: string): void;
  detach(): void;
};
export class FinanceIntentController {
  private entries = new Map<string, Entry>();
  private listeners = new Set<() => void>();
  constructor(private readonly key: () => string = () => crypto.randomUUID()) {}
  subscribe = (listener: () => void) => { this.listeners.add(listener); return () => { this.listeners.delete(listener); }; };
  private emit() { this.listeners.forEach(listener => listener()); }
  private slot(authority: string, scope: string) { return JSON.stringify([authority, scope]); }
  get(authority: string, scope: string): FinanceIntent | undefined { return this.entries.get(this.slot(authority, scope))?.view; }
  canClose(authority: string, scope: string): boolean { return this.get(authority, scope)?.state !== 'pending'; }
  begin(authority: string, scope: string, metadata: Pick<FinanceIntent, 'source' | 'basis' | 'path' | 'method'>): FinanceAttempt {
    const slot = this.slot(authority, scope), before = this.entries.get(slot);
    if (!authority || !scope || before && before.view.state !== 'rejected') throw new Error('请先核对原来源和命令，不能重复登记此财务意图。');
    const entry: Entry = { authority, view: Object.freeze({ source: metadata.source.trim(), basis: metadata.basis, path: metadata.path, method: metadata.method, commandKey: this.key(), state: 'pending' }), controller: new AbortController(), attached: true };
    this.entries.set(slot, entry); this.emit();
    const current = () => this.entries.get(slot) === entry && entry.attached;
    const update = (patch: Partial<FinanceIntent>) => { entry.view = Object.freeze({ ...entry.view, ...patch }); this.emit(); };
    return {
      key: entry.view.commandKey, signal: entry.controller.signal, current,
      confirm: (resultPath, basis) => { if (!current() || entry.view.state !== 'pending' || basis && !validRevision(basis)) return false; update({ state: 'confirmed', resultPath, ...(basis ? { confirmedBasis: Object.freeze({ id: basis.id, version: basis.version, revision: basis.revision, hash: basis.hash }) } : {}) }); return true; },
      fail: (state, requestID) => { if (current() && entry.view.state === 'pending') update({ state, ...(requestID ? { requestID } : {}) }); },
      detach: () => {
        if (!current()) return;
        entry.attached = false;
        // Leaving a page is not proof that a dispatched write rolled back.
        if (entry.view.state === 'pending') update({ state: 'unknown' });
        entry.controller.abort();
      },
    };
  }
  startAnother(authority: string, scope: string): boolean {
    const slot = this.slot(authority, scope), entry = this.entries.get(slot);
    if (scope.startsWith('cost-edit:') || entry?.view.state !== 'confirmed') return false;
    entry.attached = false; this.entries.delete(slot); this.emit(); return true;
  }
  canStartRevision(authority: string, scope: string, fresh: FinanceRevisionBasis, key: string): boolean {
    const value = this.get(authority, scope), confirmed = value?.confirmedBasis;
    return scope === 'cost-edit:' + fresh.id && validRevision(fresh) && value?.state === 'confirmed' && value.commandKey === key && Boolean(confirmed && confirmed.id === fresh.id && confirmed.version === fresh.version && confirmed.revision === fresh.revision && confirmed.hash === fresh.hash);
  }
  startRevision(authority: string, scope: string, fresh: FinanceRevisionBasis, key: string): boolean {
    if (!this.canStartRevision(authority, scope, fresh, key)) return false;
    const slot = this.slot(authority, scope), entry = this.entries.get(slot)!;
    entry.attached = false; this.entries.delete(slot); entry.controller.abort(); this.emit(); return true;
  }
  suspend(authority?: string) {
    for (const entry of this.entries.values()) if (!authority || entry.authority === authority) {
      entry.attached = false;
      if (entry.view.state === 'pending') entry.view = Object.freeze({ ...entry.view, state: 'unknown' });
      entry.controller.abort();
    }
    this.emit();
  }
  clear(authority?: string) {
    for (const [slot, entry] of this.entries) if (!authority || entry.authority === authority) {
      entry.attached = false; this.entries.delete(slot); entry.controller.abort();
    }
    this.emit();
  }
}
export function bindFinanceIntentSession(controller: FinanceIntentController, events: Pick<EventTarget, 'addEventListener' | 'removeEventListener'>) {
  const clear = () => controller.clear(), suspend = () => controller.suspend();
  for (const name of ['cp:session-expired', 'cp:session-epoch']) events.addEventListener(name, clear);
  events.addEventListener('pagehide', suspend);
  return () => { for (const name of ['cp:session-expired', 'cp:session-epoch']) events.removeEventListener(name, clear); events.removeEventListener('pagehide', suspend); };
}
export const financeIntents = new FinanceIntentController();
if (typeof window !== 'undefined') bindFinanceIntentSession(financeIntents, window);
