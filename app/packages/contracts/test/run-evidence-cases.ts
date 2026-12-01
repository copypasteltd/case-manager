import assert from 'node:assert/strict';
import { runEvidence, type Run } from '../src/run-evidence';
const id = (n: number) => '00000000-0000-4000-8000-' + String(n).padStart(12, '0');
const hash = 'a'.repeat(64);
export const runEvidenceFixture = (patch: Record<string, unknown> = {}): Run => ({ id: id(1), conversation_id: id(2), actor_id: id(3), version: 2, last_event_seq: 2, state: 'succeeded', outcome: 'completed', profile_id: id(4), client_message_id: id(5), can_cancel: false, cancel_requested_at: null, expires_at: '2026-12-03T00:00:00Z', ...patch } as unknown as Run);
const base = () => ({ run_id: id(1), intent_sha256: hash, status: 'authorized', operation_id: null, result: null });
const fileCreate = () => ({ ...base(), status: 'committed', operation_id: id(9), target: { folder_id: id(6), name: 'exact.txt', classification: 'internal', media_type: 'text/plain' }, drafts: [{ id: id(7), content_sha256: hash, plan_hash: hash, result_version_id: id(8) }], result: { committed: true, file: { id: id(10), version: 1, current_version_id: id(8), folder_id: id(6), name: 'exact.txt', classification: 'internal' }, file_version: { id: id(8), file_id: id(10), seq: 1, base_version_id: null, sha256: hash, source: 'agent', scan_state: 'clean', media_type: 'text/plain' } } });
const mutation = () => ({ ...base(), tool: 'update_task', resource_type: 'task', resource_id: id(10), base_version: 1, arguments: { id: id(10), expected_version: 1, reason: 'exact', title: 'new' }, before: { id: id(10), version: 1 }, result_version: null });
const notification = () => ({ ...base(), kind: 'notification', operation_id: id(9), input: { request_id: id(6), expected_version: 2, reviewed: true, disclosed_to_group: true, body_sha256: hash, start_char: 0, max_chars: 10 }, preview: { request_id: id(6), run_id: id(20), run_version: 2, body_sha256: hash, total_chars: 10 }, result: { id: id(21), delivery_id: id(22), run_id: id(20), body_sha256: hash, start_char: 0, max_chars: 10 } });
const receipt = (run: Run) => runEvidence(run).receipts[0];
export const runEvidenceCases: ReadonlyArray<readonly [string, () => void | Promise<void>]> = [
  ['run succeeded and completed are reported but never promoted to whole business acceptance', () => {
    const value = runEvidence(runEvidenceFixture());
    assert.match(value.state, /运行已结束/); assert.match(value.outcome, /不代表整项业务完成/);
    assert.equal(value.receipts.length, 0); assert.match(value.unknowns.join(' '), /通用工具receipt.*未知/);
    assert.match(value.notice, /入队均不等于/);
  }],
  ['all run lifecycle and outcome values retain their independent meaning', () => {
    for (const state of ['queued', 'running', 'awaiting_approval', 'committing', 'succeeded', 'failed', 'cancelled', 'interrupted']) assert.notEqual(runEvidence(runEvidenceFixture({ state })).state, '运行状态未知');
    for (const outcome of ['draft', 'pending', 'awaiting_input', 'completed', 'conflict', 'denied', 'failed']) assert.notEqual(runEvidence(runEvidenceFixture({ outcome })).outcome, '运行结果分类未返回或未知');
    const value = runEvidence(runEvidenceFixture({ state: '<raw-state>', outcome: '<raw-outcome>', safe_error_code: 'private-error' }));
    assert.equal(value.state, '运行状态未知'); assert.equal(value.outcome, '运行结果分类未返回或未知'); assert.ok(!JSON.stringify(value).includes('private-error'));
  }],
  ['malformed run identities and event versions hide all correlated receipts and refs', () => {
    for (const patch of [{ id: 'bad' }, { conversation_id: 'bad' }, { actor_id: 'bad' }, { version: 0 }, { last_event_seq: 1 }]) {
      const value = runEvidence(runEvidenceFixture({ file_create: fileCreate(), result_refs: [{ type: 'file', id: id(10) }], ...patch }));
      assert.equal(value.receipts.length, 0); assert.equal(value.resultRefs.length, 0); assert.match(value.state, /未核对/);
    }
    for (const value of [null, [], {}, false]) assert.equal(runEvidence(value as unknown as Run).receipts.length, 0);
  }],
  ['authorized file drafts are not committed versions and formal receipt pins exact file and version', () => {
    const value = fileCreate();
    const pending = receipt(runEvidenceFixture({ file_create: { ...value, status: 'authorized', operation_id: null, result: null } }));
    assert.match(pending.status, /尚无正式版本/);
    const committed = receipt(runEvidenceFixture({ file_create: value }));
    assert.equal(committed.evidence, 'observed'); assert.ok(committed.facts.includes('正式版本编号 ' + id(8)));
    for (const result of [{ ...value.result, committed: false }, { ...value.result, file_version: { ...value.result.file_version, file_id: id(99) } }, { ...value.result, file: { ...value.result.file, current_version_id: id(99) } }]) assert.equal(receipt(runEvidenceFixture({ file_create: { ...value, result } })).evidence, 'unknown');
  }],
  ['file updates require their actual original file and exact base-version relationship', () => {
    const value = fileCreate(), update = { ...value, file_id: id(10), file_version: 2, base_version_id: id(11), result: { ...value.result, file: { ...value.result.file, version: 3 }, file_version: { ...value.result.file_version, seq: 3, base_version_id: id(11) } } };
    assert.equal(receipt(runEvidenceFixture({ file_update: update })).evidence, 'observed');
    assert.equal(receipt(runEvidenceFixture({ file_update: { ...update, file_id: id(99) } })).evidence, 'unknown');
  }],
  ['every specialized view rejects another run identity and arbitrary status', () => {
    for (const key of ['file_update', 'file_create', 'mutation', 'oa_request', 'post_write', 'business_draft', 'business_revision', 'contract_body', 'fixed_delivery']) {
      assert.equal(receipt(runEvidenceFixture({ [key]: { ...base(), run_id: id(99) } })).evidence, 'unknown');
      assert.equal(receipt(runEvidenceFixture({ [key]: { ...base(), status: 'arbitrary-raw-status' } })).evidence, 'unknown');
    }
  }],
  ['mixed incompatible receipts are unknown rather than merged into one successful run', () => {
    const value = runEvidence(runEvidenceFixture({ file_create: fileCreate(), mutation: mutation() }));
    assert.equal(value.receipts.length, 2); assert.ok(value.receipts.every(x => x.evidence === 'unknown'));
    assert.match(value.unknowns.join(' '), /不兼容/);
  }],
  ['project mutation shows only its ordinary exact operation receipt, not independent acceptance', () => {
    const value = mutation(); assert.match(receipt(runEvidenceFixture({ mutation: value })).status, /尚无提交/);
    const result = { ...value, status: 'committed', operation_id: id(9), result_version: 2, result: { id: id(10), version: 2, title: 'new' } };
    assert.match(receipt(runEvidenceFixture({ mutation: result })).status, /不代表独立验收/);
    assert.equal(receipt(runEvidenceFixture({ mutation: { ...result, result: { ...result.result, id: id(99) } } })).evidence, 'unknown');
  }],
  ['OA text drafted is a proposal while authorized submission has no approval receipt', () => {
    const draft = { ...base(), kind: 'contract', business_id: id(10), tool: 'draft_business_text', status: 'drafted', text_draft: { draft_sha256: hash, operation_id: null, result: null } };
    assert.match(receipt(runEvidenceFixture({ oa_request: draft })).status, /尚未人工采纳/);
    assert.match(receipt(runEvidenceFixture({ oa_request: { ...base(), kind: 'contract', business_id: id(10), tool: 'submit_request' } })).status, /尚无普通业务回执/);
    assert.equal(receipt(runEvidenceFixture({ oa_request: { ...draft, text_draft: { ...draft.text_draft, draft_sha256: 'bad' } } })).evidence, 'unknown');
  }],
  ['knowledge draft receipt never becomes published and binds the exact revision', () => {
    const post = { ...base(), status: 'committed', operation_id: id(9), input: { tool: 'draft_post', title: 'exact', type: 'article', classification: 'internal' }, before: { scope: { project_id: null }, post: null }, result: { id: id(10), version: 1, project_id: null, title: 'exact', type: 'article', classification: 'internal', state: 'draft', published_revision_id: null, current_revision_id: id(11), content_hash: hash, author_id: id(3) } };
    const value = receipt(runEvidenceFixture({ post_write: post })); assert.equal(value.evidence, 'observed'); assert.match(value.status, /不代表已发布/); assert.ok(value.facts.includes('正式修订编号 ' + id(11)));
    assert.equal(receipt(runEvidenceFixture({ post_write: { ...post, result: { ...post.result, current_revision_id: 'bad' } } })).evidence, 'unknown');
  }],
  ['business draft receipt remains draft and revision receipt remains awaiting human business steps', () => {
    const input = { kind: 'contract', arguments: { project_id: null, classification: 'internal', title: 'exact', notes: 'draft', reason: 'reviewed' } }, result = { id: id(10), kind: 'contract', version: 1, revision_id: id(11), content_hash: hash, title: 'exact', project_id: null, classification: 'internal', state: 'draft', content: { title: 'exact', notes: 'draft' } };
    const draft = { ...base(), status: 'committed', operation_id: id(9), input, result };
    assert.match(receipt(runEvidenceFixture({ business_draft: draft })).status, /待人工核对/);
    const revision = { ...draft, input: { ...input, resource_id: id(10), expected_version: 1, base_revision_id: id(12) }, basis: { project_id: null, classification: 'internal' }, result: { ...result, version: 2 } };
    assert.equal(receipt(runEvidenceFixture({ business_revision: revision })).evidence, 'observed');
    assert.equal(receipt(runEvidenceFixture({ business_revision: { ...revision, result: { ...revision.result, id: id(99) } } })).evidence, 'unknown');
  }],
  ['fixed notification uses existing correlated helper and reports queued rather than delivered', () => {
    const value = notification(), summary = receipt(runEvidenceFixture({ fixed_delivery: value }));
    assert.equal(summary.evidence, 'observed'); assert.match(summary.status, /实际送达未知/); assert.ok(summary.facts.includes('投递编号 ' + id(22)));
    for (const result of [{ ...value.result, run_id: id(99) }, { ...value.result, body_sha256: 'b'.repeat(64) }]) assert.equal(receipt(runEvidenceFixture({ fixed_delivery: { ...value, result } })).evidence, 'unknown');
    const scope = { ...base(), kind: 'scope_transfer', operation_id: id(9), input: { plan_id: id(6), expected_version: 1, plan_hash: hash, reviewed: true, authorized: true }, preview: null, result: { state: 'executed', old_authority_invalidated: true } };
    assert.match(receipt(runEvidenceFixture({ fixed_delivery: scope })).status, /旧授权已失效/);
  }],
  ['arbitrary result-ref types and prose never manufacture URLs or completion evidence', () => {
    const summary = runEvidence(runEvidenceFixture({ body: 'https://private.invalid/operation', result_refs: [{ type: 'https://private.invalid/x', id: id(10), version_id: id(11) }, { type: 'file', id: 'javascript:bad' }, { type: 'file', id: id(12), version_id: 'bad' }] }));
    assert.equal(summary.resultRefs.length, 1); assert.equal(summary.resultRefs[0].label, '未知类型引用');
    assert.ok(!JSON.stringify(summary).includes('https://private.invalid')); assert.ok(!('url' in summary.resultRefs[0])); assert.equal(summary.receipts.length, 0);
  }],
  ['read projection does not mutate nested receipt data or manufacture missing operation IDs', () => {
    const value = runEvidenceFixture({ fixed_delivery: notification() }), before = JSON.stringify(value);
    const freeze = (v: unknown): void => { if (v && typeof v === 'object') { Object.values(v).forEach(freeze); Object.freeze(v); } }; freeze(value);
    runEvidence(value); assert.equal(JSON.stringify(value), before);
    const unknown = receipt(runEvidenceFixture({ mutation: { ...mutation(), status: 'committed', result_version: 2, result: { id: id(10), version: 2 } } }));
    assert.equal(unknown.evidence, 'unknown'); assert.deepEqual(unknown.facts, []);
  }],
];
