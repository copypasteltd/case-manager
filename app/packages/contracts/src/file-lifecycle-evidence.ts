import { checkedCompletedDraftRetirementPlan, checkedRetirementPlan, checkedCleanupReceipts, retirementBlockers, retirementKinds, type RetirementItem, type RetirementPlan } from './object-retirement';
import type { CleanupReceipt } from './multipart-cleanup';

type ReadonlyEvidence<T> = T extends readonly (infer V)[] ? readonly ReadonlyEvidence<V>[] : T extends object ? { readonly [K in keyof T]: ReadonlyEvidence<T[K]> } : T;
export type LifecyclePlan = ReadonlyEvidence<RetirementPlan>;
export type LifecycleItem = ReadonlyEvidence<RetirementItem>;
export type LifecycleReceipt = ReadonlyEvidence<CleanupReceipt>;
export type LifecycleScope = Readonly<{ kind: 'file' | 'folder'; id: string; plan_id: string }>;
export type LifecycleCoverage = 'not_loaded' | 'partial' | 'complete';

export const lifecycleLimits = Object.freeze({
  absence: '已确认已知对象不存在，不代表释放了多少空间或字节，也不代表业务验收完成。',
  unknown: '未知来源、未知孤儿、未列入本清单的派生对象与其他清单均不在此确认范围；放弃恢复不等于删除或空间释放。',
  cancellation: '停止仅影响剩余操作；既有确认与停用屏障仍保留，不恢复已经处理的原件。',
  read_only: '仅解释当前读取到的固定清单和逐项回执；不批准、不重试、不恢复，也不发起删除。',
});

export function lifecycleCoverage(loaded: boolean, hasMore: boolean | undefined, failed = false): LifecycleCoverage {
  if (!loaded) return 'not_loaded';
  return !failed && hasMore === false ? 'complete' : 'partial';
}
export function lifecycleCoverageLabel(coverage: LifecycleCoverage): string {
  return coverage === 'complete' ? '已加载该查询的全部分页；不代表其他来源或清单完整。' : coverage === 'not_loaded' ? '尚未加载，当前为部分证据，不能据此断言没有回执或其他清单。' : '仅有部分分页或当前读取失败；未加载部分保持未知。';
}
export function lifecycleErrorReason(code: unknown): string | null {
  if (code === null || code === undefined || code === '') return null;
  return typeof code === 'string' && Object.prototype.hasOwnProperty.call(retirementBlockers, code)
    ? retirementBlockers[code]
    : '存在未识别的执行结果；请刷新并按当前权限核对，不展开原始错误内容。';
}

