import assert from 'node:assert/strict';
import { fileLifecycleEvidence, fileLifecycleReceiptBinding, fileLifecycleReceiptEvidence, fileLifecycleReceiptKey, fileLifecycleReceiptPage, lifecycleCoverage, lifecycleCoverageLabel, lifecycleErrorReason, lifecycleLimits, type LifecycleItem, type LifecyclePlan, type LifecycleReceipt, type LifecycleReceiptBinding, type LifecycleScope } from '../src/file-lifecycle-evidence';
import { retirementPlan, retirementID as id } from './object-retirement-fixture';
import { completedRetirementPlan } from './completed-upload-retirement-checks';

const scope = (plan: LifecyclePlan): LifecycleScope => ({ kind: plan.snapshot.kind === 'uncommitted_draft' ? 'folder' : 'file', id: (plan.snapshot.kind === 'uncommitted_draft' ? plan.snapshot.folder_id : plan.snapshot.file_id)!, plan_id: plan.id });
function success() {
  const plan = retirementPlan(); plan.state = 'approved'; plan.approved_at = plan.ready_after;
  plan.items = plan.items.map((item, index) => ({ ...item, state: index === 0 ? 'succeeded' : 'blocked', attempts: 1, confirmed_at: index === 0 ? plan.ready_after : null }));
  return plan;
}
const receipt = (patch: Partial<LifecycleReceipt> = {}): LifecycleReceipt => ({ id: id(80), generation: 1, attempt: 1, outcome: 'confirmed_absent', created_at: '2026-10-29T00:00:01Z', error_code: null, ...patch });
function page(plan: LifecyclePlan, item: LifecycleItem = plan.items[0], rows: readonly LifecycleReceipt[] = [receipt()], next_cursor: string | null = null) {
  return fileLifecycleReceiptPage(plan, scope(plan), item, fileLifecycleReceiptBinding(plan, scope(plan), item), { items: rows, next_cursor });
}
function freeze<T>(value: T): T {
  if (value && typeof value === 'object') { for (const child of Object.values(value)) freeze(child); Object.freeze(value); }
  return value;
}

