import { useEffect, useMemo, useRef, useState, type MouseEvent } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { useInfiniteQuery, useQueryClient } from '@tanstack/react-query';
import { ListReturnMemory, LIST_RETURN_MAX_DEPTH, LIST_RETURN_MAX_SCROLL, listQuery, listReturnMetadata, listState, readListState, type ListKind, type ListReturn } from '@copypaste/contracts/list-navigation';
import { api, ApiError, getSessionEpoch, type Me, type Page } from './api';

export { LIST_RETURN_MAX_DEPTH, listQuery, listReturnMetadata, readListState };
export type { ListKind, ListReturn };
const MAX_LIVE_ENTRIES = 32;

export function listPath(kind: ListKind, state: unknown = ''): string {
  const query = listQuery(kind, state);
  return '/' + kind + (query ? '?' + query : '');
}
const sameMetadata = (left: ListReturn, right: ListReturn) => left.kind === right.kind && left.state === right.state && left.depth === right.depth && left.scroll === right.scroll;

/** History keys index numbers only. This is a live RAM index, not a business-data or cursor cache. */
export class WebListReturnController {
  private memory = new ListReturnMemory();
  private owner: string | undefined;
  private entries = new Map<string, ListReturn>();
  private version = 0;
  get revision() { return this.version; }
  bind(owner: string | undefined) {
    if (!owner || owner !== this.owner) { this.entries.clear(); this.version++; }
    this.owner = owner; this.memory.bind(owner);
  }
  clear() { this.bind(undefined); }
  isBound(owner: string) { return !!owner && this.owner === owner; }
  forget(kind: ListKind) {
    this.memory.forget(kind);
    for (const [key, value] of this.entries) if (value.kind === kind) this.entries.delete(key);
  }
  remember(entry: string, input: ListReturn): ListReturn | undefined {
    const value = listReturnMetadata(input.kind, input);
    if (!this.owner || !value || !entry || entry.length > 128) return;
    this.memory.save(value); this.entries.delete(entry); this.entries.set(entry, value);
    while (this.entries.size > MAX_LIVE_ENTRIES) this.entries.delete(this.entries.keys().next().value!);
    return { ...value };
  }
  source(kind: ListKind, input: unknown): ListReturn | undefined {
    const value = listReturnMetadata(kind, input);
    if (!this.owner || !value) return;
    const known = this.memory.read(kind);
    if ((known && sameMetadata(known, value)) || [...this.entries.values()].some(item => sameMetadata(item, value))) return value;
  }
  restore(kind: ListKind, state: string, entry: string, input: unknown): ListReturn | undefined {
    if (!this.owner) return;
    const value = this.entries.get(entry) ?? this.source(kind, input);
    return value?.kind === kind && value.state === state ? { ...value } : undefined;
  }
  backlink(kind: ListKind, input: unknown): { to: string; state: ListReturn | null } {
    const value = this.source(kind, input);
    return { to: listPath(kind, value?.state), state: value ?? null };
  }
}
export const webListReturns = new WebListReturnController();
export function listNavigationOwner(me: Me, sessionEpoch = getSessionEpoch()): string {
  return JSON.stringify([sessionEpoch, me.user.id, me.authorization_version]);
}
export function bindListNavigationIdentity(me: Me) { webListReturns.bind(listNavigationOwner(me)); }
export function clearListNavigation() { webListReturns.clear(); }

/** The gate is also used by fixtures: identity must precede every new list lifetime. */
export async function freshListGate(options: {
  expectedOwner: string; readMe: () => Promise<Me>; sessionEpoch: () => number;
  controller: WebListReturnController; invalidated: () => void; stillCurrent?: () => boolean;
}): Promise<void> {
  const revision = options.controller.revision;
  const fresh = await options.readMe();
  if (revision !== options.controller.revision || options.stillCurrent?.() === false) throw new DOMException('List lifetime ended', 'AbortError');
  if (listNavigationOwner(fresh, options.sessionEpoch()) !== options.expectedOwner) {
    options.controller.clear(); options.invalidated();
    throw new ApiError(409, 'LIST_IDENTITY_CHANGED', '会话或授权已变化，请重新读取当前列表。', '');
  }
  options.controller.bind(options.expectedOwner);
}

