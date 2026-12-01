import type { components } from './api';
import { makeFileRecovery } from './file-recovery';
import { fileCreateFormats, fileCreateReceipt, fileUpdateReceipt, officeCreateKind, type FileCreateView, type FileUpdateView } from './file-update';

type S = components['schemas'];
export type FileDraftView = FileUpdateView | FileCreateView;
export type FileDraftStagePhase = 'upload' | 'verification' | 'scan' | 'promotion' | 'ready' | 'saved' | 'blocked' | 'abandoned' | 'committed' | 'not_selected' | 'reconcile' | 'unknown';
export type FileDraftSelection = 'selectable' | 'denied' | 'unknown';
export interface FileDraftStageInput {
  run?: S['Run'];
  conversation?: S['Conversation'];
  actor?: string;
  draftID?: string;
  /** A receipt can render stages without possessing recovery-selection context. */
  value?: FileDraftView;
  draft?: S['AgentFileDraft'];
}
export interface FileDraftStageProjection {
  readonly phase: FileDraftStagePhase;
  readonly label: string;
  readonly detail: string;
  readonly selection: FileDraftSelection;
  readonly selectionCode: string;
  readonly selectionReason: string;
  readonly originalAuthorization: string;
  readonly references: ReadonlyArray<Readonly<{ label: string; value: string }>>;
}

const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const hash = /^[0-9a-f]{64}$/;
const stopped = new Set(['succeeded', 'failed', 'cancelled']);
const runStates = new Set(['queued', 'running', 'awaiting_approval', 'committing', ...stopped, 'interrupted']);
const draftStates = new Set(['created', 'uploading', 'finalizing', 'verifying', 'scanning', 'promoting', 'ready', 'committed', 'blocked', 'failed', 'expired', 'aborted']);
const scanStates = new Set(['pending', 'clean', 'quarantined', 'blocked', 'infected', 'unscannable', 'waived', 'failed', 'unknown']);
const pendingScans = new Set(['pending', 'failed', 'unknown']);
const authNote = (state: string | undefined): string => state === 'current'
  ? '原授权仅绑定原登录；阶段说明和选择草稿都不会延续原运行授权。'
  : state === 'changed' || state === 'legacy_unbound'
    ? '原授权已失效或历史未绑定，不能续用；这不自动阻止明确建立新运行。新请求仍须当前登录、目标、依赖和权限重核。'
    : '原授权来源未知；不据此续用旧授权。新请求必须独立核对当前登录、目标、依赖与权限。';
const stages: Record<Exclude<FileDraftStagePhase, 'unknown'>, readonly [string, string]> = {
  upload: ['上传记录', '已登记准确草稿，临时上传尚未完成；登记内容摘要不等于扫描通过或正式提交。'],
  verification: ['完整性校验阶段', '临时上传正在完成或校验，仍须扫描、正式候选与准确提交回执。'],
  scan: ['扫描待核对', '扫描尚未通过；等待、失败或未知都不等于安全，也不构成正式提交。恢复选择仍按既有规则独立判断并在发送时重扫。'],
  promotion: ['正式候选准备阶段', '正在准备正式存储候选；候选准备不等于正式文件版本已提交。'],
  ready: ['候选已就绪，尚未提交', 'ready 或 plan_hash 仅是候选／固定计划证据，不是 commit；必须另有准确正式操作与版本回执。'],
  saved: ['临时上传已结束，保存内容待重核', '临时上传 expired、failed 或 aborted 不等于保存的草稿内容丢失。是否允许选择由现记录判断，实际恢复仍须发送时重新核对。'],
  blocked: ['草稿或扫描阻断', '保留准确草稿历史；不可把阻断、隔离、风险或扫描豁免变成新的恢复授权。'],
  abandoned: ['已永久放弃恢复', '这是不可重新启用的永久恢复屏障，不是删除回执，也不证明存储已清理或空间已释放。'],
  committed: ['准确正式版本已提交', '正式操作、草稿内容摘要、计划与正式版本相互匹配；已提交版本不是草稿恢复来源。此回执不代表整个业务或副本复制已验收。'],
  not_selected: ['本请求的另一草稿已提交', '正式回执指向另一准确草稿；本草稿没有因此成为正式版本，也不能从已提交请求恢复。'],
  reconcile: ['原运行中断，待对账', 'interrupted 不是已明确结束；须先读取并对账实际操作和版本结果，不得按 stopped 选择恢复或重放提交。'],
};