// Reuse the existing ordinary/file and completed-upload/folder validators. They
// only inspect their input; the cast bridges their older mutable type signature.
function checkedPlan(plan: LifecyclePlan, scope: LifecycleScope): LifecyclePlan {
  if (!scope || !scope.plan_id || !['file', 'folder'].includes(scope.kind)) throw new Error('生命周期清单的读取范围无效。');
  if (scope.kind === 'folder') checkedCompletedDraftRetirementPlan(plan as RetirementPlan, scope.id, scope.plan_id);
  else checkedRetirementPlan(plan as RetirementPlan, scope.id, scope.plan_id);
  return plan;
}
function selectedItem(plan: LifecyclePlan, item: LifecycleItem): LifecycleItem {
  const selected = plan.items.find(row => row.id === item?.id);
  if (!selected || selected.version !== item.version || selected.generation !== item.generation || selected.ordinal !== item.ordinal || selected.provider !== item.provider || selected.role !== item.role || selected.state !== item.state || selected.attempts !== item.attempts || selected.confirmed_at !== item.confirmed_at) throw new Error('原件执行项不属于当前固定清单或修订。');
  return selected;
}
function role(item: LifecycleItem): LifecycleItem['role'] | null {
  return item.role ?? null;
}
export function fileLifecycleEvidence(plan: LifecyclePlan, scope: LifecycleScope) {
  checkedPlan(plan, scope);
  const known = plan.items.filter(row => row.state === 'succeeded' && !!row.confirmed_at).length;
  const counts = Object.freeze({
    total: plan.items.length,
    observing: plan.items.filter(row => row.state === 'observing').length,
    queued: plan.items.filter(row => row.state === 'queued').length,
    executing: plan.items.filter(row => row.state === 'running').length,
    retry_wait: plan.items.filter(row => row.state === 'retry_wait').length,
    failed: plan.items.filter(row => row.state === 'failed').length,
    blocked: plan.items.filter(row => row.state === 'blocked').length,
    known_absence: known,
    unknown_absence: plan.items.length - known,
  });
  const states = { observing: '观察中，尚未批准执行', approved: '已批准；排队或执行不等于确认不存在', cancelled: '已停止剩余操作，保留已有确认', completed: '本固定清单的已知对象均已确认不存在' };
  return Object.freeze({
    scope: Object.freeze({ ...scope }),
    plan_id: plan.id, plan_version: plan.version, plan_state: plan.state, plan_state_label: states[plan.state],
    kind: plan.snapshot.kind, kind_label: retirementKinds[plan.snapshot.kind],
    target_id: plan.snapshot.target_id, source_sha256: plan.snapshot.source_sha256, snapshot_sha256: plan.snapshot_sha256,
    file_id: plan.snapshot.file_id ?? null, file_version: plan.snapshot.file_version,
    folder_id: plan.snapshot.folder_id ?? null, folder_version: plan.snapshot.folder_version ?? null,
    upload_version: plan.snapshot.upload_version ?? null, seq: plan.snapshot.seq,
    ready_after: plan.ready_after, approved_at: plan.approved_at, expires_at: plan.expires_at, cancelled_at: plan.cancelled_at,
    authorization_sequence: plan.authorization?.sequence ?? null,
    counts,
    items: Object.freeze(plan.items.map(item => Object.freeze({
      id: item.id, version: item.version, ordinal: item.ordinal, provider: item.provider, role: role(item), generation: item.generation,
      state: item.state, confirmed_at: item.confirmed_at, known_absence: item.state === 'succeeded' && !!item.confirmed_at,
      safe_reason: lifecycleErrorReason(item.last_error),
    }))),
    unknown_source_absence: 'unknown' as const,
    released_bytes: null,
  });
}

// CleanupReceipt deliberately has no item_id. Only the exact item's existing GET
// supplies membership; never join pooled receipts by time, provider, or generation.
export type LifecycleReceiptBinding = Readonly<{
  method: 'GET'; path: string; scope_kind: LifecycleScope['kind']; scope_id: string;
  plan_id: string; plan_version: number; snapshot_sha256: string; target_id: string; source_sha256: string;
  item_id: string; item_version: number; ordinal: number; provider: LifecycleItem['provider']; role: LifecycleItem['role'] | null; generation: number;
}>;
export function fileLifecycleReceiptBinding(plan: LifecyclePlan, scope: LifecycleScope, item: LifecycleItem): LifecycleReceiptBinding {
  checkedPlan(plan, scope);
  const selected = selectedItem(plan, item);
  return Object.freeze({
    method: 'GET', path: '/object-retirement-items/' + selected.id + '/receipts', scope_kind: scope.kind, scope_id: scope.id,
    plan_id: plan.id, plan_version: plan.version, snapshot_sha256: plan.snapshot_sha256, target_id: plan.snapshot.target_id, source_sha256: plan.snapshot.source_sha256,
    item_id: selected.id, item_version: selected.version, ordinal: selected.ordinal, provider: selected.provider, role: role(selected), generation: selected.generation,
  });
}
export function fileLifecycleReceiptKey(binding: LifecycleReceiptBinding): string {
  return JSON.stringify([binding.method, binding.path, binding.scope_kind, binding.scope_id, binding.plan_id, binding.plan_version, binding.snapshot_sha256, binding.target_id, binding.source_sha256, binding.item_id, binding.item_version, binding.ordinal, binding.provider, binding.role, binding.generation]);
}
function sameBinding(a: LifecycleReceiptBinding | undefined, b: LifecycleReceiptBinding): boolean {
  return !!a && a.method === b.method && a.path === b.path && a.scope_kind === b.scope_kind && a.scope_id === b.scope_id && a.plan_id === b.plan_id && a.plan_version === b.plan_version && a.snapshot_sha256 === b.snapshot_sha256 && a.target_id === b.target_id && a.source_sha256 === b.source_sha256 && a.item_id === b.item_id && a.item_version === b.item_version && a.ordinal === b.ordinal && a.provider === b.provider && a.role === b.role && a.generation === b.generation;
}
export type LifecycleBoundReceiptPage = Readonly<{
  binding: LifecycleReceiptBinding;
  items: readonly LifecycleReceipt[];
  next_cursor: string | null;
}>;
export function fileLifecycleReceiptPage(plan: LifecyclePlan, scope: LifecycleScope, item: LifecycleItem, binding: LifecycleReceiptBinding, page: Readonly<{ items: readonly LifecycleReceipt[]; next_cursor: string | null }>): LifecycleBoundReceiptPage {
  if (!sameBinding(binding, fileLifecycleReceiptBinding(plan, scope, item))) throw new Error('原件回执查询与当前清单、执行项或轮次不一致。');
  if (!page || !Array.isArray(page.items) || !(page.next_cursor === null || typeof page.next_cursor === 'string' && page.next_cursor.length > 0)) throw new Error('原件回执分页无效。');
  checkedCleanupReceipts([...page.items]);
  if (page.items.some(row => row.generation > item.generation)) throw new Error('回执轮次晚于当前原件执行项，请刷新核对。');
  return Object.freeze({ binding: Object.freeze({ ...binding }), items: Object.freeze(page.items.map(row => Object.freeze({ ...row }))), next_cursor: page.next_cursor });
}