export const fileLifecycleEvidenceCases: ReadonlyArray<readonly [string, () => void | Promise<void>]> = [
  ['readonly projection and receipt binding never mutate frozen plans, items, pages or receipts', () => {
    const plan: LifecyclePlan = freeze(success()), context = freeze(scope(plan)), rows = freeze([receipt()]);
    const before = JSON.stringify({ plan, context, rows });
    const summary = fileLifecycleEvidence(plan, context), binding = fileLifecycleReceiptBinding(plan, context, plan.items[0]);
    const bound = fileLifecycleReceiptPage(plan, context, plan.items[0], binding, freeze({ items: rows, next_cursor: null }));
    const result = fileLifecycleReceiptEvidence(plan, context, plan.items[0], freeze([bound]), 'complete');
    assert.equal(result.exact_current_absence, true); assert.equal(JSON.stringify({ plan, context, rows }), before);
    assert.equal(Object.isFrozen(summary), true); assert.equal(Object.isFrozen(summary.items), true); assert.equal(Object.isFrozen(result.rows), true);
    assert.notEqual(summary.items[0], plan.items[0]); assert.notEqual(bound.items[0], rows[0]);
  }],
  ['summary preserves exact file plan target source hash item ordinal provider and generation', () => {
    const plan = success(), summary = fileLifecycleEvidence(plan, scope(plan));
    assert.equal(summary.plan_id, plan.id); assert.equal(summary.plan_version, plan.version); assert.equal(summary.target_id, plan.snapshot.target_id);
    assert.equal(summary.source_sha256, plan.snapshot.source_sha256); assert.equal(summary.snapshot_sha256, plan.snapshot_sha256);
    assert.equal(summary.items[0].id, plan.items[0].id); assert.equal(summary.items[1].ordinal, 1); assert.equal(summary.items[1].provider, 'r2');
    assert.equal(summary.items[0].generation, 1); assert.equal(summary.items[0].role, null);
  }],
  ['wrong file, folder, plan and malformed source cannot become a readable summary', () => {
    const plan = success(), context = scope(plan);
    for (const patch of [{ id: id(99) }, { plan_id: id(99) }, { kind: 'folder' as const }]) assert.throws(() => fileLifecycleEvidence(plan, { ...context, ...patch }));
    assert.throws(() => fileLifecycleEvidence({ ...plan, snapshot: { ...plan.snapshot, source_sha256: 'invalid' } }, context));
    assert.throws(() => fileLifecycleEvidence({ ...plan, id: id(98) }, context));
  }],
  ['completed new and replacement uploads retain exact folder scope without guessed file identity', () => {
    for (const replacement of [false, true]) {
      const plan = completedRetirementPlan(replacement), summary = fileLifecycleEvidence(plan, scope(plan));
      assert.equal(summary.scope.kind, 'folder'); assert.equal(summary.folder_id, id(20)); assert.equal(summary.upload_version, 7);
      assert.equal(summary.file_id, replacement ? id(3) : null); assert.equal(summary.file_version, replacement ? 3 : 0);
      assert.equal(summary.items[0].role, 'upload_draft'); assert.equal(summary.items[1].role, 'promotion_candidate');
      assert.throws(() => fileLifecycleEvidence(plan, { kind: 'file', id: id(3), plan_id: plan.id }));
    }
  }],
  ['observation, approval, queued and executing are separate from known object absence', () => {
    const plan = retirementPlan(); let summary = fileLifecycleEvidence(plan, scope(plan));
    assert.equal(summary.counts.observing, 2); assert.equal(summary.counts.known_absence, 0); assert.equal(summary.counts.unknown_absence, 2);
    plan.state = 'approved'; plan.approved_at = plan.ready_after; plan.items = plan.items.map((row, i) => ({ ...row, state: i === 0 ? 'queued' : 'running' }));
    summary = fileLifecycleEvidence(plan, scope(plan));
    assert.equal(summary.plan_state, 'approved'); assert.equal(summary.counts.queued, 1); assert.equal(summary.counts.executing, 1); assert.equal(summary.counts.known_absence, 0);
  }],
  ['retry wait, failures and stopped remainder never add to absence count', () => {
    for (const state of ['retry_wait', 'failed', 'blocked'] as const) {
      const plan = success(); plan.items[1].state = state;
      const summary = fileLifecycleEvidence(plan, scope(plan)); assert.equal(summary.counts.known_absence, 1); assert.equal(summary.counts.unknown_absence, 1);
      assert.equal(state === 'retry_wait' ? summary.counts.retry_wait : state === 'failed' ? summary.counts.failed : summary.counts.blocked, 1);
    }
  }],
  ['succeeded requires confirmed_at and completed requires all known items', () => {
    const plan = success(); assert.throws(() => fileLifecycleEvidence({ ...plan, items: [{ ...plan.items[0], confirmed_at: null }, plan.items[1]] }, scope(plan)));
    assert.throws(() => fileLifecycleEvidence({ ...plan, state: 'completed' }, scope(plan)));
    const all = { ...plan, state: 'completed' as const, items: plan.items.map(row => ({ ...row, state: 'succeeded' as const, confirmed_at: plan.ready_after })) };
    assert.equal(fileLifecycleEvidence(all, scope(all)).counts.known_absence, 2);
  }],
  ['cancel partial preserves already confirmed results without implying remaining deletion', () => {
    const plan = success(); plan.state = 'cancelled'; plan.cancelled_at = plan.expires_at;
    const summary = fileLifecycleEvidence(plan, scope(plan)); assert.equal(summary.plan_state, 'cancelled'); assert.equal(summary.counts.known_absence, 1); assert.equal(summary.counts.unknown_absence, 1);
    assert.match(lifecycleLimits.cancellation, /既有确认/); assert.match(lifecycleLimits.cancellation, /不恢复/);
  }],
  ['all past success remains known after cancellation without relabeling plan completed', () => {
    const plan = success(); plan.state = 'cancelled'; plan.items = plan.items.map(row => ({ ...row, state: 'succeeded', confirmed_at: plan.ready_after }));
    const summary = fileLifecycleEvidence(plan, scope(plan)); assert.equal(summary.plan_state, 'cancelled'); assert.equal(summary.counts.known_absence, 2); assert.equal(summary.counts.unknown_absence, 0);
  }],
  ['absence never credits source size, unknown sources or recovery abandonment', () => {
    const plan = success(), summary = fileLifecycleEvidence(plan, scope(plan));
    assert.equal(summary.released_bytes, null); assert.equal(summary.unknown_source_absence, 'unknown');
    assert.match(lifecycleLimits.absence, /不代表释放/); assert.match(lifecycleLimits.unknown, /放弃恢复不等于删除/); assert.match(lifecycleLimits.read_only, /不发起删除/);
    assert.equal('size_bytes' in summary, false);
  }],
  ['receipt identity comes only from exact selected item GET binding, never fabricated receipt item id', () => {
    const plan = success(), item = plan.items[0], bound = page(plan);
    assert.equal(bound.binding.method, 'GET'); assert.equal(bound.binding.path, '/object-retirement-items/' + item.id + '/receipts');
    assert.equal(bound.binding.plan_id, plan.id); assert.equal(bound.binding.item_id, item.id); assert.equal('item_id' in bound.items[0], false);
    const result = fileLifecycleReceiptEvidence(plan, scope(plan), item, [bound], 'complete');
    assert.equal(result.status, 'exact_current_absence'); assert.equal(result.exact_current_absence, true);
  }],
  ['wrong selected item id, version, ordinal, provider, role or generation is rejected before GET binding', () => {
    const plan = success(), item = plan.items[0];
    for (const patch of [{ id: id(99) }, { version: 99 }, { ordinal: 1 }, { provider: 'r2' as const }, { role: 'upload_draft' as const }, { generation: 2 }, { state: 'queued' as const }, { attempts: 99 }])
      assert.throws(() => fileLifecycleReceiptBinding(plan, scope(plan), { ...item, ...patch }));
  }],
  ['wrong plan item target scope hashes and request endpoint binding render unknown with no receipts', () => {
    const plan = success(), original = page(plan);
    const patches: Partial<LifecycleReceiptBinding>[] = [{ plan_id: id(99) }, { plan_version: 99 }, { target_id: id(99) }, { item_id: plan.items[1].id }, { item_version: 99 }, { scope_id: id(99) }, { scope_kind: 'folder' }, { snapshot_sha256: 'c'.repeat(64) }, { source_sha256: 'd'.repeat(64) }, { provider: 'r2' }, { ordinal: 1 }, { role: 'upload_draft' }, { generation: 2 }, { path: '/object-retirement-items/' + plan.items[1].id + '/receipts' }];
    for (const patch of patches) {
      const wrong = { ...original, binding: { ...original.binding, ...patch } };
      const result = fileLifecycleReceiptEvidence(plan, scope(plan), plan.items[0], [wrong], 'complete');
      assert.equal(result.status, 'unknown'); assert.equal(result.exact_current_absence, false); assert.equal(result.rows.length, 0);
      assert.throws(() => fileLifecycleReceiptPage(plan, scope(plan), plan.items[0], wrong.binding, wrong));
    }
  }],
  ['late receipt page cannot cross changed plan version target hash item version or generation', () => {
    const plan = success(), old = page(plan);
    const changed = [{ ...plan, version: 2 }, { ...plan, snapshot: { ...plan.snapshot, target_id: id(97) } }, { ...plan, snapshot_sha256: 'c'.repeat(64) }, { ...plan, items: [{ ...plan.items[0], version: 2 }, plan.items[1]] }, { ...plan, items: [{ ...plan.items[0], generation: 2 }, plan.items[1]] }];
    for (const current of changed) {
      assert.notEqual(fileLifecycleReceiptKey(fileLifecycleReceiptBinding(current, scope(current), current.items[0])), fileLifecycleReceiptKey(old.binding));
      assert.equal(fileLifecycleReceiptEvidence(current, scope(current), current.items[0], [old], 'complete').status, 'unknown');
    }
  }],
  ['old-generation confirmed_absent cannot confirm current generation even with identical time', () => {
    const plan = success(); plan.items[0].generation = 2;
    const result = fileLifecycleReceiptEvidence(plan, scope(plan), plan.items[0], [page(plan, plan.items[0], [receipt({ created_at: plan.items[0].confirmed_at! })])], 'complete');
    assert.equal(result.status, 'summary_absence'); assert.equal(result.exact_current_absence, false); assert.equal(result.rows[0].generation_relation, 'prior');
  }],
  ['future generation receipt is rejected instead of confirming older current item', () => {
    const plan = success(), future = { ...page(plan), items: [receipt({ generation: 2 })] };
    assert.throws(() => fileLifecycleReceiptPage(plan, scope(plan), plan.items[0], future.binding, future));
    assert.equal(fileLifecycleReceiptEvidence(plan, scope(plan), plan.items[0], [future], 'complete').status, 'unknown');
  }],
  ['bound receipt for another item cannot be borrowed by matching generation or close timestamp', () => {
    const plan = success(); plan.items[1] = { ...plan.items[1], state: 'succeeded', confirmed_at: plan.ready_after };
    const other = page(plan, plan.items[1], [receipt({ created_at: plan.ready_after })]);
    assert.equal(fileLifecycleReceiptEvidence(plan, scope(plan), plan.items[0], [other], 'complete').status, 'unknown');
  }],
  ['confirmed_absent receipt cannot override queued running failed or blocked current item', () => {
    for (const state of ['queued', 'running', 'failed', 'blocked'] as const) {
      const plan = success(); plan.items[0] = { ...plan.items[0], state, confirmed_at: null };
      assert.equal(fileLifecycleReceiptEvidence(plan, scope(plan), plan.items[0], [page(plan)], 'complete').status, 'unknown');
    }
  }],
  ['started retry failed and blocked outcomes do not count as current absence receipts', () => {
    for (const outcome of ['started', 'retry_scheduled', 'failed', 'blocked'] as const) {
      const plan = success(), result = fileLifecycleReceiptEvidence(plan, scope(plan), plan.items[0], [page(plan, plan.items[0], [receipt({ outcome })])], 'complete');
      assert.equal(result.status, 'summary_absence'); assert.equal(result.exact_current_absence, false);
    }
  }],
  ['more pages and not loaded remain partial evidence without claiming no other receipts', () => {
    const plan = success(); assert.equal(lifecycleCoverage(false, false), 'not_loaded'); assert.equal(lifecycleCoverage(true, true), 'partial'); assert.equal(lifecycleCoverage(true, undefined), 'partial'); assert.equal(lifecycleCoverage(true, false, true), 'partial'); assert.equal(lifecycleCoverage(true, false), 'complete');
    const more = fileLifecycleReceiptEvidence(plan, scope(plan), plan.items[0], [page(plan, plan.items[0], [receipt()], 'opaque-next')], 'complete');
    assert.equal(more.coverage, 'partial'); assert.equal(more.exact_current_absence, true);
    const notLoaded = fileLifecycleReceiptEvidence(plan, scope(plan), plan.items[0], undefined, 'not_loaded'); assert.equal(notLoaded.status, 'summary_absence'); assert.equal(notLoaded.coverage, 'not_loaded');
    assert.match(lifecycleCoverageLabel('not_loaded'), /部分证据/); assert.match(lifecycleCoverageLabel('partial'), /未知/);
  }],
  ['empty loaded receipts and missing or inconsistent coverage never imply absence', () => {
    const plan = retirementPlan(), empty = page(plan, plan.items[0], []);
    assert.equal(fileLifecycleReceiptEvidence(plan, scope(plan), plan.items[0], [empty], 'complete').status, 'unconfirmed');
    assert.equal(fileLifecycleReceiptEvidence(plan, scope(plan), plan.items[0], [], 'complete').status, 'unknown');
    assert.equal(fileLifecycleReceiptEvidence(plan, scope(plan), plan.items[0], [empty], 'not_loaded').status, 'unknown');
  }],
  ['duplicate and malformed receipt rows fail closed across loaded pages', () => {
    const plan = success(), bound = page(plan);
    assert.equal(fileLifecycleReceiptEvidence(plan, scope(plan), plan.items[0], [bound, bound], 'complete').status, 'unknown');
    for (const patch of [{ id: 'bad' }, { attempt: 0 }, { generation: 0 }, { created_at: 'not-a-date' }]) assert.throws(() => page(plan, plan.items[0], [receipt(patch)]));
  }],
  ['unknown error raw values are not expanded in projections or safe copy', () => {
    const raw = 'private bucket/path token=not-for-display', plan = success(); plan.items[0].last_error = raw;
    const summary = fileLifecycleEvidence(plan, scope(plan)), result = fileLifecycleReceiptEvidence(plan, scope(plan), plan.items[0], [page(plan, plan.items[0], [receipt({ error_code: raw })])], 'complete');
    assert.equal(JSON.stringify(summary).includes(raw), false); assert.equal(JSON.stringify(result).includes(raw), false);
    assert.match(lifecycleErrorReason(raw)!, /未识别/); assert.match(lifecycleErrorReason('LEGAL_HOLD')!, /法务保留/); assert.equal(lifecycleErrorReason(null), null);
  }],
];
