import assert from 'node:assert/strict';
import type { components } from '../src/api';
import { fileDraftStage, fileDraftStageForRender, type FileDraftStageInput, type FileDraftStagePhase } from '../src/file-draft-stage';
import { makeFileRecovery } from '../src/file-recovery';
import { fileCreateFormats } from '../src/file-update';

type S = components['schemas'];
const id = (n: number) => '17200000-0000-4000-8000-' + String(n).padStart(12, '0');
const actor = id(1), runID = id(2), draftID = id(3), fileID = id(4), baseID = id(5), conversationID = id(6), folderID = id(7), versionID = id(8);
const content = 'a'.repeat(64), intent = 'b'.repeat(64), plan = 'c'.repeat(64);
const conversation = { id: conversationID, type: 'private', creator_id: actor, state: 'active' } as S['Conversation'];
export function fileDraftStageFixture(mode: 'update' | 'text' | 'docx' | 'xlsx' | 'pptx' = 'update'): S['Run'] {
  const kind = mode === 'docx' || mode === 'xlsx' || mode === 'pptx' ? mode : null;
  const diff: S['AgentFileDiff'] = { start_char: 0, removed_chars: 0, added_chars: 7, removed_sha256: content, added_sha256: content, before: '', after: 'fixture', before_complete: true, after_complete: true, line_ending: 'lf', utf8_bom: false,
    ...(kind ? { office: { adapter: 'agent-office-create-v1' as const, kind, template_sha256: intent, workspace_sha256: plan, unit_count: 1, warnings: [] } } : {}) };
  const draft: S['AgentFileDraft'] = { id: draftID, content_sha256: content, size_bytes: '31', diff, state: 'expired', scan_state: 'pending', plan_hash: null, result_version_id: null };
  const target: S['AgentFileUpdateTarget'] = { folder_id: folderID, folder_version: 2, name: kind ? 'fixture.' + kind : 'fixture.md', media_type: kind ? fileCreateFormats[kind === 'docx' ? 2 : kind === 'xlsx' ? 3 : 4][0] : 'text/markdown', classification: 'internal' };
  const value: S['AgentFileCreateView'] = { run_id: runID, target, authorization_state: 'current', status: 'authorized', intent_sha256: intent, drafts: [draft], operation_id: null, result: null };
  return { id: runID, version: 3, actor_id: actor, conversation_id: conversationID, state: 'cancelled', ...(mode === 'update' ? { file_update: { ...value, file_id: fileID, base_version_id: baseID, file_version: 4 } } : { file_create: value }) } as S['Run'];
}
const view = (run: S['Run']) => (run.file_update ?? run.file_create)!;
const draft = (run: S['Run']) => view(run).drafts[0];
const stage = (run: S['Run'], extra: Partial<FileDraftStageInput> = {}) => fileDraftStage({ run, conversation, actor, draftID, ...extra });
const helperAllows = (run: S['Run']): boolean => { try { makeFileRecovery(run, conversation, actor, draftID, true); return true; } catch { return false; } };
function committedFixture(): S['Run'] {
  const run = fileDraftStageFixture(), v = run.file_update!;
  Object.assign(draft(run), { state: 'committed', scan_state: 'clean', plan_hash: plan, result_version_id: versionID });
  Object.assign(v, { status: 'committed', operation_id: id(9), result: { committed: true, file: { id: fileID, folder_id: folderID, name: 'fixture.md', classification: 'internal', version: 5, current_version_id: versionID }, file_version: { id: versionID, file_id: fileID, base_version_id: baseID, seq: 2, source: 'agent', scan_state: 'clean', sha256: content, size_bytes: '31', media_type: 'text/markdown' } } });
  return run;
}
function deepFreeze(value: unknown): void {
  if (!value || typeof value !== 'object' || Object.isFrozen(value)) return;
  for (const entry of Object.values(value)) deepFreeze(entry);
  Object.freeze(value);
}

