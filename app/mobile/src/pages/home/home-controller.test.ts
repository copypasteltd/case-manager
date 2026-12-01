import test from 'node:test';
import assert from 'node:assert/strict';
import { MobileError } from '../../platform/session';
import { HomeController, homeSections, type HomeSection } from './home-controller';
import { FakeClock, FakeReadClient, flushReads, homePaths, homeValues, meFixture } from './controller-fixtures.test';

function fixture() {
  const client = new FakeReadClient(), clock = new FakeClock();
  const controller = new HomeController({ client, clock, createScope: client.createScope });
  return { client, clock, controller };
}
function hidden(controller: HomeController, phase: string) {
  const state = controller.getSnapshot(); assert.equal(state.phase, phase); assert.equal(state.me, undefined);
  for (const section of homeSections) { assert.equal(state.sections[section].phase, 'idle'); assert.equal(state.sections[section].value, undefined); }
}
async function opened(h: ReturnType<typeof fixture>) {
  const initial = h.controller.show(); h.client.latest('/me').resolve(meFixture(h.clock)); await flushReads();
  return { initial, values: homeValues() };
}
async function ready(h: ReturnType<typeof fixture>) {
  const { initial, values } = await opened(h);
  for (const section of homeSections) h.client.latest(homePaths[section]).resolve(values[section]);
  await initial; return values;
}

test('home reads no region before the common /me authority gate succeeds', async () => {
  const h = fixture(), initial = h.controller.show();
  assert.equal(h.controller.getSnapshot().phase, 'checking'); assert.equal(h.client.pending.length, 1); assert.equal(h.client.pending[0].path, '/me');
  h.client.latest('/me').resolve(meFixture(h.clock)); await flushReads();
  assert.equal(h.controller.getSnapshot().phase, 'ready'); assert.equal(h.controller.getSnapshot().me?.user.display_name, '合成经办人');
  assert.deepEqual(h.client.pending.slice(1).map(read => read.path), Object.values(homePaths));
  assert.equal(new Set(h.client.pending.slice(1).map(read => read.scope)).size, 4);
  h.controller.hide(); await initial; hidden(h.controller, 'cancelled'); assert.equal(h.clock.pendingTimers, 0);
});

test('home notification 500 cannot hide an independently ready dashboard, business, followups or navigation authority', async () => {
  const h = fixture(), { initial, values } = await opened(h);
  h.client.latest('/dashboard').resolve(values.dashboard); await flushReads();
  assert.equal(h.controller.getSnapshot().sections.dashboard.value, values.dashboard);
  assert.deepEqual(h.controller.getSnapshot().me?.actions, ['project.read', 'request.read']);
  const failure = new MobileError('REQUEST_FAILED', '通知暂时无法读取', 500);
  h.client.latest('/notifications/summary').reject(failure);
  h.client.latest('/dashboard/business').resolve(values.business); h.client.latest('/dashboard/followups').resolve(values.followups); await initial;
  const state = h.controller.getSnapshot(); assert.equal(state.phase, 'ready'); assert.ok(state.me);
  assert.equal(state.sections.notifications.phase, 'error'); assert.equal(state.sections.notifications.error, failure);
  for (const key of ['dashboard', 'business', 'followups'] as const) assert.equal(state.sections[key].phase, 'ready');
  h.controller.dispose();
});

for (const section of homeSections) test('home isolates ordinary read failure and retries only ' + section + ' after fresh /me', async () => {
  const h = fixture(), { initial, values } = await opened(h);
  for (const key of homeSections) {
    if (key === section) h.client.latest(homePaths[key]).reject(new MobileError('RESULT_UNCONFIRMED', '暂时离线'));
    else h.client.latest(homePaths[key]).resolve(values[key]);
  }
  await initial; assert.equal(h.controller.getSnapshot().sections[section].phase, 'error');
  const before = h.client.pending.length, retry = h.controller.retry(section);
  assert.equal(h.client.pending[before].path, '/me'); assert.equal(h.controller.getSnapshot().checking, section);
  assert.equal(h.client.pending.length, before + 1);
  h.client.latest('/me').resolve(meFixture(h.clock)); await flushReads();
  assert.equal(h.client.pending.length, before + 2); assert.equal(h.client.pending[before + 1].path, homePaths[section]);
  h.client.latest(homePaths[section]).resolve(values[section]); await retry;
  assert.equal(h.controller.getSnapshot().sections[section].phase, 'ready');
  for (const key of homeSections) if (key !== section) assert.equal(h.controller.getSnapshot().sections[key].value, values[key]);
  h.controller.dispose();
});

