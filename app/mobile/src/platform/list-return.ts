import { ListReturnMemory, LIST_RETURN_MAX_DEPTH, LIST_RETURN_MAX_SCROLL, listQuery, listState, readListState, type ListKind, type ListReturn } from '../../../packages/contracts/src/list-navigation';

/** Scope identity is an invalidation key, not an authorization cache. */
export function listOwner(epoch: number, me: { user: { id: string }; authorization_version: number }): string | undefined {
  if (!Number.isSafeInteger(epoch) || epoch < 0 || !me || !me.user || typeof me.user.id !== 'string' || !/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(me.user.id) || !Number.isSafeInteger(me.authorization_version) || me.authorization_version < 0) return;
  return epoch + ':' + me.user.id.toLowerCase() + ':' + me.authorization_version;
}
export function finiteListKind(value: unknown): ListKind | undefined { return value === 'projects' || value === 'requests' ? value : undefined; }
export function listURL(kind: ListKind, state: unknown): string {
  const query = listQuery(kind, state);
  return '/pages/list/index?kind=' + kind + (query ? '&' + query : '');
}
/** The router's params object may lose duplicate keys; prefer an available raw query. */
export function mobileListState(kind: ListKind, params: { state?: unknown }, path?: string): string {
  if (typeof path === 'string' && path.includes('?')) {
    const search = path.slice(path.indexOf('?') + 1);
    if (search.length > 512 || search.includes('#')) return '';
    const query = new URLSearchParams(search);
    let unknownKey = false; query.forEach((_value, key) => { if (key !== 'kind' && key !== 'state') unknownKey = true; });
    if (query.getAll('state').length !== 1 || unknownKey) return '';
    return readListState(kind, new URLSearchParams({ state: query.get('state')! }).toString());
  }
  return typeof params.state === 'string' ? readListState(kind, new URLSearchParams({ state: params.state }).toString()) : '';
}
export function boundedScroll(value: number): number {
  return Number.isFinite(value) ? Math.max(0, Math.min(LIST_RETURN_MAX_SCROLL, Math.round(value))) : 0;
}

/** One live session, four-field numeric/state metadata only; no storage or records. */
export class ListReturnController {
  private memory = new ListReturnMemory();
  private owner: string | undefined;
  private listeners = new Set<() => void>();
  subscribe(listener: () => void) { this.listeners.add(listener); return () => { this.listeners.delete(listener); }; }
  private changed() { for (const listener of this.listeners) listener(); }
  // A one-use in-memory provenance marker. Nothing is added to the detail URL.
  private sourceKind: ListKind | undefined;
  bind(epoch: number, me: { user: { id: string }; authorization_version: number }): string | undefined {
    const owner = listOwner(epoch, me);
    const changed = owner !== this.owner || !owner;
    if (changed) { this.sourceKind = undefined; this.owner = owner; }
    this.memory.bind(owner); if (changed) this.changed();
    return owner;
  }
  current(owner: string | undefined): boolean { return !!owner && owner === this.owner; }
  read(kind: ListKind, owner: string | undefined): ListReturn | undefined { return this.current(owner) ? this.memory.read(kind) : undefined; }
  save(owner: string | undefined, value: ListReturn): void { if (this.current(owner)) this.memory.save(value); }
  arm(kind: ListKind, owner: string | undefined): void { this.sourceKind = this.read(kind, owner) ? kind : undefined; }
  claim(kind: ListKind, owner: string | undefined): ListReturn | undefined {
    if (!this.current(owner) || this.sourceKind !== kind) return;
    this.sourceKind = undefined;
    return this.read(kind, owner);
  }
  forget(kind: ListKind, owner?: string): void {
    if (owner !== undefined && !this.current(owner)) return;
    this.memory.forget(kind); if (this.sourceKind === kind) this.sourceKind = undefined;
  }
  clear(): void { this.owner = undefined; this.sourceKind = undefined; this.memory.clear(); this.changed(); }
}
export const listReturns = new ListReturnController();

export type FreshListPage<T> = { items: T[]; next_cursor: string | null };
export const LIST_READ_ERROR = '暂时无法读取列表，请刷新后重试。';
export class ListReadCancelled extends Error { constructor() { super('此页面的读取已结束。'); } }
/** Always starts at page one. Every later cursor comes exclusively from this new read chain. */
export async function rereadList<T>(options: {
  kind: ListKind; state: string; owner: string; memory: ListReturnController;
  read(cursor?: string): Promise<FreshListPage<T>>; closed(): boolean;
}): Promise<{ list: FreshListPage<T>; depth: number; scroll: number }> {
  const { kind, owner, memory } = options;
  const valid = () => !options.closed() && memory.current(owner);
  const check = () => { if (!valid()) throw new ListReadCancelled(); };
  const saved = memory.read(kind, owner), state = listState(kind, options.state);
  const plan = saved?.state === state ? saved : undefined;
  const targetDepth = Math.min(plan?.depth ?? 1, LIST_RETURN_MAX_DEPTH);
  try {
    check();
    const first = await options.read(); check();
    const items = [...first.items]; let cursor = first.next_cursor, depth = 1;
    const seen = new Set<string>();
    while (depth < targetDepth && cursor) {
      if (seen.has(cursor)) throw new Error(LIST_READ_ERROR);
      seen.add(cursor);
      const page = await options.read(cursor); check();
      items.push(...page.items); cursor = page.next_cursor; depth++;
    }
    return { list: { items, next_cursor: cursor }, depth, scroll: depth === targetDepth ? plan?.scroll ?? 0 : 0 };
  } catch {
    // A hidden or old-owner request may never erase a newer session's metadata.
    if (!valid()) throw new ListReadCancelled();
    memory.forget(kind, owner);
    throw new Error(LIST_READ_ERROR);
  }
}
