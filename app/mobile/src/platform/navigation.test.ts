import test from 'node:test';
import assert from 'node:assert/strict';
import { LocalActionController, NAVIGATION_ERROR, NavigationController } from './navigation';

function deferred<T>() { let resolve!: (value: T) => void, reject!: (error: unknown) => void; const promise = new Promise<T>((ok, no) => { resolve = ok; reject = no; }); return { promise, resolve, reject }; }
const target = '/pages/list/index?kind=projects&state=active';

test('navigation preserves the exact canonical target and resolves only after the platform settles', async () => {
  const gate = deferred<void>(), calls: unknown[] = [], controller = new NavigationController((url, mode) => { calls.push([url, mode]); return gate.promise; });
  let settled = false; const flight = controller.run(target).then(value => { settled = true; return value; });
  await Promise.resolve(); assert.deepEqual(calls, [[target, 'navigateTo']]); assert.equal(settled, false);
  gate.resolve(); assert.deepEqual(await flight, { ok: true });
});
test('same-target same-mode pending duplicates share a single promise; different targets remain independent', async () => {
  const gate = deferred<void>(); let count = 0;
  const controller = new NavigationController(() => { count++; return gate.promise; });
  const first = controller.run(target), duplicate = controller.run(() => target), other = controller.run('/pages/settings/index');
  assert.equal(first, duplicate); assert.notEqual(first, other); await Promise.resolve(); assert.equal(count, 2);
  gate.resolve(); await Promise.all([first, duplicate, other]);
});
test('synchronous identifier/route validation throws become fixed feedback without invoking the platform', async () => {
  let calls = 0; const controller = new NavigationController(() => { calls++; });
  const result = await controller.run(() => { throw new Error('private invalid identifier / arbitrary platform prose'); });
  assert.deepEqual(result, { ok: false, error: NAVIGATION_ERROR }); assert.equal(calls, 0); assert.equal(JSON.stringify(result).includes('private'), false);
  for (const bad of ['https://example.test', '/pages/list/index#private', '/pages/list/index?state=x\nprivate', 'x'.repeat(2049)]) assert.deepEqual(await controller.run(bad), { ok: false, error: NAVIGATION_ERROR });
});
test('synchronous platform throws and asynchronous rejects are consumed, not exposed as raw errors', async () => {
  for (const adapter of [() => { throw new Error('secret sync'); }, () => Promise.reject(new Error('secret async'))]) {
    const controller = new NavigationController(adapter); assert.deepEqual(await controller.run(target), { ok: false, error: NAVIGATION_ERROR });
  }
});
test('a settled failure does not retry itself; the next explicit click can retry', async () => {
  let calls = 0; const controller = new NavigationController(() => ++calls === 1 ? Promise.reject(new Error('raw')) : Promise.resolve());
  assert.deepEqual(await controller.run(target), { ok: false, error: NAVIGATION_ERROR }); assert.equal(calls, 1);
  await Promise.resolve(); assert.equal(calls, 1); assert.deepEqual(await controller.run(target), { ok: true }); assert.equal(calls, 2);
});
test('redirect/relaunch use the same controlled admission while preserving each mode', async () => {
  const calls: string[] = [], controller = new NavigationController((_url, mode) => { calls.push(mode); });
  await controller.run(target, 'redirectTo'); await controller.run('/pages/login/index', 'reLaunch'); assert.deepEqual(calls, ['redirectTo', 'reLaunch']);
});
test('local Action/Row set busy synchronously and suppress duplicate clicks until settlement', async () => {
  const gate = deferred<void>(), action = new LocalActionController(); let calls = 0;
  const first = action.run(() => { calls++; return gate.promise; }), duplicate = action.run(() => { calls++; });
  assert.equal(action.read().busy, true); assert.equal(first, duplicate); await Promise.resolve(); assert.equal(calls, 1);
  gate.resolve(); await first; assert.deepEqual(action.read(), { busy: false });
});
test('local Action/Row catch a synchronous validator and consume rejected callbacks with fixed error', async () => {
  for (const callback of [() => { throw new Error('private'); }, () => Promise.reject(new Error('private'))]) {
    const action = new LocalActionController(); await action.run(callback); assert.deepEqual(action.read(), { busy: false, error: NAVIGATION_ERROR });
    await action.run(() => undefined); assert.deepEqual(action.read(), { busy: false });
  }
});
test('navigation outcomes feed local fixed feedback without an unhandled rejecting promise', async () => {
  const action = new LocalActionController(), controller = new NavigationController(() => Promise.reject('private platform payload'));
  await action.run(() => controller.run(target)); assert.deepEqual(action.read(), { busy: false, error: NAVIGATION_ERROR });
});
test('hide clears old feedback and late failure cannot reappear after hide/show', async () => {
  const action = new LocalActionController(); await action.run(() => { throw new Error('raw'); }); assert.equal(action.read().error, NAVIGATION_ERROR);
  action.hide(); assert.deepEqual(action.read(), { busy: false }); action.show(); assert.equal(action.read().error, undefined);
  const gate = deferred<void>(), flight = action.run(() => gate.promise); await Promise.resolve(); action.hide(); action.show(); assert.equal(action.read().error, undefined);
  gate.reject(new Error('late private')); await flight; assert.deepEqual(action.read(), { busy: false });
});
test('a hidden component does not start work, and a hidden pending navigation is not duplicated', async () => {
  const action = new LocalActionController(); let calls = 0; action.hide(); await action.run(() => { calls++; }); assert.equal(calls, 0);
  action.show(); const gate = deferred<void>(), flight = action.run(() => { calls++; return gate.promise; }); await Promise.resolve(); action.hide(); action.show();
  assert.equal(action.run(() => { calls++; }), flight); assert.equal(calls, 1); gate.resolve(); await flight;
});