for (const section of homeSections) test('home can cancel only ' + section + ' even when its abort never settles, then retry it', async () => {
  const h = fixture(), { initial, values } = await opened(h), cancelled = h.client.latest(homePaths[section]);
  h.controller.cancel(section);
  assert.equal(h.controller.getSnapshot().sections[section].phase, 'cancelled'); assert.equal(cancelled.scope?.closed, true);
  for (const key of homeSections) if (key !== section) h.client.latest(homePaths[key]).resolve(values[key]);
  await initial; assert.equal(h.controller.getSnapshot().phase, 'ready'); assert.ok(h.controller.getSnapshot().me);
  const retry = h.controller.retry(section); h.client.latest('/me').resolve(meFixture(h.clock)); await flushReads();
  const fresh = h.client.latest(homePaths[section]); assert.notEqual(fresh, cancelled); fresh.resolve(values[section]); await retry;
  cancelled.resolve(null); await flushReads(); assert.equal(h.controller.getSnapshot().sections[section].phase, 'ready');
  for (const key of homeSections) assert.equal(h.controller.getSnapshot().sections[key].value, values[key]);
  h.controller.dispose(); assert.equal(h.clock.pendingTimers, 0);
});

test('home region deadline settles never-ending reads without revoking unrelated common /me authority', async () => {
  const h = fixture(), { initial, values } = await opened(h);
  h.client.latest('/dashboard').resolve(values.dashboard); await flushReads();
  h.clock.advance(29000); assert.equal(h.controller.getSnapshot().sections.notifications.phase, 'loading');
  h.clock.advance(1000); await initial;
  assert.equal(h.controller.getSnapshot().phase, 'ready'); assert.ok(h.controller.getSnapshot().me);
  assert.equal(h.controller.getSnapshot().sections.dashboard.phase, 'ready');
  for (const key of ['notifications', 'business', 'followups'] as const) {
    const state = h.controller.getSnapshot().sections[key]; assert.equal(state.phase, 'error'); assert.equal((state.error as MobileError).code, 'READ_TIMEOUT');
    h.client.latest(homePaths[key]).resolve(values[key]);
  }
  await flushReads(); assert.equal(h.controller.getSnapshot().sections.notifications.phase, 'error'); h.controller.dispose();
});

for (const failure of [new MobileError('FORBIDDEN', '不能读取共同权限', 403), new MobileError('REQUEST_FAILED', '共同权限核对失败', 500), new MobileError('REQUEST_CANCELLED', '本次读取已结束')]) {
  test('home /me ' + failure.code + ' is never treated as an optional region', async () => {
    const h = fixture(), initial = h.controller.show(); h.client.latest('/me').reject(failure); await initial;
    hidden(h.controller, failure.code === 'REQUEST_CANCELLED' ? 'cancelled' : 'error');
    assert.equal(h.client.pending.length, 1); assert.equal(h.controller.getSnapshot().error, failure);
    assert.equal(h.clock.pendingTimers, 0); h.controller.dispose();
  });
}

test('home common /me deadline releases checking and refresh can start a fresh gate', async () => {
  const h = fixture(), initial = h.controller.show(), old = h.client.latest('/me');
  h.clock.advance(30000); await initial; hidden(h.controller, 'error');
  assert.equal((h.controller.getSnapshot().error as MobileError).code, 'READ_TIMEOUT');
  const reload = h.controller.reload(); h.client.latest('/me').resolve(meFixture(h.clock)); await flushReads();
  old.resolve(meFixture(h.clock, { authorization_version: 99 })); await flushReads();
  assert.equal(h.controller.getSnapshot().me?.authorization_version, 1);
  h.controller.hide(); await reload; assert.equal(h.clock.pendingTimers, 0);
});

test('home late /me is rejected by elapsed time even if a background timer has not fired', async () => {
  const h = fixture(), initial = h.controller.show();
  h.clock.elapseWithoutTimers(31000); h.client.latest('/me').resolve(meFixture(h.clock)); await initial;
  hidden(h.controller, 'error'); assert.equal((h.controller.getSnapshot().error as MobileError).code, 'READ_TIMEOUT');
  assert.equal(h.client.pending.length, 1); h.controller.dispose();
});

