import { sha256 } from '@noble/hashes/sha2.js';
import type { components } from './api';
import { contractBodyBytes } from './contract-body';
import { checkedOfficeArtifact, officeChanges, officeDocument, type OfficeKind } from './office-author';

type S = components['schemas'];
// Only local Office draft validation may keep a create form available. Never
// classify a server/transport/basis failure by its name, code or message text.
export class OfficeDraftInputError extends Error {
  readonly name = 'OfficeDraftInputError';
}
export function officeDraftDocument(kind: OfficeKind, title: string, content: string, table = ''): S['OfficeDocument'] {
  try { return officeDocument(kind, title, content, table); }
  catch (error) {
    if (error instanceof Error && (error.message === '请填写需要写入的内容。' || error.message === '内容过长，请分成较小文档。')) throw new OfficeDraftInputError(error.message);
    throw error;
  }
}
export function officeOperationUnavailable(error: unknown): boolean {
  return error != null && !(error instanceof OfficeDraftInputError);
}
export type OfficeSelection = { file: S['File']; head: S['FileVersion'] };
export type OfficeCapabilityInput = {
  platform: string;
  // Reuse the host's existing upload adapter; this is not installation evidence.
  platformOfficeUploadAvailable: boolean;
  file?: S['File'];
  head?: S['FileVersion'];
  folder?: S['Folder'];
  read?: S['OfficeRead'];
  unavailable?: boolean;
};
export type OfficeCapabilityFact = {
  source: 'source-supported' | 'unsupported' | 'unknown';
  state: 'unknown' | 'blocked' | 'source-supported' | 'read-confirmed' | 'eligible';
  label: string;
  detail: string;
  sourceRefs: readonly string[];
};
export const officeCapabilityLimits = {
  manual: { sourceBytes: 8 * 1024 * 1024, outputBytes: 12 * 1024 * 1024, workspaceUnits: 2000, workspaceValueBytes: 8192, workspaceContentBytes: 512 * 1024, sourceRef: 'app/backend/internal/files/office_author_models.go' },
  extraction: { sourceBytes: 8 * 1024 * 1024, sourceRef: 'app/backend/internal/files/text_extract.go' },
  secretary: { sourceBytes: 1024 * 1024, outputBytes: 1024 * 1024, editChanges: 64, structuredBytes: 48 * 1024, sourceRefs: ['app/backend/internal/files/agent_text.go', 'app/backend/internal/files/agent_office_edit.go', 'app/backend/internal/files/agent_office_create.go'] },
} as const;
export const officeCapabilityNotice = '以下只说明当前资料与源码支持事实，不授予写权限，也不证明服务已安装、真实样本通过或 Android APK 已验收。读取、正文提取、新建、准确片段编辑和草稿恢复是不同操作；不会重新排版，扫描、完整校验及人工正式提交仍独立进行。';
const mediaKinds = {
  'application/vnd.openxmlformats-officedocument.wordprocessingml.document': 'docx',
  'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': 'xlsx',
  'application/vnd.openxmlformats-officedocument.presentationml.presentation': 'pptx',
} as const;
const readSources = ['app/backend/internal/files/office_author_service.go', officeCapabilityLimits.manual.sourceRef] as const;
const editSources = [...readSources, 'app/backend/internal/files/office_author_edit.go'] as const;
const uuid = (v: unknown): v is string => typeof v === 'string' && /^[a-f0-9]{8}-[a-f0-9]{4}-[1-8][a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/.test(v);
const hash = (v: unknown): v is string => typeof v === 'string' && /^[a-f0-9]{64}$/.test(v);
const positive = (v: unknown): v is number => Number.isSafeInteger(v) && Number(v) > 0;
const bytes = (v: unknown, max: number): boolean => typeof v === 'string' && /^[1-9][0-9]*$/.test(v) && v.length <= String(max).length && Number(v) <= max;
export function officeMediaKind(media: unknown): OfficeKind | undefined {
  return typeof media === 'string' && Object.prototype.hasOwnProperty.call(mediaKinds, media) ? mediaKinds[media as keyof typeof mediaKinds] : undefined;
}
function selectedHead(file?: S['File'], head?: S['FileVersion']): boolean {
  return !!file && !!head && uuid(file.id) && positive(file.version) && file.state === 'active' && uuid(file.current_version_id) && head.file_id === file.id && head.id === file.current_version_id && positive(head.seq) && hash(head.sha256);
}
function authorSource(file?: S['File'], head?: S['FileVersion']): boolean {
  return selectedHead(file, head) && !!officeMediaKind(head?.media_type) && head?.scan_state === 'clean' && head.scan_waiver_ref === null && head.availability === 'available' && bytes(head.size_bytes, officeCapabilityLimits.manual.sourceBytes);
}
function platformWrites(input: OfficeCapabilityInput): boolean {
  return (input.platform === 'web' || input.platform === 'android') && input.platformOfficeUploadAvailable === true;
}
function textBytes(text: unknown, max: number): boolean {
  return typeof text === 'string' && text.length <= max && !/[\u0000-\u0008\u000b\u000c\u000e-\u001f\ufffe\uffff]/.test(text) && contractBodyBytes(text).length <= max;
}
// The server seals this exact ordered Go struct with sha256 empty. Match Go's
// JSON escaping, not a sorted-object digest or a digest of the original binary.
export function officeWorkspaceDigest(workspace: S['OfficeWorkspace']): string {
  const text = JSON.stringify({ adapter: workspace.adapter, kind: workspace.kind, units: workspace.units.map(unit => ({ id: unit.id, group: unit.group, label: unit.label, kind: unit.kind, value: unit.value, read_only: unit.read_only })), warnings: workspace.warnings, sha256: '' })
    .replace(/&/g, '\\u0026').replace(/</g, '\\u003c').replace(/>/g, '\\u003e').replace(/\u2028/g, '\\u2028').replace(/\u2029/g, '\\u2029');
  return Array.from(sha256(contractBodyBytes(text)), value => value.toString(16).padStart(2, '0')).join('');
}
function checkedWorkspace(workspace: S['OfficeWorkspace'], kind?: OfficeKind): S['OfficeWorkspace'] {
  if (!workspace || workspace.adapter !== 'office-author-v1' || !['docx', 'xlsx', 'pptx'].includes(workspace.kind) || kind && workspace.kind !== kind || !hash(workspace.sha256) || !Array.isArray(workspace.units) || workspace.units.length > officeCapabilityLimits.manual.workspaceUnits || !Array.isArray(workspace.warnings) || workspace.warnings.length > 64 || workspace.warnings.some(w => !textBytes(w, 8192))) throw new Error('Office 工作区未知或不完整，请重新读取准确依据。');
  const seen = new Set<string>(); let contentBytes = 0;
  for (const unit of workspace.units) {
    if (!unit || !hash(unit.id) || seen.has(unit.id) || !textBytes(unit.group, 8192) || !textBytes(unit.label, 8192) || !['text', 'number', 'boolean', 'formula'].includes(unit.kind) || !textBytes(unit.value, officeCapabilityLimits.manual.workspaceValueBytes) || typeof unit.read_only !== 'boolean') throw new Error('Office 内容片段身份或完整性未核实。');
    seen.add(unit.id); contentBytes += contractBodyBytes(unit.value).length;
  }
  if (contentBytes > officeCapabilityLimits.manual.workspaceContentBytes || officeWorkspaceDigest(workspace) !== workspace.sha256) throw new Error('Office 工作区摘要不一致，请重新读取准确依据。');
  return workspace;
}
export function checkedOfficeRead(value: S['OfficeRead'], selection: OfficeSelection): S['OfficeRead'] {
  const { file, head } = selection;
  if (!authorSource(file, head) || !value || !value.file || value.file.id !== file.id || value.file.version !== file.version || value.file.current_version_id !== head.id || value.version_id !== head.id || value.source_sha256 !== head.sha256 || typeof value.file.can_update !== 'boolean') throw new Error('读取结果不是所选文件的准确当前版本或完整原件摘要。');
  for (const key of ['folder_id', 'project_id', 'classification', 'name', 'state', 'legal_hold', 'updated_at'] as const) if (value.file[key] !== file[key]) throw new Error('文件位置、范围或当前依据已变化，请刷新后重新读取。');
  checkedWorkspace(value.workspace, officeMediaKind(head.media_type));
  return value;
}
export function officeCapabilities(input: OfficeCapabilityInput) {
  const { file, head, folder } = input;
  const discovered = !!file && file.state === 'active' && uuid(file.id) && uuid(file.current_version_id) && (/\.(docx|xlsx|pptx)$/i.test(file.name) || !!officeMediaKind(head?.media_type));
  const sourceReady = authorSource(file, head);
  const canAttemptRead = discovered && (!head || sourceReady);
  const canCreate = !file && !!folder && folder.state === 'active' && uuid(folder.id) && positive(folder.version) && folder.can_upload === true && platformWrites(input) && !input.unavailable;
  let readConfirmed = false;
  if (!input.unavailable && input.read && file && head) {
    try { checkedOfficeRead(input.read, { file, head }); readConfirmed = true; } catch { /* Unknown/mismatched workspaces never grant editing. */ }
  }
  const workspaceUnits = readConfirmed ? input.read!.workspace.units : [];
  const canEdit = readConfirmed && file?.can_update === true && input.read!.file.can_update === true && platformWrites(input) && workspaceUnits.some(unit => unit.read_only === false);
  const editableUnits = canEdit ? workspaceUnits.filter(unit => unit.read_only === false) : [];
  const manualKind = officeMediaKind(head?.media_type);
  const extractKind = typeof head?.media_type === 'string' ? officeMediaKind(head.media_type.split(';', 1)[0].trim().toLowerCase()) : undefined;
  const extractionSource = selectedHead(file, head) && !!extractKind && head?.scan_state === 'clean' && head.availability === 'available' && bytes(head.size_bytes, officeCapabilityLimits.extraction.sourceBytes);
  const sourceState = (supported: boolean): OfficeCapabilityFact['source'] => supported ? 'source-supported' : head ? 'unsupported' : 'unknown';
  const read: OfficeCapabilityFact = {
    source: sourceState(!!manualKind), state: readConfirmed ? 'read-confirmed' : canAttemptRead ? 'unknown' : 'blocked',
    label: readConfirmed ? '读取：准确当前工作区已核对' : '读取：尚未确认准确工作区',
    detail: '后缀只用于发现入口。服务仍须核对准确媒体类型、扫描 clean、可用原件、当前 HEAD 和 1 字节至 8MiB；读取成功不等于可编辑。', sourceRefs: readSources,
  };
  const extract: OfficeCapabilityFact = {
    source: sourceState(!!extractKind), state: extractionSource ? 'source-supported' : head ? 'blocked' : 'unknown', label: '正文提取：独立的只读派生层',
    detail: (extractKind === 'docx' ? 'DOCX 使用 docx-v2；' : extractKind ? 'XLSX/PPTX 使用 office-v1；' : '须核对真实媒体类型；') + '支持源码不代表本版本已提取成功；派生正文、缓存公式与版式限制均不授予原件编辑权限。', sourceRefs: [officeCapabilityLimits.extraction.sourceRef, 'app/backend/internal/files/docx_text.go'],
  };
  const create: OfficeCapabilityFact = {
    source: input.platform === 'web' || input.platform === 'android' ? 'source-supported' : input.platform === 'wechat' || input.platform === 'douyin' ? 'unsupported' : 'unknown', state: canCreate ? 'eligible' : 'blocked', label: '新建：独立目录上传权限',
    detail: '仅 Web/Android 原上传适配器和当前目录 can_upload 允许尝试新建；文件可读或 can_update 不会授予目录新建权限。微信/抖音 Office 始终只读。', sourceRefs: readSources,
  };
  const exactUnitEdit: OfficeCapabilityFact = {
    source: readConfirmed ? 'source-supported' : 'unknown', state: canEdit ? 'eligible' : input.unavailable || readConfirmed ? 'blocked' : 'unknown', label: canEdit ? '准确片段编辑：仅开放本工作区可写片段' : '准确片段编辑：未开放',
    detail: '必须成功核对所选 file id、文件版本、当前 HEAD、原件与工作区摘要，并且当前 can_update、读取回执 can_update、平台上传适配器和片段 read_only=false 同时成立。无依据、读取错误或未知适配器不显示编辑片段，也不生成/排队。', sourceRefs: editSources,
  };
  const recovery: OfficeCapabilityFact = {
    source: manualKind || !file ? 'source-supported' : 'unknown', state: 'source-supported', label: '恢复：独立秘书草稿与新运行授权',
    detail: '恢复须从本人准确停止草稿另行选择，核对原件/模板、不可变 recipe 和候选摘要，并重新授权新运行；不继承原运行权限，不由此工作区直接恢复。秘书原件/候选 ≤1MiB、编辑 1–64 项、结构化输入 ≤48KiB，不能套用人工原件 8MiB 上限。', sourceRefs: ['app/backend/internal/files/agent_office_edit.go', 'app/backend/internal/files/agent_office_create.go', 'app/packages/contracts/src/file-recovery.ts'],
  };
  return { entryVisible: file ? discovered : !!folder && folder.can_upload === true && platformWrites(input), canAttemptRead, canCreate, canEdit, canRender: file ? canEdit : canCreate, canQueue: file ? canEdit : canCreate, readConfirmed, editableUnits, read, extract, create, exactUnitEdit, recovery, limits: officeCapabilityLimits, notice: officeCapabilityNotice };
}
export function checkedOfficeEdit(input: OfficeCapabilityInput, values: Record<string, S['OfficeCell']>): S['OfficeEdit'] {
  const capability = officeCapabilities(input);
  if (!capability.canEdit || !input.file || !input.read) throw new Error('当前没有准确可写的 Office 依据，请重新读取。');
  const changes = officeChanges(input.read.workspace, values);
  if (changes.length < 1 || changes.length > officeCapabilityLimits.manual.workspaceUnits || changes.some(change => !textBytes(change.value, officeCapabilityLimits.manual.workspaceValueBytes))) throw new Error('请选择准确工作区内的可写修改，且遵守人工内容片段上限。');
  return { expected_version: input.file.version, base_version_id: input.read.version_id, source_sha256: input.read.source_sha256, workspace_sha256: input.read.workspace.sha256, changes };
}
export function checkedOfficeTargetArtifact(value: S['OfficeArtifact'], input: OfficeCapabilityInput): S['OfficeArtifact'] {
  const capability = officeCapabilities(input), artifact = checkedOfficeArtifact(value);
  if (!capability.canQueue || artifact.upload.folder_id !== (input.file?.folder_id ?? input.folder?.id)) throw new Error('候选文件不属于当前可写上传目标。');
  if (input.file ? artifact.upload.file_id !== input.file.id || artifact.upload.base_version_id !== input.file.current_version_id || artifact.name !== input.file.name || artifact.media_type !== input.head?.media_type : artifact.upload.file_id != null || artifact.upload.base_version_id != null) throw new Error('候选文件与准确文件/当前 HEAD 不一致。');
  checkedWorkspace(artifact.workspace, officeMediaKind(artifact.media_type));
  if (!officeMediaKind(artifact.media_type)) throw new Error('候选文件媒体类型未知。');
  return artifact;
}
