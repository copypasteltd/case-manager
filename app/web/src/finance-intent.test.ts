import { describe, expect, it, vi } from 'vitest';
import { bindFinanceIntentSession, financeConfirmationGuard, FinanceIntentController } from './finance-intent';
const authority = 'user:authorization:human-session:epoch-1', scope = 'cost-payment:cost-id';
const metadata = { source: 'manual:original-cash-source', basis: 'cost:fixed-id · version 7 · revision-id · hash', path: '/payments/from-cost', method: 'POST' as const };
describe('tab-memory finance intent lifecycle without write replays', () => {
  it('locks closing and duplicate entry synchronously before any response, including rapid submit clicks', () => {
    const key = vi.fn(() => 'original-command'), controller = new FinanceIntentController(key);
    expect(controller.canClose(authority, scope)).toBe(true);
    const first = controller.begin(authority, scope, metadata);
    expect(controller.canClose(authority, scope)).toBe(false);
    expect(() => controller.begin(authority, scope, metadata)).toThrow();
    expect(() => controller.begin(authority, scope, { ...metadata, source: 'manual:edited-source' })).toThrow();
    expect(key).toHaveBeenCalledTimes(1); expect(first.key).toBe('original-command');
  });
  it('keeps the exact original source and command on missing-response close/reopen, never authorizing a new key', () => {
    const key = vi.fn(() => 'only-command'), controller = new FinanceIntentController(key), attempt = controller.begin(authority, scope, metadata);
    attempt.fail('unknown', 'known-request'); attempt.detach();
    expect(controller.get(authority, scope)).toEqual({ ...metadata, commandKey: 'only-command', state: 'unknown', requestID: 'known-request' });
    expect(controller.canClose(authority, scope)).toBe(true); expect(controller.startAnother(authority, scope)).toBe(false);
    expect(() => controller.begin(authority, scope, { ...metadata, source: 'manual:new' })).toThrow();
    expect(key).toHaveBeenCalledTimes(1);
  });
  it('marks route/back unmount unknown, aborts observation and discards late receipts instead of navigating', async () => {
    const controller = new FinanceIntentController(() => 'late-command'), attempt = controller.begin(authority, scope, metadata), navigate = vi.fn();
    let settle!: (result: string) => void;
    const delayed = new Promise<string>(resolve => { settle = resolve; });
    const done = delayed.then(path => { if (attempt.confirm(path)) navigate(path); });
    attempt.detach(); settle('/payments/late'); await done;
    expect(attempt.signal.aborted).toBe(true); expect(attempt.current()).toBe(false);
    expect(controller.get(authority, scope)?.state).toBe('unknown'); expect(navigate).not.toHaveBeenCalled();
  });
  it('allows a separate explicit new business only after the original exact receipt was confirmed', () => {
    let n = 0; const controller = new FinanceIntentController(() => 'command-' + (++n));
    const first = controller.begin(authority, scope, metadata); expect(controller.startAnother(authority, scope)).toBe(false);
    expect(first.confirm('/payments/original')).toBe(true); first.detach();
    expect(controller.get(authority, scope)?.resultPath).toBe('/payments/original');
    expect(() => controller.begin(authority, scope, metadata)).toThrow();
    expect(controller.startAnother(authority, scope)).toBe(true);
    const second = controller.begin(authority, scope, { ...metadata, source: 'manual:distinct-confirmed-business' });
    expect(second.key).toBe('command-2'); expect(first.confirm('/payments/late')).toBe(false);
  });
  it('permits correction only after an explicit rejected command, not a conflict or unknown response', () => {
    const controller = new FinanceIntentController(() => 'command');
    const rejected = controller.begin(authority, 'draft', metadata); rejected.fail('rejected');
    expect(controller.begin(authority, 'draft', metadata).current()).toBe(true);
    const blocked = controller.begin(authority, 'conflict', metadata); blocked.fail('blocked');
    expect(controller.startAnother(authority, 'conflict')).toBe(false); expect(() => controller.begin(authority, 'conflict', metadata)).toThrow();
  });
  for (const event of ['cp:session-expired', 'cp:session-epoch']) it(event + ' destroys old session metadata and suppresses its late callback', () => {
    const events = new EventTarget(), controller = new FinanceIntentController(() => 'sensitive-command'), dispose = bindFinanceIntentSession(controller, events);
    const attempt = controller.begin(authority, scope, metadata);
    expect(controller.get('other-session', scope)).toBeUndefined();
    events.dispatchEvent(new Event(event));
    expect(controller.get(authority, scope)).toBeUndefined(); expect(attempt.signal.aborted).toBe(true); expect(attempt.confirm('/payments/late')).toBe(false);
    dispose();
  });
  it('retains only an allowlisted metadata projection, not body prose, proofs or credentials', () => {
    const controller = new FinanceIntentController(() => 'metadata-command');
    controller.begin(authority, scope, { ...metadata, body: { notes: 'secret body' }, password: 'not-a-credential', fresh: true } as typeof metadata);
    const serialized = JSON.stringify(controller.get(authority, scope));
    expect(serialized).not.toContain('secret body'); expect(serialized).not.toContain('password'); expect(serialized).not.toContain('fresh');
    expect(Object.keys(controller.get(authority, scope)!).sort()).toEqual(['basis', 'commandKey', 'method', 'path', 'source', 'state']);
  });
});