function sameValue(a: unknown, b: unknown): boolean {
  // API receipts are JSON values. Compare copies without rewriting either snapshot.
  if (a === b) return true;
  try { return JSON.stringify(a) === JSON.stringify(b); } catch { return false; }
}
function validDraft(d: S['AgentFileDraft']): boolean {
  return !!d && uuid.test(d.id) && hash.test(d.content_sha256) && typeof d.size_bytes === 'string' && /^[0-9]+$/.test(d.size_bytes)
    && !!d.diff && typeof d.diff === 'object' && draftStates.has(d.state) && scanStates.has(d.scan_state)
    && (d.plan_hash === null || typeof d.plan_hash === 'string' && hash.test(d.plan_hash))
    && (d.result_version_id === null || typeof d.result_version_id === 'string' && uuid.test(d.result_version_id))
    && (d.recovery_abandoned === undefined || typeof d.recovery_abandoned === 'boolean');
}
function validView(v: FileDraftView): boolean {
  if (!v || !uuid.test(v.run_id) || !hash.test(v.intent_sha256) || !v.target || !uuid.test(v.target.folder_id)
    || !v.target.name?.trim() || !fileCreateFormats.some(row => row[0] === v.target.media_type)
    || !Array.isArray(v.drafts) || v.drafts.length > 3 || !v.drafts.every(validDraft)
    || new Set(v.drafts.map(d => d.id)).size !== v.drafts.length || !['authorized', 'committed'].includes(v.status)) return false;
  if ('base_version_id' in v) {
    if (!uuid.test(v.file_id) || !uuid.test(v.base_version_id) || !Number.isSafeInteger(v.file_version) || v.file_version < 1) return false;
  } else if (!Number.isSafeInteger(v.target.folder_version) || v.target.folder_version! < 1) return false;
  const r = v.recovery;
  if (r !== undefined && (!r || !uuid.test(r.source_run_id) || r.source_run_id === v.run_id || !uuid.test(r.draft_id)
    || !hash.test(r.content_sha256) || !hash.test(r.recovery_sha256) || !Number.isSafeInteger(r.depth) || r.depth < 1 || r.depth > 8)) return false;
  const kind = officeCreateKind(v.target.media_type);
  return v.drafts.every(d => !kind ? !d.diff.office : !!d.diff.office && d.diff.office.kind === kind
    && d.diff.office.adapter === ('base_version_id' in v ? 'agent-office-edit-v1' : 'agent-office-create-v1')
    && hash.test(d.diff.office.template_sha256) && hash.test(d.diff.office.workspace_sha256)
    && Number.isSafeInteger(d.diff.office.unit_count) && d.diff.office.unit_count >= 0 && d.diff.office.unit_count <= 2000
    && Array.isArray(d.diff.office.warnings) && d.diff.office.warnings.length <= 20
    && d.diff.office.warnings.every(w => typeof w === 'string' && w.length <= 2000));
}
function consistentResult(v: FileDraftView): boolean {
  if (v.status === 'authorized') return v.operation_id === null && v.result === null
    && v.drafts.every(d => d.state !== 'committed' && d.result_version_id === null && (!['ready', 'promoting'].includes(d.state) || d.scan_state === 'clean'));
  if (!v.operation_id || !uuid.test(v.operation_id) || !v.result?.file || !v.result.file_version) return false;
  const result = v.result, version = result.file_version;
  if (!uuid.test(result.file.id) || !uuid.test(version.id) || !hash.test(version.sha256)) return false;
  const committed = v.drafts.filter(d => d.state === 'committed' || d.result_version_id !== null);
  if (committed.length !== 1 || committed[0].state !== 'committed' || committed[0].result_version_id !== version.id
    || committed[0].content_sha256 !== version.sha256 || committed[0].size_bytes !== version.size_bytes
    || committed[0].scan_state !== 'clean' || !committed[0].plan_hash) return false;
  // Reuse the existing exact commit receipt checks, omitting only prior recovery provenance.
  try {
    if ('base_version_id' in v) {
      const { recovery: _recovery, ...plain } = v;
      return fileUpdateReceipt({ id: v.run_id, file_update: plain } as S['Run'], { file_id: v.file_id, base_version_id: v.base_version_id, expected_file_version: v.file_version });
    }
    const { recovery: _recovery, ...plain } = v;
    return fileCreateReceipt({ id: v.run_id, file_create: plain } as S['Run'], { folder_id: v.target.folder_id, expected_folder_version: v.target.folder_version!, name: v.target.name, media_type: v.target.media_type });
  } catch { return false; }
}
function references(v?: FileDraftView, d?: S['AgentFileDraft']): FileDraftStageProjection['references'] {
  const out: { label: string; value: string }[] = [];
  const add = (label: string, value: unknown) => { if (typeof value === 'string' && value) out.push({ label, value }); };
  add('原运行', v?.run_id); add('准确草稿', d?.id); add('草稿内容 SHA-256', d?.content_sha256);
  add('固定计划 SHA-256（不等于提交）', d?.plan_hash);
  if (v && 'base_version_id' in v) { add('目标文件', v.file_id); add('准确基础版本', v.base_version_id); }
  add('草稿登记的结果版本', d?.result_version_id); add('请求登记的正式操作', v?.operation_id);
  add('请求登记的正式版本', v?.result?.file_version?.id);
  if (v?.recovery) {
    add('上次恢复来源运行', v.recovery.source_run_id); add('上次恢复来源草稿', v.recovery.draft_id);
    add('上次恢复内容 SHA-256', v.recovery.content_sha256); add('上次恢复凭据 SHA-256', v.recovery.recovery_sha256);
  }
  return out;
}
function deniedReason(run: S['Run'], v: FileDraftView, d: S['AgentFileDraft'], conversation: S['Conversation'], actor: string): readonly [string, string] {
  if (run.state === 'interrupted') return ['reconcile', stages.reconcile[1]];
  if (d.recovery_abandoned) return ['abandoned', stages.abandoned[1]];
  if (v.status === 'committed' || d.state === 'committed' || d.result_version_id !== null) return ['committed', '已有正式操作或版本回执；不能将已提交请求或版本作为恢复来源。'];
  if (!stopped.has(run.state)) return ['not_stopped', '原运行尚未明确结束；仅 succeeded、failed、cancelled 的未提交草稿可按现记录核对选择。'];
  if (conversation.type !== 'private' || conversation.state !== 'active' || conversation.creator_id !== actor || run.actor_id !== actor || run.conversation_id !== conversation.id)
    return ['context_mismatch', '必须是本人当前有效私密会话中的准确原运行，不能跨会话或代他人选择。'];
  if ((v.recovery?.depth ?? 0) >= 8) return ['depth_limit', '恢复来源已达 8 层，不能继续延长恢复链。'];
  if (d.state === 'blocked' || !pendingScans.has(d.scan_state) && d.scan_state !== 'clean') return ['scan_blocked', '既有恢复规则拒绝此草稿／扫描状态（含隔离、阻断、检出风险、无法扫描及人工豁免），不能选择恢复。'];
  return ['content_bounds', '准确草稿的保存内容凭据或大小不满足既有恢复边界；新建文本最多 48KiB，Office 或准确文件更新最多 1MiB，且至少 1 字节。'];
}