export const fileDraftStageCases: ReadonlyArray<readonly [string, () => void | Promise<void>]> = [
  ['all three explicitly stopped states reuse recovery helper and never promise recovery', () => {
    for (const state of ['succeeded', 'failed', 'cancelled'] as const) {
      const run = fileDraftStageFixture(); run.state = state;
      assert.equal(helperAllows(run), true); assert.equal(stage(run).selection, 'selectable');
      assert.match(stage(run).selectionReason, /现记录允许选择/); assert.match(stage(run).selectionReason, /发送时仍须重核/); assert.match(stage(run).selectionReason, /不是保证恢复/);
    }
  }],
  ['interrupted remains reconciliation and every non-stopped state denies selection', () => {
    for (const state of ['queued', 'running', 'awaiting_approval', 'committing', 'interrupted'] as const) {
      const run = fileDraftStageFixture(); run.state = state;
      assert.equal(helperAllows(run), false); assert.equal(stage(run).selection, 'denied');
      if (state === 'interrupted') { assert.equal(stage(run).phase, 'reconcile'); assert.equal(stage(run).selectionCode, 'reconcile'); assert.match(stage(run).detail, /不是已明确结束/); }
    }
  }],
  ['changed and legacy authorization never renew old authority or automatically block new runs', () => {
    for (const authorization_state of ['current', 'changed', 'legacy_unbound'] as const) {
      const run = fileDraftStageFixture(); view(run).authorization_state = authorization_state;
      assert.equal(stage(run).selection === 'selectable', helperAllows(run)); assert.equal(stage(run).selection, 'selectable');
      assert.match(stage(run).selectionReason, /不续用原运行授权/);
      if (authorization_state !== 'current') assert.match(stage(run).originalAuthorization, /不自动阻止/);
    }
  }],
  ['abandonment is a permanent recovery barrier, never deletion or space credit', () => {
    const run = fileDraftStageFixture(); draft(run).recovery_abandoned = true;
    assert.equal(helperAllows(run), false); assert.equal(stage(run).selection, 'denied'); assert.equal(stage(run).phase, 'abandoned');
    assert.match(stage(run).detail, /永久恢复屏障/); assert.match(stage(run).detail, /不是删除回执/); assert.match(stage(run).detail, /不证明/);
  }],
  ['depth seven allows selection, eight denies, malformed provenance is unknown', () => {
    for (const depth of [7, 8]) {
      const run = fileDraftStageFixture(); view(run).recovery = { source_run_id: id(20), draft_id: id(21), content_sha256: content, recovery_sha256: intent, depth };
      assert.equal(stage(run).selection === 'selectable', helperAllows(run)); assert.equal(stage(run).selection, depth === 7 ? 'selectable' : 'denied');
    }
    for (const depth of [-1, 0, 1.5, 9, NaN]) { const run = fileDraftStageFixture(); view(run).recovery = { source_run_id: id(20), draft_id: id(21), content_sha256: content, recovery_sha256: intent, depth }; assert.equal(stage(run).selection, 'unknown'); }
  }],
  ['new text boundary is exactly one byte through 48KiB and update boundary is 1MiB', () => {
    for (const mode of ['text', 'update'] as const) for (const size of ['0', '1', '49152', '49153', '1048576', '1048577']) {
      const run = fileDraftStageFixture(mode); draft(run).size_bytes = size;
      assert.equal(stage(run).selection === 'selectable', helperAllows(run));
      assert.equal(stage(run).selection, BigInt(size) >= 1n && BigInt(size) <= (mode === 'text' ? 49152n : 1048576n) ? 'selectable' : 'denied');
    }
  }],
  ['all three Office creates preserve the 1MiB exact binary boundary', () => {
    for (const mode of ['docx', 'xlsx', 'pptx'] as const) for (const size of ['0', '1', '49153', '1048576', '1048577']) {
      const run = fileDraftStageFixture(mode); draft(run).size_bytes = size;
      assert.equal(stage(run).selection === 'selectable', helperAllows(run));
      assert.equal(stage(run).selection, BigInt(size) >= 1n && BigInt(size) <= 1048576n ? 'selectable' : 'denied');
    }
  }],
  ['all known scan denials use the same recovery helper and pending is not a safety claim', () => {
    for (const scan_state of ['quarantined', 'blocked', 'infected', 'unscannable', 'waived']) {
      const run = fileDraftStageFixture(); draft(run).scan_state = scan_state;
      assert.equal(helperAllows(run), false); assert.equal(stage(run).selection, 'denied'); assert.equal(stage(run).phase, 'blocked');
    }
    for (const scan_state of ['pending', 'clean', 'failed', 'unknown']) {
      const run = fileDraftStageFixture(); Object.assign(draft(run), { state: 'scanning', scan_state });
      assert.equal(stage(run).selection === 'selectable', helperAllows(run)); assert.equal(stage(run).phase, 'scan');
    }
  }],
  ['upload expiry failure and abort retain saved-content semantics without claiming content loss', () => {
    for (const state of ['expired', 'failed', 'aborted']) {
      const run = fileDraftStageFixture(); draft(run).state = state;
      assert.equal(stage(run).phase, 'saved'); assert.equal(stage(run).selection, 'selectable'); assert.match(stage(run).detail, /不等于.*内容丢失/);
    }
  }],
  ['upload verification scan promotion ready are distinct, and ready or plan is not commit', () => {
    const expected: readonly (readonly [string, FileDraftStagePhase])[] = [['created', 'upload'], ['uploading', 'upload'], ['finalizing', 'verification'], ['verifying', 'verification'], ['scanning', 'scan'], ['promoting', 'promotion'], ['ready', 'ready']];
    for (const [state, phase] of expected) { const run = fileDraftStageFixture(); Object.assign(draft(run), { state, scan_state: 'clean', plan_hash: plan }); assert.equal(stage(run).phase, phase); }
    const run = fileDraftStageFixture(); Object.assign(draft(run), { state: 'ready', scan_state: 'clean', plan_hash: plan });
    assert.match(stage(run).detail, /不是 commit/); assert.notEqual(stage(run).phase, 'committed');
  }],
  ['receipt-only rendering knows stage but never invents selection context', () => {
    const run = fileDraftStageFixture(); Object.assign(draft(run), { state: 'ready', scan_state: 'clean', plan_hash: plan });
    assert.equal(fileDraftStageForRender(view(run), draft(run)).phase, 'ready');
    for (const context of [{}, { run }, { run, actor }, { run, conversation }, { conversation, actor }]) {
      const value = fileDraftStageForRender(view(run), draft(run), context); assert.equal(value.selection, 'unknown'); assert.equal(value.selectionCode, 'missing_context');
    }
    assert.equal(fileDraftStageForRender(view(run), draft(run), { run, conversation, actor }).selection, 'selectable');
  }],
  ['exact current private actor and conversation restrictions remain unchanged', () => {
    const run = fileDraftStageFixture();
    for (const change of [{ type: 'project' }, { state: 'archived' }, { creator_id: id(30) }, { id: id(31) }]) assert.equal(stage(run, { conversation: { ...conversation, ...change } as S['Conversation'] }).selection, 'denied');
    assert.equal(stage(run, { actor: id(30) }).selection, 'denied');
    assert.equal(stage(run, { draftID: id(30) }).selection, 'unknown');
  }],
  ['unknown and malformed draft, run, plan and content evidence is never selectable', () => {
    for (const change of [{ id: 'bad' }, { content_sha256: 'bad' }, { plan_hash: 'bad' }, { size_bytes: 'NaN' }, { state: 'future_state' }, { scan_state: 'future_scan' }]) {
      const run = fileDraftStageFixture(); Object.assign(draft(run), change); assert.equal(stage(run).phase, 'unknown'); assert.equal(stage(run).selection, 'unknown');
    }
    const run = fileDraftStageFixture(); assert.equal(stage({ ...run, state: 'future_run' as S['Run']['state'] }).selection, 'unknown');
    assert.equal(stage({ ...run, file_create: view(run) }).selection, 'unknown');
    assert.equal(fileDraftStage({}).selection, 'unknown');
  }],
  ['contradictory operation or version markers do not manufacture a commit', () => {
    for (const mutate of [(r: S['Run']) => { view(r).operation_id = id(9); }, (r: S['Run']) => { draft(r).result_version_id = versionID; }, (r: S['Run']) => { draft(r).state = 'committed'; }, (r: S['Run']) => { view(r).status = 'committed'; }]) {
      const run = fileDraftStageFixture(); mutate(run); assert.equal(stage(run).phase, 'unknown'); assert.equal(stage(run).selection, 'unknown');
    }
  }],
  ['a matching commit pins exact operation draft content plan and formal version, never recovery', () => {
    const run = committedFixture(), projected = stage(run);
    assert.equal(projected.phase, 'committed'); assert.equal(projected.selection, 'denied');
    for (const value of [runID, draftID, content, plan, versionID, id(9), baseID]) assert.ok(projected.references.some(ref => ref.value === value));
    for (const change of [{ sha256: intent }, { id: id(22) }, { base_version_id: id(23) }, { scan_state: 'waived' }]) {
      const wrong = committedFixture(); Object.assign(view(wrong).result!.file_version, change); assert.equal(stage(wrong).phase, 'unknown');
    }
  }],
  ['a committed request cannot turn sibling drafts into committed versions or recovery sources', () => {
    const run = committedFixture(), sibling = { ...draft(run), id: id(40), state: 'ready', result_version_id: null };
    view(run).drafts.push(sibling); const projected = stage(run, { draftID: sibling.id });
    assert.equal(projected.phase, 'not_selected'); assert.equal(projected.selection, 'denied');
  }],
  ['render snapshots cannot substitute a stale run or different draft contents', () => {
    const run = fileDraftStageFixture(), stale = fileDraftStageFixture(); draft(stale).content_sha256 = intent;
    assert.equal(fileDraftStageForRender(view(stale), draft(stale), { run, conversation, actor }).selection, 'unknown');
    assert.equal(fileDraftStageForRender(view(run), { ...draft(run), content_sha256: intent }).selection, 'unknown');
  }],
  ['projection never mutates input snapshots or creates a recovery input command', () => {
    const run = fileDraftStageFixture(), before = JSON.stringify(run), c = { ...conversation };
    deepFreeze(run); deepFreeze(c);
    const a = fileDraftStage({ run, conversation: c, actor, draftID }), b = fileDraftStageForRender(view(run), draft(run));
    assert.equal(JSON.stringify(run), before); assert.equal(a.selection, 'selectable'); assert.equal(b.selection, 'unknown');
    assert.equal('reviewed' in a, false); assert.equal('command' in a, false); assert.equal('write' in a, false);
    assert.deepEqual(a, fileDraftStage({ run, conversation: c, actor, draftID }));
  }],
];