describe('repair1 captured attempts, exact revision release and BFCache barriers', () => {
  const id = (n: number) => '00000000-0000-4000-8000-' + String(n).padStart(12, '0');
  const basis = { id: id(1), version: 2, revision: id(3), hash: 'a'.repeat(64) };
  for (const switchAt of ['first-await', 'second-await']) it('deferred A cannot invalidate, navigate or close B after ' + switchAt, async () => {
    let n = 0, firstDone!: () => void, secondDone!: () => void;
    const controller = new FinanceIntentController(() => 'command-' + (++n));
    const attemptA = controller.begin(authority, scope, metadata); attemptA.confirm('/payments/A');
    const guardA = financeConfirmationGuard(attemptA, () => true), invalidate = vi.fn(), navigate = vi.fn(), close = vi.fn();
    const gate1 = new Promise<void>(resolve => { firstDone = resolve; }), gate2 = new Promise<void>(resolve => { secondDone = resolve; });
    const callbackA = (async () => { await gate1; if (!guardA()) return; invalidate(); await gate2; if (!guardA()) return; navigate('/payments/A'); close(); })();
    if (switchAt === 'second-await') { firstDone(); await Promise.resolve(); expect(invalidate).toHaveBeenCalledOnce(); }
    expect(controller.startAnother(authority, scope)).toBe(true);
    const attemptB = controller.begin(authority, scope, { ...metadata, source: 'manual:explicit-B' });
    firstDone(); secondDone(); await callbackA;
    expect(guardA()).toBe(false); expect(attemptB.current()).toBe(true); expect(controller.get(authority, scope)?.commandKey).toBe('command-2');
    expect(navigate).not.toHaveBeenCalled(); expect(close).not.toHaveBeenCalled();
    if (switchAt === 'first-await') expect(invalidate).not.toHaveBeenCalled();
  });
  it('confirmed v2 releases only the explicit exact fresh v2 command and permits a distinct v3 revision', () => {
    let n = 0; const controller = new FinanceIntentController(() => 'revision-' + (++n)), editScope = 'cost-edit:' + basis.id;
    const first = controller.begin(authority, editScope, { ...metadata, method: 'PATCH' });
    expect(first.confirm('/costs/' + basis.id, { ...basis, body: 'not-retained' } as typeof basis)).toBe(true);
    expect(Object.keys(controller.get(authority, editScope)!.confirmedBasis!).sort()).toEqual(['hash', 'id', 'revision', 'version']);
    expect(controller.startAnother(authority, editScope)).toBe(false);
    for (const changed of [{ version: 1 }, { id: id(9) }, { revision: id(8) }, { hash: 'b'.repeat(64) }]) expect(controller.startRevision(authority, editScope, { ...basis, ...changed }, first.key)).toBe(false);
    expect(controller.startRevision(authority, editScope, basis, 'stale-command')).toBe(false);
    expect(controller.startRevision(authority, editScope, basis, first.key)).toBe(true);
    const next = controller.begin(authority, editScope, { ...metadata, method: 'PATCH' });
    expect(next.key).toBe('revision-2'); expect(first.current()).toBe(false);
    expect(next.confirm('/costs/' + basis.id, { ...basis, version: 3, revision: id(4), hash: 'c'.repeat(64) })).toBe(true);
  });
  for (const state of ['unknown', 'blocked'] as const) it(state + ' remains locked even when a different cost version is presented', () => {
    const controller = new FinanceIntentController(() => 'old-command'), editScope = 'cost-edit:' + basis.id;
    const attempt = controller.begin(authority, editScope, metadata); attempt.fail(state);
    for (const version of [1, 2, 99]) expect(controller.startRevision(authority, editScope, { ...basis, version }, attempt.key)).toBe(false);
    expect(() => controller.begin(authority, editScope, metadata)).toThrow();
  });
  it('pagehide preserves the same-authority unknown source/key barrier and rejects late A on BFCache close/reopen', () => {
    const events = new EventTarget(), key = vi.fn(() => 'bfcache-original'), controller = new FinanceIntentController(key), dispose = bindFinanceIntentSession(controller, events);
    const attempt = controller.begin(authority, scope, metadata); events.dispatchEvent(new Event('pagehide'));
    expect(controller.get(authority, scope)).toEqual({ ...metadata, commandKey: 'bfcache-original', state: 'unknown' });
    expect(controller.canClose(authority, scope)).toBe(true); expect(attempt.signal.aborted).toBe(true); expect(attempt.confirm('/payments/late')).toBe(false);
    expect(() => controller.begin(authority, scope, { ...metadata, source: 'manual:reopened' })).toThrow(); expect(key).toHaveBeenCalledOnce();
    events.dispatchEvent(new Event('cp:session-epoch')); expect(controller.get(authority, scope)).toBeUndefined(); dispose();
  });
});