test('home late region success cannot fill a card when its deadline timer has not fired', async () => {
  const h = fixture(), { initial, values } = await opened(h);
  h.clock.elapseWithoutTimers(31000); h.client.latest('/notifications/summary').resolve(values.notifications); await flushReads();
  assert.equal(h.controller.getSnapshot().sections.notifications.phase, 'error'); assert.equal(h.controller.getSnapshot().sections.notifications.value, undefined);
  h.controller.hide(); await initial; assert.equal(h.clock.pendingTimers, 0);
});

test('home epoch changes synchronously hide accepted data and all late region responses', async () => {
  const h = fixture(), { initial, values } = await opened(h);
  h.client.latest('/dashboard').resolve(values.dashboard); await flushReads();
  h.client.change(2); hidden(h.controller, 'error'); await initial;
  for (const key of homeSections) h.client.latest(homePaths[key]).resolve(values[key]);
  await flushReads(); hidden(h.controller, 'error'); assert.equal(h.clock.pendingTimers, 0); h.controller.dispose();
});

test('home logout and unauthenticated activation issue no region requests', async () => {
  const h = fixture(); await ready(h); h.client.change(2, false); hidden(h.controller, 'error');
  const count = h.client.pending.length; await h.controller.reload(); hidden(h.controller, 'error'); assert.equal(h.client.pending.length, count); h.controller.dispose();
  const second = fixture(); second.client.authenticated = false; await second.controller.show(); hidden(second.controller, 'error'); assert.equal(second.client.pending.length, 0); second.controller.dispose();
});

test('home same-epoch token notification does not clear authorized content or manufacture a new gate', async () => {
  const h = fixture(), values = await ready(h), count = h.client.pending.length;
  h.client.notify(); assert.equal(h.controller.getSnapshot().phase, 'ready'); assert.equal(h.controller.getSnapshot().sections.dashboard.value, values.dashboard);
  assert.equal(h.client.pending.length, count); h.controller.dispose();
});

for (const change of [ { authorization_version: 2 }, { actions: ['project.read'] }, { user: { id: '00000000-0000-4000-8000-000000000099', version: 1, display_name: '其他合成人员', status: 'active' as const } } ]) {
  test('home fresh /me authority difference clears every region rather than reusing previous cards: ' + Object.keys(change)[0], async () => {
    const h = fixture(); await ready(h); const before = h.client.pending.length, retry = h.controller.retry('notifications');
    h.client.latest('/me').resolve(meFixture(h.clock, change)); await retry;
    hidden(h.controller, 'error'); assert.equal((h.controller.getSnapshot().error as MobileError).code, 'AUTHORIZATION_CHANGED');
    assert.equal(h.client.pending.length, before + 1); assert.equal(h.clock.pendingTimers, 0); h.controller.dispose();
  });
}

for (const error of [new MobileError('FORBIDDEN', '当前已无权读取', 403), new MobileError('AUTHORIZATION_CHANGED', '权限已经变化', 412), new MobileError('SESSION_CHANGED', '会话已变化')]) {
  test('home does not swallow permission/session region errors: ' + error.code, async () => {
    const h = fixture(), { initial, values } = await opened(h);
    h.client.latest('/dashboard').resolve(values.dashboard); await flushReads();
    h.client.latest('/notifications/summary').reject(error); await initial;
    hidden(h.controller, 'error'); assert.equal(h.controller.getSnapshot().error, error);
    for (const key of ['business', 'followups'] as const) h.client.latest(homePaths[key]).resolve(values[key]);
    await flushReads(); hidden(h.controller, 'error'); h.controller.dispose();
  });
}

test('home a failed fresh /me recheck clears all old regions even when only one card was retried', async () => {
  const h = fixture(); await ready(h); const retry = h.controller.retry('notifications');
  const error = new MobileError('FORBIDDEN', '当前权限已撤销', 403); h.client.latest('/me').reject(error); await retry;
  hidden(h.controller, 'error'); assert.equal(h.controller.getSnapshot().error, error); h.controller.dispose();
});

test('home expires all common authority at session deadline and hides data without waiting for another request', async () => {
  const h = fixture(), initial = h.controller.show(); h.client.latest('/me').resolve(meFixture(h.clock, { session_expires_at: new Date(h.clock.now() + 31000).toISOString() })); await flushReads();
  const values = homeValues(); for (const key of homeSections) h.client.latest(homePaths[key]).resolve(values[key]); await initial;
  h.clock.advance(30000); assert.equal(h.controller.getSnapshot().phase, 'ready');
  h.clock.advance(1000); hidden(h.controller, 'error'); assert.equal(h.clock.pendingTimers, 0); h.controller.dispose();
});