/** Only newly returned cursors are accepted. Nothing here writes a cursor to return memory. */
export async function readListReturnPages<T>(depth: number, read: (cursor: string) => Promise<Page<T>>): Promise<Page<T>[]> {
  const limit = Number.isSafeInteger(depth) && depth >= 1 && depth <= LIST_RETURN_MAX_DEPTH ? depth : 1;
  const pages: Page<T>[] = [];
  let cursor = '';
  for (let index = 0; index < limit; index++) {
    const page = await read(cursor); pages.push(page);
    if (!page.next_cursor) break;
    cursor = page.next_cursor;
  }
  return pages;
}

/** Called only after the fresh authorized batch completed and rendered. */
export function restoreListScroll(value: ListReturn | undefined, observedDepth: number, apply: (top: number) => void) {
  const checked = value && listReturnMetadata(value.kind, value);
  apply(checked && observedDepth >= checked.depth ? checked.scroll : 0);
}

export function useListBacklink(kind: ListKind) {
  const location = useLocation();
  return webListReturns.backlink(kind, location.state);
}
let nextLifetime = 0;
export function visibleListItems<T>(pages: Page<T>[] | undefined, pending: boolean, error: unknown): T[] {
  return pending || error ? [] : pages?.flatMap(page => page.items) ?? [];
}

/**
 * BrowserRouter navigation is synchronous, not a Taro Promise. Each mount / POP /
 * forward / filter / q change gets a distinct query key and starts at cursor ''.
 * The initial query gates on fresh /me, then sequentially reads at most five pages.
 * Manual load-more remains ordinary API pagination; returning from >5 pages starts
 * at the first five with scroll zero. gcTime:0 makes q and cursor data page-local.
 */
