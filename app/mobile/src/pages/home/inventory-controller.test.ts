import test from 'node:test';
import assert from 'node:assert/strict';
import { MobileError } from '../../platform/session';
import { InventoryController, inventoryBusy } from './inventory-controller';
import { FakeClock, FakeReadClient, flushReads, inventoryPage, inventoryTail } from './controller-fixtures.test';

function fixture() {
  const client = new FakeReadClient(), clock = new FakeClock();
  const controller = new InventoryController('my_tasks', { client, clock, createScope: client.createScope });
  return { client, clock, controller };
}
const path = '/dashboard/work-items/my_tasks?limit=20';
function hidden(controller: InventoryController, phase: string) {
  const state = controller.getSnapshot();
  assert.equal(state.phase, phase);
  assert.deepEqual(state.pages, []); assert.deepEqual(state.items, []);
  assert.equal(inventoryBusy(state), false);
}

test('inventory initial read is busy at 29 seconds, expires at 30 and rejects a 31-second late result', async () => {
  const h = fixture(), initial = h.controller.show(), pending = h.client.latest(path);
  assert.equal(h.controller.getSnapshot().phase, 'initial_loading');
  h.clock.advance(29000); assert.equal(inventoryBusy(h.controller.getSnapshot()), true);
  h.clock.advance(1000); hidden(h.controller, 'expired'); assert.equal(pending.scope?.closed, true);
  await initial;
  h.clock.advance(1000); pending.resolve(inventoryPage()); await flushReads(); hidden(h.controller, 'expired');
  assert.equal(h.clock.pendingTimers, 0); h.controller.dispose();
});

test('inventory reset works immediately at expiry and a previous response cannot fill the new cycle', async () => {
  const h = fixture(), initial = h.controller.show(), old = h.client.latest(path);
  h.clock.advance(30000); await initial;
  const retried = h.controller.reset(), fresh = h.client.latest(path);
  assert.notEqual(fresh.scope, old.scope); assert.equal(h.controller.getSnapshot().phase, 'initial_loading');
  fresh.resolve(inventoryPage({ basis_sha256: 'b'.repeat(64) })); await retried;
  old.resolve(inventoryPage()); await flushReads();
  assert.equal(h.controller.getSnapshot().pages[0].basis_sha256, 'b'.repeat(64));
  assert.equal(inventoryBusy(h.controller.getSnapshot()), false); h.controller.dispose();
});

test('inventory head at 29 seconds stays visible during paging but paging does not extend the original deadline', async () => {
  const h = fixture(), initial = h.controller.show(); h.clock.advance(29000);
  h.client.latest(path).resolve(inventoryPage()); await initial;
  assert.equal(h.controller.getSnapshot().phase, 'ready');
  const paging = h.controller.more(), tail = h.client.pending[1];
  assert.equal(h.controller.getSnapshot().phase, 'paging'); assert.equal(h.controller.getSnapshot().items.length, 1);
  assert.equal(tail.path, path + '&cursor=page-two');
  h.clock.advance(1000); hidden(h.controller, 'expired'); await paging;
  h.clock.advance(1000); tail.resolve(inventoryTail()); await flushReads(); hidden(h.controller, 'expired');
  const retried = h.controller.reset(); h.client.latest(path).resolve(inventoryPage({ count: 0, items: [], next_cursor: null })); await retried;
  assert.equal(h.controller.getSnapshot().phase, 'ready'); h.controller.dispose();
});

test('inventory compares the actual deadline if a backgrounded timer fires late', async () => {
  const h = fixture(), initial = h.controller.show();
  h.clock.elapseWithoutTimers(31000); h.client.latest(path).resolve(inventoryPage()); await initial;
  hidden(h.controller, 'expired'); assert.equal(h.clock.pendingTimers, 0); h.controller.dispose();
});

test('inventory rejects an at-deadline response even before the scheduled expiry callback runs', async () => {
  const h = fixture(), initial = h.controller.show();
  h.clock.elapseWithoutTimers(30000); h.client.latest(path).resolve(inventoryPage()); await initial;
  hidden(h.controller, 'expired'); h.controller.dispose();
});

test('inventory successful next page keeps pinned basis and duplicate clicks start only one read', async () => {
  const h = fixture(), initial = h.controller.show(); h.client.latest(path).resolve(inventoryPage()); await initial;
  const paging = h.controller.more(); await h.controller.more(); assert.equal(h.client.pending.length, 2);
  h.client.pending[1].resolve(inventoryTail()); await paging;
  assert.equal(h.controller.getSnapshot().phase, 'ready'); assert.equal(h.controller.getSnapshot().items.length, 2);
  await h.controller.more(); assert.equal(h.client.pending.length, 2); h.controller.dispose();
});

