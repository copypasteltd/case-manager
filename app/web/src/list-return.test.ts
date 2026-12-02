import { describe, expect, it } from 'vitest';
import { freshListGate, listNavigationOwner, readListReturnPages, restoreListScroll, visibleListItems, WebListReturnController, type ListReturn } from './list-navigation';
import type { Me, Page } from './api';

const me = (user = 'synthetic-user', authorization = 7) => ({ user: { id: user }, authorization_version: authorization }) as Me;
const metadata = (kind: ListReturn['kind'] = 'projects'): ListReturn => ({ kind, state: 'draft', depth: 3, scroll: 640 });
function bound() { const controller = new WebListReturnController(); controller.bind(listNavigationOwner(me(), 0)); return controller; }

describe('Web174 live numeric return controller', () => {
  it('ordinary detail backlinks preserve state and metadata without trusting browser back or arbitrary URLs', () => {
    for (const kind of ['projects', 'requests'] as const) {
      const controller = bound(), value = metadata(kind);
      expect(controller.remember('entry', value)).toEqual(value);
      expect(controller.backlink(kind, value)).toEqual({ to: '/' + kind + '?state=draft', state: value });
      expect(controller.restore(kind, 'draft', 'entry', null)).toEqual(value);
      expect(controller.backlink(kind, { ...value, return: 'https://outside.invalid' })).toEqual({ to: '/' + kind, state: null });
      expect(controller.backlink(kind, null)).toEqual({ to: '/' + kind, state: null });
    }
  });
  it('deep links, reload, logout, auth version and user/session changes cannot recover old source', () => {
    const controller = bound(), value = metadata(); controller.remember('entry', value);
    expect(new WebListReturnController().backlink('projects', value).to).toBe('/projects');
    for (const owner of [listNavigationOwner(me('other-user'), 0), listNavigationOwner(me('synthetic-user', 8), 0), listNavigationOwner(me(), 1)]) {
      controller.bind(owner); expect(controller.restore('projects', 'draft', 'entry', value)).toBeUndefined();
      controller.remember('entry', value);
    }
    controller.clear(); expect(controller.backlink('projects', value)).toEqual({ to: '/projects', state: null });
  });
  it('POP/forward retain entry-local numbers; state/q changes forget depth and scroll', () => {
    const controller = bound(), first = metadata(), next = { ...first, state: 'active', depth: 2, scroll: 320 };
    controller.remember('first', first); controller.remember('next', next);
    expect(controller.restore('projects', 'draft', 'first', null)).toEqual(first);
    expect(controller.restore('projects', 'active', 'next', null)).toEqual(next);
    expect(controller.restore('projects', 'active', 'first', null)).toBeUndefined();
    controller.forget('projects'); expect(controller.restore('projects', 'draft', 'first', first)).toBeUndefined();
  });
  it('never accepts records, prose, authorization or cursors and never accepts out of bounds', () => {
    const controller = bound(), value = metadata();
    for (const extra of [{ q: 'private' }, { title: 'private' }, { amount: '1' }, { authorization: 'yes' }, { cursor: 'opaque' }, { items: [] }, { depth: 6 }, { scroll: 100001 }]) {
      expect(controller.remember('entry', { ...value, ...extra } as ListReturn)).toBeUndefined();
    }
    const saved = controller.remember('entry', value)!; saved.scroll = 0;
    expect(controller.restore('projects', 'draft', 'entry', null)?.scroll).toBe(640);
    expect(Object.keys(controller.backlink('projects', value).state!).sort()).toEqual(['depth', 'kind', 'scroll', 'state']);
  });
  it('bounded entry eviction falls back safely rather than persisting history forever', () => {
    const controller = bound(); for (let i = 0; i < 40; i++) controller.remember('key-' + i, { ...metadata(), scroll: i });
    expect(controller.restore('projects', 'draft', 'key-0', null)).toBeUndefined();
    expect(controller.restore('projects', 'draft', 'key-39', null)?.scroll).toBe(39);
  });
});