test('home rejects an already expired or malformed /me before issuing any region read', async () => {
  for (const change of [{ authorization_version: 0 }, { session_expires_at: 'invalid' }, { session_expires_at: '2026-01-01T00:00:00Z' }]) {
    const h = fixture(), initial = h.controller.show(); h.client.latest('/me').resolve(meFixture(h.clock, change)); await initial;
    hidden(h.controller, 'error'); assert.equal(h.client.pending.length, 1); h.controller.dispose();
  }
});

test('home independent malformed business/followup responses cannot erase the valid dashboard', async () => {
  const h = fixture(), { initial, values } = await opened(h);
  h.client.latest('/dashboard').resolve(values.dashboard); h.client.latest('/notifications/summary').resolve(values.notifications);
  h.client.latest('/dashboard/business').resolve({ ...values.business, scope: 'organization' });
  h.client.latest('/dashboard/followups').resolve({ ...values.followups, groups: [] }); await initial;
  assert.equal(h.controller.getSnapshot().phase, 'ready'); assert.equal(h.controller.getSnapshot().sections.dashboard.phase, 'ready');
  assert.equal(h.controller.getSnapshot().sections.business.phase, 'error'); assert.equal(h.controller.getSnapshot().sections.followups.phase, 'error'); h.controller.dispose();
});

test('home refresh clears all accepted data before /me and late old reads never fill a new home cycle', async () => {
  const h = fixture(), { initial, values } = await opened(h), old = h.client.latest('/notifications/summary');
  h.client.latest('/dashboard').resolve(values.dashboard); await flushReads();
  const reload = h.controller.reload(); hidden(h.controller, 'checking'); await initial;
  old.resolve(values.notifications); await flushReads(); hidden(h.controller, 'checking');
  h.client.latest('/me').resolve(meFixture(h.clock)); await flushReads();
  assert.equal(h.controller.getSnapshot().sections.notifications.phase, 'loading');
  h.controller.hide(); await reload; assert.equal(h.clock.pendingTimers, 0);
});

test('home hide/show and externally closed root scope clear data, subscriptions and never-settling reads', async () => {
  const h = fixture(), initial = h.controller.show(); h.client.scopes[0].close(); hidden(h.controller, 'cancelled'); await initial;
  h.controller.hide(); assert.equal(h.client.listenerCount, 0);
  const shown = h.controller.show(); h.client.latest('/me').resolve(meFixture(h.clock)); await flushReads();
  h.controller.hide(); await shown; hidden(h.controller, 'cancelled');
  assert.equal(h.clock.pendingTimers, 0); assert.equal(h.client.listenerCount, 0); h.controller.dispose();
});

test('home duplicate retry clicks share one permission recheck and never launch duplicate region reads', async () => {
  const h = fixture(), values = await ready(h), count = h.client.pending.length;
  const retry = h.controller.retry('notifications'); await h.controller.retry('notifications'); await h.controller.retry('business');
  assert.equal(h.client.pending.length, count + 1); h.client.latest('/me').resolve(meFixture(h.clock)); await flushReads();
  assert.equal(h.client.pending.length, count + 2); await h.controller.retry('notifications'); assert.equal(h.client.pending.length, count + 2);
  h.client.latest('/notifications/summary').resolve(values.notifications); await retry; h.controller.dispose();
});

test('home cancelling the common retry gate clears every section instead of keeping unchecked authority', async () => {
  const h = fixture(); await ready(h); const retry = h.controller.retry('notifications'), old = h.client.latest('/me');
  h.controller.cancelGate(); hidden(h.controller, 'cancelled'); await retry;
  old.resolve(meFixture(h.clock)); await flushReads(); hidden(h.controller, 'cancelled'); assert.equal(h.clock.pendingTimers, 0); h.controller.dispose();
});

test('home external cancellation of one child scope is local and releases its busy state', async () => {
  const h = fixture(), { initial, values } = await opened(h), cancelled: HomeSection = 'notifications';
  h.client.latest(homePaths[cancelled]).scope!.close();
  assert.equal(h.controller.getSnapshot().sections[cancelled].phase, 'cancelled');
  for (const key of homeSections) if (key !== cancelled) h.client.latest(homePaths[key]).resolve(values[key]);
  await initial; assert.equal(h.controller.getSnapshot().phase, 'ready'); assert.ok(h.controller.getSnapshot().me); h.controller.dispose();
});
