/** Finite list navigation metadata only: never records, opaque cursors, prose or authority. */
export type ListKind = 'projects' | 'requests';
export const listStates = { projects: ['', 'draft', 'active', 'on_hold', 'closing', 'archived', 'cancelled'], requests: ['', 'draft', 'in_review', 'approved', 'returned', 'rejected', 'withdrawn'] } as const;
export const LIST_RETURN_MAX_DEPTH = 5, LIST_RETURN_MAX_SCROLL = 100000;
export type ListReturn = { kind: ListKind; state: string; depth: number; scroll: number };
export function listState(kind: ListKind, value: unknown): string {
  return Object.prototype.hasOwnProperty.call(listStates, kind) && typeof value === 'string' && (listStates[kind] as readonly string[]).includes(value) ? value : '';
}
/** Read only a bounded, unique state; q and all other prose are never returned or persisted. */
export function readListState(kind: ListKind, search: string): string {
  if (typeof search !== 'string' || search.length > 512) return '';
  const query = new URLSearchParams(search);
  let unknown = false; query.forEach((_value, key) => { if (key !== 'state') unknown = true; });
  if (query.getAll('state').length !== 1 || unknown) return '';
  return listState(kind, query.get('state'));
}
export function listQuery(kind: ListKind, value: unknown): string {
  const state = listState(kind, value);
  return state ? new URLSearchParams({ state }).toString() : '';
}
export function listReturnMetadata(kind: ListKind, input: unknown): ListReturn | undefined {
  if (!Object.prototype.hasOwnProperty.call(listStates, kind) || !input || typeof input !== 'object' || Array.isArray(input)) return;
  const row = input as Record<string, unknown>;
  if (Object.keys(row).sort().join(',') !== 'depth,kind,scroll,state' || row.kind !== kind || typeof row.state !== 'string' || listState(kind, row.state) !== row.state
    || !Number.isSafeInteger(row.depth) || (row.depth as number) < 1 || (row.depth as number) > LIST_RETURN_MAX_DEPTH
    || !Number.isSafeInteger(row.scroll) || (row.scroll as number) < 0 || (row.scroll as number) > LIST_RETURN_MAX_SCROLL) return;
  return { kind, state: row.state, depth: row.depth as number, scroll: row.scroll as number };
}
/** A single live-session store; caller must bind only after a fresh /me and clear on invalidation. */
export class ListReturnMemory {
  private owner: string | undefined;
  private values = new Map<ListKind, ListReturn>();
  bind(owner: string | undefined) {
    if (owner !== this.owner || !owner) { this.values.clear(); this.owner = owner; }
  }
  save(value: ListReturn) {
    const checked = listReturnMetadata(value.kind, value);
    if (this.owner && checked) this.values.set(checked.kind, checked);
  }
  read(kind: ListKind): ListReturn | undefined {
    const value = this.values.get(kind);
    return value ? { ...value } : undefined;
  }
  forget(kind: ListKind) { this.values.delete(kind); }
  clear() { this.owner = undefined; this.values.clear(); }
}