describe('Web174 fresh consumer flow (mock API, not browser acceptance)', () => {
  it('fresh /me finishes before fresh list and at most five sequential fresh cursors restore position', async () => {
    const controller = bound(), trace: string[] = []; let active = 0;
    await freshListGate({ expectedOwner: listNavigationOwner(me(), 0), readMe: async () => { trace.push('/me'); return me(); }, sessionEpoch: () => 0, controller, invalidated: () => { throw new Error('unexpected invalidation'); } });
    const pages = await readListReturnPages(5, async cursor => {
      expect(++active).toBe(1); trace.push('list:' + cursor); await Promise.resolve(); active--;
      return { items: [{ observed: trace.length }], next_cursor: 'fresh-' + trace.length };
    });
    expect(pages).toHaveLength(5); expect(trace).toEqual(['/me', 'list:', 'list:fresh-2', 'list:fresh-3', 'list:fresh-4', 'list:fresh-5']);
    expect(controller.restore('projects', 'draft', 'unknown', null)).toBeUndefined();
  });
  it('shortened authorized list stops at the new end, invalid depth starts first page', async () => {
    for (const depth of [0, 6, 1.5, Infinity]) { let count = 0; await readListReturnPages(depth, async () => ({ items: [++count], next_cursor: 'fresh' })); expect(count).toBe(1); }
    let count = 0; const pages = await readListReturnPages(5, async () => ({ items: [++count], next_cursor: count < 2 ? 'fresh' : null })); expect(pages).toHaveLength(2);
  });
  it('failed /me issues no list request; changed authorization invalidates rather than reusing metadata', async () => {
    const controller = bound(); controller.remember('entry', metadata()); let lists = 0, invalidated = 0;
    await expect((async () => { await freshListGate({ expectedOwner: listNavigationOwner(me(), 0), readMe: async () => { throw new Error('offline'); }, sessionEpoch: () => 0, controller, invalidated: () => invalidated++ }); lists++; })()).rejects.toThrow('offline');
    expect(lists).toBe(0);
    await expect(freshListGate({ expectedOwner: listNavigationOwner(me(), 0), readMe: async () => me('synthetic-user', 8), sessionEpoch: () => 0, controller, invalidated: () => invalidated++ })).rejects.toMatchObject({ code: 'LIST_IDENTITY_CHANGED' });
    expect(invalidated).toBe(1); expect(controller.restore('projects', 'draft', 'entry', metadata())).toBeUndefined();
  });
  it('late /me after logout or navigation never rebinds the old owner', async () => {
    const controller = bound(); let resolve!: (value: Me) => void;
    const pending = freshListGate({ expectedOwner: listNavigationOwner(me(), 0), readMe: () => new Promise(done => { resolve = done; }), sessionEpoch: () => 0, controller, invalidated: () => {} });
    controller.clear(); resolve(me()); await expect(pending).rejects.toMatchObject({ name: 'AbortError' });
    expect(controller.isBound(listNavigationOwner(me(), 0))).toBe(false);
  });
  it('restoration invokes scroll only against a complete fresh depth; a shortened list starts at top', () => {
    const positions: number[] = [];
    restoreListScroll(metadata(), 3, top => positions.push(top));
    restoreListScroll(metadata(), 2, top => positions.push(top));
    restoreListScroll(undefined, 1, top => positions.push(top));
    expect(positions).toEqual([640, 0, 0]);
  });
  it('failed refreshed list or later page exposes no previous data and does not partially restore', async () => {
    const old: Page<{ title: string }>[] = [{ items: [{ title: 'must-not-display-stale' }], next_cursor: 'old-never-saved' }];
    expect(visibleListItems(old, true, null)).toEqual([]); expect(visibleListItems(old, false, new Error('403'))).toEqual([]);
    let page = 0; await expect(readListReturnPages(3, async () => { if (++page === 2) throw new Error('scope denied'); return { items: [{ title: 'new' }], next_cursor: 'fresh' }; })).rejects.toThrow('scope denied');
    expect(page).toBe(2); expect(visibleListItems(old, false, null)).toHaveLength(1);
  });
});