/** Pure read projection. It does not grant authority, mutate snapshots or send a command. */
export function fileDraftStage(input: FileDraftStageInput): FileDraftStageProjection {
  const run = input.run, runValue = run?.file_update ?? run?.file_create;
  const v = input.value ?? runValue;
  const d = input.draft ?? (Array.isArray(v?.drafts) ? v.drafts.find(row => row.id === input.draftID) : undefined);
  const note = authNote(v?.authorization_state), refs = references(v, d);
  const result = (phase: FileDraftStagePhase, selection: FileDraftSelection, selectionCode: string, selectionReason: string): FileDraftStageProjection => ({
    phase, label: phase === 'unknown' ? '阶段待核对' : stages[phase][0],
    detail: phase === 'unknown' ? '记录缺失、状态未知或准确结果相互矛盾；不能推断扫描通过、提交成功、内容丢失或恢复资格。' : stages[phase][1],
    selection, selectionCode, selectionReason, originalAuthorization: note, references: refs,
  });
  if (!v || !d || !validView(v) || !v.drafts.some(row => row.id === d.id && sameValue(row, d))
    || input.draftID !== undefined && input.draftID !== d.id || !consistentResult(v)
    || run && (!uuid.test(run.id) || !runStates.has(run.state) || !!run.file_update === !!run.file_create || !sameValue(v, runValue) || v.run_id !== run.id))
    return result('unknown', 'unknown', 'invalid_evidence', '准确运行、草稿、内容／计划摘要或提交结果缺失／矛盾；请重新读取原始记录。');
  let phase: FileDraftStagePhase;
  if (run?.state === 'interrupted') phase = 'reconcile';
  else if (d.recovery_abandoned) phase = 'abandoned';
  else if (v.status === 'committed') phase = d.result_version_id === v.result!.file_version.id ? 'committed' : 'not_selected';
  else if (d.state === 'blocked' || !pendingScans.has(d.scan_state) && d.scan_state !== 'clean') phase = 'blocked';
  else if (['expired', 'failed', 'aborted'].includes(d.state)) phase = 'saved';
  else if (d.state === 'created' || d.state === 'uploading') phase = 'upload';
  else if (d.state === 'finalizing' || d.state === 'verifying') phase = 'verification';
  else if (d.state === 'scanning' || d.scan_state !== 'clean') phase = 'scan';
  else if (d.state === 'promoting') phase = 'promotion';
  else phase = 'ready';
  if (!run || !input.conversation || !input.actor)
    return result(phase, 'unknown', 'missing_context', '缺少原运行／当前会话／本人身份上下文，恢复选择资格未知；只读阶段不能代替资格核对。');
  try {
    // Sole positive selection authority: exactly the existing request helper, always reviewed=true.
    makeFileRecovery(run, input.conversation, input.actor, d.id, true);
    return result(phase, 'selectable', 'current_record_allows_selection', '现记录允许选择；发送时仍须重核目标、基础版本、依赖、权限和当前登录，并重新上传、校验、扫描。不是保证恢复，也不续用原运行授权。');
  } catch {
    const [code, reason] = deniedReason(run, v, d, input.conversation, input.actor);
    return result(phase, 'denied', code, reason);
  }
}

/** Receipt-only rendering deliberately leaves selection unknown unless full context is supplied. */
export function fileDraftStageForRender(value: FileDraftView, draft: S['AgentFileDraft'], context: Omit<FileDraftStageInput, 'value' | 'draft' | 'draftID'> = {}): FileDraftStageProjection {
  return fileDraftStage({ ...context, value, draft });
}