test('inventory mismatched page basis fails closed without retaining the first page', async () => {
  const h = fixture(), initial = h.controller.show(); h.client.latest(path).resolve(inventoryPage()); await initial;
  const paging = h.controller.more(); h.client.pending[1].resolve({ ...inventoryTail(), basis_sha256: 'b'.repeat(64) }); await paging;
  hidden(h.controller, 'error'); assert.equal(h.clock.pendingTimers, 0); h.controller.dispose();
});

test('inventory duplicate rows and incomplete terminal pages cannot be shown as a complete inventory', async () => {
  for (const tail of [inventoryPage({ next_cursor: null }), { ...inventoryTail(), count: 3 }]) {
    const h = fixture(), initial = h.controller.show(); h.client.latest(path).resolve(inventoryPage()); await initial;
    const paging = h.controller.more(); h.client.pending[1].resolve(tail); await paging;
    hidden(h.controller, 'error'); h.controller.dispose();
  }
});

test('inventory externally closed scope synchronously releases busy even when abort never settles', async () => {
  const h = fixture(), initial = h.controller.show(), pending = h.client.latest(path);
  pending.scope!.close(); hidden(h.controller, 'cancelled'); await initial;
  pending.resolve(inventoryPage()); await flushReads(); hidden(h.controller, 'cancelled');
  assert.equal(h.clock.pendingTimers, 0); assert.equal(pending.aborts > 0, true); h.controller.dispose();
});

test('inventory cancel during paging clears old rows and permits a fresh first-page read', async () => {
  const h = fixture(), initial = h.controller.show(); h.client.latest(path).resolve(inventoryPage()); await initial;
  const paging = h.controller.more(), old = h.client.pending[1]; h.controller.cancel(); hidden(h.controller, 'cancelled'); await paging;
  const retried = h.controller.reset(); h.client.latest(path).resolve(inventoryPage()); await retried;
  old.resolve(inventoryTail()); await flushReads(); assert.equal(h.controller.getSnapshot().items.length, 1); h.controller.dispose();
});

test('inventory hide/show disposes old timers and subscriptions without a permanent busy state', async () => {
  const h = fixture(), initial = h.controller.show(), old = h.client.latest(path);
  h.controller.hide(); hidden(h.controller, 'cancelled'); await initial;
  assert.equal(h.client.listenerCount, 0); assert.equal(h.clock.pendingTimers, 0);
  const shown = h.controller.show(); assert.equal(h.client.listenerCount, 1);
  h.client.latest(path).resolve(inventoryPage()); await shown;
  old.resolve(inventoryPage({ count: 0, items: [], next_cursor: null })); await flushReads();
  assert.equal(h.controller.getSnapshot().items.length, 1); h.controller.dispose();
  assert.equal(h.client.listenerCount, 0); assert.equal(h.clock.pendingTimers, 0);
});

test('inventory epoch changes hide accepted rows synchronously and reject in-flight old replies', async () => {
  const h = fixture(), initial = h.controller.show(); h.client.latest(path).resolve(inventoryPage()); await initial;
  const paging = h.controller.more(); h.client.change(2); hidden(h.controller, 'error'); await paging;
  h.client.pending[1].resolve(inventoryTail()); await flushReads(); hidden(h.controller, 'error'); h.controller.dispose();
});

test('inventory same-epoch access refresh does not extend or invalidate the pinned window', async () => {
  const h = fixture(), initial = h.controller.show(); h.client.latest(path).resolve(inventoryPage()); await initial;
  h.clock.advance(29000); h.client.notify(); assert.equal(h.controller.getSnapshot().phase, 'ready');
  h.clock.advance(1000); hidden(h.controller, 'expired'); h.controller.dispose();
});

test('inventory preserves permission errors and clears every old row rather than treating denial as an empty list', async () => {
  for (const error of [new MobileError('FORBIDDEN', '当前无权读取', 403), new MobileError('AUTHORIZATION_CHANGED', '权限变化', 412)]) {
    const h = fixture(), initial = h.controller.show(); h.client.latest(path).reject(error); await initial;
    hidden(h.controller, 'error'); assert.equal(h.controller.getSnapshot().error, error);
    h.clock.advance(31000); hidden(h.controller, 'error'); h.controller.dispose();
  }
});

test('inventory unauthenticated state does not start a request or leave initial loading active', async () => {
  const h = fixture(); h.client.authenticated = false; await h.controller.show();
  hidden(h.controller, 'error'); assert.equal(h.client.pending.length, 0); assert.equal(h.clock.pendingTimers, 0); h.controller.dispose();
});