const outcomes = { started: '开始核对已知对象', confirmed_absent: '已确认已知对象不存在', retry_scheduled: '已安排重试，尚未确认不存在', failed: '本次执行失败，尚未确认不存在', blocked: '受保护或已停止，尚未确认不存在' };
export function fileLifecycleReceiptEvidence(plan: LifecyclePlan, scope: LifecycleScope, item: LifecycleItem, pages: readonly LifecycleBoundReceiptPage[] | undefined, coverage: LifecycleCoverage) {
  type Row = Readonly<{ id: string; generation: number; attempt: number; outcome: LifecycleReceipt['outcome']; outcome_label: string; created_at: string; generation_relation: 'current' | 'prior'; safe_reason: string | null }>;
  const unknown = () => Object.freeze({ status: 'unknown' as const, message: '回执读取范围、清单、执行项、修订或轮次不一致；当前证据未知，请刷新核对。', known_absence: false, exact_current_absence: false, coverage: 'partial' as LifecycleCoverage, rows: Object.freeze([] as Row[]) });
  try {
    const expected = fileLifecycleReceiptBinding(plan, scope, item);
    if (!['not_loaded', 'partial', 'complete'].includes(coverage) || coverage === 'not_loaded' && !!pages?.length || coverage !== 'not_loaded' && !pages?.length) return unknown();
    for (const page of pages ?? []) {
      if (!sameBinding(page.binding, expected)) return unknown();
      fileLifecycleReceiptPage(plan, scope, item, page.binding, page);
    }
    const receipts = (pages ?? []).flatMap(page => page.items);
    checkedCleanupReceipts(receipts);
    const last = pages?.[pages.length - 1];
    const actualCoverage: LifecycleCoverage = coverage === 'complete' && last?.next_cursor ? 'partial' : coverage;
    const known = item.state === 'succeeded' && !!item.confirmed_at;
    const current = receipts.some(row => row.generation === item.generation && row.outcome === 'confirmed_absent');
    // A receipt alone cannot override a conflicting current item, including a
    // new generation that is queued, stopped or still executing.
    if (current && !known) return unknown();
    const exact = known && current;
    return Object.freeze({
      status: exact ? 'exact_current_absence' as const : known ? 'summary_absence' as const : 'unconfirmed' as const,
      message: exact ? '当前执行项的成功状态、确认时间与同轮 confirmed_absent 回执相符。' : known ? '清单已记录 succeeded 与确认时间；尚未加载到本执行项当前轮次的精确不存在回执。' : '当前执行项尚未确认已知对象不存在；批准、排队、执行或停止均不替代确认。',
      known_absence: known, exact_current_absence: exact, coverage: actualCoverage,
      rows: Object.freeze(receipts.map(row => Object.freeze({ id: row.id, generation: row.generation, attempt: row.attempt, outcome: row.outcome, outcome_label: outcomes[row.outcome], created_at: row.created_at, generation_relation: row.generation === item.generation ? 'current' as const : 'prior' as const, safe_reason: lifecycleErrorReason(row.error_code) }))),
    });
  } catch {
    return unknown();
  }
}
