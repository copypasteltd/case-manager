import test from 'node:test';
import assert from 'node:assert/strict';
import { ListReadCancelled, LIST_READ_ERROR, ListReturnController, boundedScroll, finiteListKind, listOwner, listURL, mobileListState, rereadList, type FreshListPage } from './list-return';
import type { ListReturn } from '../../../packages/contracts/src/list-navigation';

const user = (n: number) => '00000000-0000-4000-8000-' + String(n).padStart(12, '0');
const me = (n = 1, authorization_version = 1) => ({ user: { id: user(n) }, authorization_version });
const value: ListReturn = { kind: 'projects', state: 'active', depth: 3, scroll: 640 };
function setup() { const memory = new ListReturnController(), owner = memory.bind(7, me())!; return { memory, owner }; }
function deferred<T>() { let resolve!: (value: T) => void, reject!: (error: unknown) => void; const promise = new Promise<T>((ok, no) => { resolve = ok; reject = no; }); return { promise, resolve, reject }; }

test('mobile scope key binds client epoch, fresh /me user and authorization version independently', () => {
  const first = listOwner(7, me()); assert.ok(first); assert.notEqual(first, listOwner(8, me())); assert.notEqual(first, listOwner(7, me(2))); assert.notEqual(first, listOwner(7, me(1, 2)));
  assert.equal(listOwner(-1, me()), undefined); assert.equal(listOwner(1, me(1, NaN)), undefined); assert.equal(listOwner(1, { user: { id: 'private prose' }, authorization_version: 1 }), undefined);
});
test('only the two finite kinds produce safe state-only list URLs', () => {
  assert.equal(finiteListKind('projects'), 'projects'); assert.equal(finiteListKind('requests'), 'requests'); for (const kind of ['approvals', 'tasks', 'files', null, {}]) assert.equal(finiteListKind(kind), undefined);
  assert.equal(listURL('projects', 'active'), '/pages/list/index?kind=projects&state=active'); assert.equal(listURL('requests', 'approved'), '/pages/list/index?kind=requests&state=approved');
  assert.equal(listURL('projects', 'private name&q=private'), '/pages/list/index?kind=projects'); assert.equal(listURL('requests', { state: 'approved', q: 'private' }), '/pages/list/index?kind=requests');
});
test('router raw query refuses duplicate unknown oversized parameters, fallback only accepts scalar state', () => {
  assert.equal(mobileListState('projects', { state: 'active' }, '/pages/list/index?kind=projects&state=active'), 'active');
  for (const query of ['kind=projects&state=active&state=active', 'kind=projects&state=active&q=private', 'kind=projects&state=active&cursor=old', 'kind=projects&state=approved', 'kind=projects&state=active&x=' + 'x'.repeat(513)]) assert.equal(mobileListState('projects', { state: 'active' }, '/pages/list/index?' + query), '');
  assert.equal(mobileListState('requests', { state: 'approved' }), 'approved'); assert.equal(mobileListState('requests', { state: ['approved', 'approved'] }), ''); assert.equal(mobileListState('requests', { state: {} }), '');
});
test('a deep link has no claimed source even when unrelated same-kind metadata exists', () => {
  const { memory, owner } = setup(); assert.equal(memory.claim('projects', owner), undefined); memory.save(owner, value); assert.equal(memory.claim('projects', owner), undefined);
  memory.arm('projects', owner); assert.deepEqual(memory.claim('projects', owner), value); assert.equal(memory.claim('projects', owner), undefined); assert.equal(memory.claim('requests', owner), undefined);
});
test('return metadata stores exactly kind/state/depth/scroll and refuses cursor/data/prose extensions', () => {
  const { memory, owner } = setup();
  for (const bad of [{ ...value, cursor: 'opaque-secret' }, { ...value, data: [{ title: 'private' }] }, { ...value, q: 'private' }, { ...value, depth: 6 }, { ...value, scroll: 100001 }, { ...value, scroll: -1 }]) { memory.save(owner, bad); assert.equal(memory.read('projects', owner), undefined); }
  memory.save(owner, value); const read = memory.read('projects', owner)!; assert.deepEqual(Object.keys(read).sort(), ['depth', 'kind', 'scroll', 'state']); read.scroll = 0; assert.equal(memory.read('projects', owner)?.scroll, 640);
});
test('logout epoch user authorization changes clear metadata, provenance and old-owner writes', () => {
  for (const change of [(memory: ListReturnController) => memory.clear(), (memory: ListReturnController) => memory.bind(8, me()), (memory: ListReturnController) => memory.bind(7, me(2)), (memory: ListReturnController) => memory.bind(7, me(1, 2))]) {
    const { memory, owner } = setup(); memory.save(owner, value); memory.arm('projects', owner); change(memory); memory.save(owner, value);
    assert.equal(memory.read('projects', owner), undefined); assert.equal(memory.claim('projects', owner), undefined);
  }
});
test('owner invalidation emits synchronously so page scope consumers can discard business results', () => {
  const { memory } = setup(); let changed = 0; const stop = memory.subscribe(() => changed++);
  memory.bind(7, me()); assert.equal(changed, 0); memory.bind(7, me(1, 2)); assert.equal(changed, 1); memory.clear(); assert.equal(changed, 2); stop(); memory.clear(); assert.equal(changed, 2);
});
test('fresh return starts with no cursor then rereads each bounded page using only fresh response cursors', async () => {
  const { memory, owner } = setup(); memory.save(owner, value); const cursors: (string | undefined)[] = [];
  const result = await rereadList({ kind: 'projects', state: 'active', owner, memory, closed: () => false, read: async cursor => { cursors.push(cursor); const page = cursors.length; return { items: ['fresh-' + page], next_cursor: page < 3 ? 'new-cursor-' + page : 'new-cursor-3' }; } });
  assert.deepEqual(cursors, [undefined, 'new-cursor-1', 'new-cursor-2']); assert.deepEqual(result, { list: { items: ['fresh-1', 'fresh-2', 'fresh-3'], next_cursor: 'new-cursor-3' }, depth: 3, scroll: 640 });
  assert.deepEqual(memory.read('projects', owner), value);
});
test('finite replay never reads beyond five pages and handles a newly shorter list without old records', async () => {
  for (const length of [2, 5]) {
    const { memory, owner } = setup(); memory.save(owner, { ...value, depth: 5, scroll: 100000 }); let calls = 0;
    const result = await rereadList({ kind: 'projects', state: 'active', owner, memory, closed: () => false, read: async () => ({ items: [++calls], next_cursor: calls < length ? 'fresh-' + calls : null }) });
    assert.equal(calls, length); assert.equal(result.depth, length); assert.equal(result.scroll, length === 5 ? 100000 : 0); assert.deepEqual(result.list.items, Array.from({ length }, (_, i) => i + 1));
  }
});
test('state changes POP/forward use the selected safe state and do not reuse different-state depth/scroll', async () => {
  const { memory, owner } = setup(); memory.save(owner, value); let calls = 0;
  const result = await rereadList({ kind: 'projects', state: mobileListState('projects', { state: 'archived' }), owner, memory, closed: () => false, read: async () => ({ items: [++calls], next_cursor: 'fresh-cursor' }) });
  assert.equal(calls, 1); assert.equal(result.depth, 1); assert.equal(result.scroll, 0);
});
test('refresh error after one fresh page publishes no partial or old records and forgets old return metadata', async () => {
  const { memory, owner } = setup(); memory.save(owner, value); let calls = 0;
  await assert.rejects(rereadList({ kind: 'projects', state: 'active', owner, memory, closed: () => false, read: async () => { if (++calls === 2) throw new Error('private transport'); return { items: ['fresh-first'], next_cursor: 'fresh-next' }; } }), error => error instanceof Error && error.message === LIST_READ_ERROR && !String(error).includes('private'));
  assert.equal(memory.read('projects', owner), undefined);
});
test('hidden request completion cancels restoration and never repopulates business facts', async () => {
  const { memory, owner } = setup(); memory.save(owner, value); let closed = false; const gate = deferred<FreshListPage<string>>();
  const flight = rereadList({ kind: 'projects', state: 'active', owner, memory, closed: () => closed, read: () => gate.promise });
  closed = true; gate.resolve({ items: ['late-private'], next_cursor: 'late-cursor' }); await assert.rejects(flight, ListReadCancelled);
  assert.deepEqual(memory.read('projects', owner), value);
});
test('old identity late result cannot restore facts or erase newer-session metadata', async () => {
  const { memory, owner } = setup(); memory.save(owner, value); const gate = deferred<FreshListPage<string>>();
  const flight = rereadList({ kind: 'projects', state: 'active', owner, memory, closed: () => false, read: () => gate.promise });
  const nextOwner = memory.bind(8, me())!; const nextValue = { ...value, state: 'archived', depth: 1, scroll: 0 }; memory.save(nextOwner, nextValue);
  gate.resolve({ items: ['old-owner-private'], next_cursor: null }); await assert.rejects(flight, ListReadCancelled); assert.deepEqual(memory.read('projects', nextOwner), nextValue);
  memory.forget('projects', owner); assert.deepEqual(memory.read('projects', nextOwner), nextValue);
});
test('fresh cursor loops fail closed; scroll callbacks clamp finite pixel values without persisting events', async () => {
  const { memory, owner } = setup(); memory.save(owner, value);
  await assert.rejects(rereadList({ kind: 'projects', state: 'active', owner, memory, closed: () => false, read: async () => ({ items: ['fresh'], next_cursor: 'same-new-cursor' }) }), { message: LIST_READ_ERROR });
  assert.equal(memory.read('projects', owner), undefined); for (const [input, expected] of [[-4, 0], [1.6, 2], [100001, 100000], [Infinity, 0], [NaN, 0]]) assert.equal(boundedScroll(input), expected);
});