export function useAuthorizedList<T>(kind: ListKind, me: Me, readPage: (state: string, q: string, cursor: string, signal: AbortSignal) => Promise<Page<T>>, allowed = true) {
  const location = useLocation(), navigate = useNavigate(), cache = useQueryClient();
  const state = readListState(kind, location.search), canonical = listPath(kind, state);
  const cleanURL = location.pathname + location.search === canonical && !location.hash;
  const [search, setSearch] = useState(''), [q, setQ] = useState(''), [retry, setRetry] = useState(0);
  const owner = listNavigationOwner(me);
  const scope = useMemo(() => ({
    id: ++nextLifetime, owner, revision: webListReturns.revision,
    restore: q ? undefined : webListReturns.restore(kind, state, location.key, location.state),
  }), [kind, owner, location.key, location.search, state, q, retry]);
  const live = useRef(scope); live.current = scope;
  const read = useRef(readPage); read.current = readPage;
  const query = useInfiniteQuery({
    queryKey: [kind, 'navigation174', scope.id, state, q], initialPageParam: '',
    enabled: allowed && cleanURL, gcTime: 0, staleTime: 0, retry: false,
    queryFn: async ({ pageParam, signal }) => {
      const initial = !pageParam;
      if (initial) await freshListGate({ expectedOwner: owner, readMe: () => api<Me>('/me', { signal }), sessionEpoch: getSessionEpoch, controller: webListReturns, stillCurrent: () => !signal.aborted && live.current.id === scope.id && webListReturns.revision === scope.revision, invalidated: () => { void cache.invalidateQueries({ queryKey: ['me'] }); } });
      if (initial) scope.revision = webListReturns.revision;
      signal.throwIfAborted();
      if (live.current.id !== scope.id || !webListReturns.isBound(owner)) throw new DOMException('List lifetime ended', 'AbortError');
      const freshPage = async (cursor: string) => {
        signal.throwIfAborted();
        if (live.current.id !== scope.id || webListReturns.revision !== scope.revision || !webListReturns.isBound(owner)) throw new DOMException('List lifetime ended', 'AbortError');
        const page = await read.current(state, q, cursor, signal);
        signal.throwIfAborted();
        if (live.current.id !== scope.id || webListReturns.revision !== scope.revision || !webListReturns.isBound(owner)) throw new DOMException('List lifetime ended', 'AbortError');
        return page;
      };
      if (!initial) return freshPage(pageParam);
      const pages = await readListReturnPages<T>(scope.restore?.depth ?? 1, freshPage);
      // The initial batch uses only fresh cursor results; seed the infinite-query
      // pages as one bounded batch, leaving subsequent load-more cursors ephemeral.
      return { items: pages.flatMap(page => page.items), next_cursor: pages.at(-1)?.next_cursor ?? null, restoredDepth: pages.length };
    },
    getNextPageParam: last => last.next_cursor ?? undefined,
  });
  const depth = (query.data?.pages[0] && 'restoredDepth' in query.data.pages[0] ? Number(query.data.pages[0].restoredDepth) : 1) + Math.max(0, (query.data?.pages.length ?? 1) - 1);
  const pending = !cleanURL || !webListReturns.isBound(owner) || webListReturns.revision !== scope.revision || query.isPending || (query.isRefetching && !query.isFetchingNextPage);
  const items = visibleListItems(query.data?.pages, pending, query.error);
  const capture = (): ListReturn | undefined => {
    if (!allowed || pending || query.error || !query.data || !webListReturns.isBound(owner) || live.current.id !== scope.id) return;
    const bounded = depth <= LIST_RETURN_MAX_DEPTH;
    return webListReturns.remember(location.key, { kind, state, depth: q ? 1 : Math.min(depth, LIST_RETURN_MAX_DEPTH), scroll: q || !bounded ? 0 : Math.max(0, Math.min(LIST_RETURN_MAX_SCROLL, Math.round(window.scrollY || 0))) });
  };
  const captureRef = useRef(capture); captureRef.current = capture;
  const scrolled = useRef<number>();
  useEffect(() => {
    if (cleanURL) return;
    // Do not copy arbitrary searchParams, hashes, return URLs, or history objects.
    navigate(canonical, { replace: true, state: webListReturns.source(kind, location.state) ?? null });
  }, [cleanURL, canonical, kind, location.state, navigate]);
  useEffect(() => {
    if (query.error) { webListReturns.forget(kind); return; }
    if (pending || !query.data || !webListReturns.isBound(owner)) return;
    if (scrolled.current !== scope.id) {
      const frame = window.requestAnimationFrame(() => {
        if (live.current.id !== scope.id || !webListReturns.isBound(owner)) return;
        scrolled.current = scope.id;
        restoreListScroll(scope.restore, depth, top => window.scrollTo({ top, behavior: 'auto' }));
        captureRef.current();
      });
      return () => window.cancelAnimationFrame(frame);
    }
  }, [kind, owner, scope, pending, query.error, query.data]);
  useEffect(() => {
    if (pending || query.error || !query.data) return;
    const save = () => { if (scrolled.current === scope.id) captureRef.current(); };
    window.addEventListener('scroll', save, { passive: true });
    return () => window.removeEventListener('scroll', save);
  }, [scope.id, pending, query.error, query.data]);
  function setFilter(value: string) {
    const next = listState(kind, value);
    if (next === state) return;
    webListReturns.forget(kind); navigate(listPath(kind, next), { state: null });
  }
  function submitSearch() {
    const next = search.trim();
    if (next === q) return;
    webListReturns.forget(kind); setQ(next);
  }
  function openDetail(event: MouseEvent<HTMLAnchorElement>, to: string) {
    if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.altKey || event.shiftKey || event.currentTarget.target === '_blank') return;
    event.preventDefault(); navigate(to, { state: capture() ?? null });
  }
  function retryRead() { webListReturns.forget(kind); setRetry(value => value + 1); }
  return { state, setFilter, search, setSearch, q, submitSearch, query, pending, items, depth, openDetail, capture, retryRead };
}
