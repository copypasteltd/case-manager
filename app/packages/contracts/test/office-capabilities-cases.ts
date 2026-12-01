import assert from 'node:assert/strict';
import { checkedOfficeEdit, checkedOfficeRead, checkedOfficeTargetArtifact, officeCapabilities, officeCapabilityLimits, officeWorkspaceDigest, officeDraftDocument, officeOperationUnavailable, OfficeDraftInputError, type OfficeCapabilityInput } from '../src/office-capabilities';
import type { components } from '../src/api';
type S = components['schemas'];
const id = (n: number) => '00000000-0000-4000-8000-' + String(n).padStart(12, '0');
const media = 'application/vnd.openxmlformats-officedocument.wordprocessingml.document';
export function officeCapabilitiesFixture(): OfficeCapabilityInput & { file: S['File']; head: S['FileVersion']; read: S['OfficeRead'] } {
  const file: S['File'] = { id: id(1), version: 3, name: '真实.docx', folder_id: id(2), project_id: null, creator_id: id(8), classification: 'internal', created_at: '2026-12-01T00:00:00Z', updated_at: '2026-12-01T00:00:00Z', current_version_id: id(3), state: 'active', legal_hold: false, can_update: true, can_move: false, can_trash: false, can_restore: false, can_restore_history: false, can_view_history_restores: false };
  const head: S['FileVersion'] = { id: id(3), file_id: id(1), seq: 2, base_version_id: id(9), restored_from_version_id: null, original_name: file.name, size_bytes: '4096', sha256: 'a'.repeat(64), media_type: media, created_at: file.created_at, source: 'human', author_id: id(8), executor_id: id(8), scan_state: 'clean', scan_waiver_ref: null, availability: 'available', replica_state: 'verified', replicas: [] };
  const workspace: S['OfficeWorkspace'] = { adapter: 'office-author-v1', kind: 'docx', sha256: '', warnings: ['需在原编辑器核对版式'], units: [{ id: 'b'.repeat(64), group: '正文', label: '段落', kind: 'text', value: '可修改', read_only: false }, { id: 'c'.repeat(64), group: '正文', label: '缓存字段', kind: 'text', value: '保留原值', read_only: true }] };
  workspace.sha256 = officeWorkspaceDigest(workspace);
  return { platform: 'web', platformOfficeUploadAvailable: true, file, head, read: { file: { ...file }, version_id: head.id, source_sha256: head.sha256, workspace } };
}
function denied(input: OfficeCapabilityInput) { const c = officeCapabilities(input); assert.equal(c.canEdit, false); assert.equal(c.canRender, false); assert.equal(c.canQueue, false); assert.equal(c.editableUnits.length, 0); }
export const officeCapabilitiesCases: ReadonlyArray<readonly [string, () => void | Promise<void>]> = [
  ['suffix discovery grants neither media support nor editable units, even for spoofed files', () => {
    const f = officeCapabilitiesFixture(); const before = officeCapabilities({ ...f, head: undefined, read: undefined });
    assert.equal(before.entryVisible, true); assert.equal(before.canAttemptRead, true); assert.equal(before.exactUnitEdit.source, 'unknown'); denied({ ...f, head: undefined });
    for (const media_type of ['application/octet-stream', 'application/pdf', 'application/vnd.ms-word.document.macroEnabled.12', media + '; charset=utf-8']) denied({ ...f, head: { ...f.head, media_type } });
    denied({ ...f, head: { ...f.head, media_type: 'application/octet-stream' } });
  }],
  ['successful exact read permits only writable units and preserves readonly mixed content', () => {
    const f = officeCapabilitiesFixture(), c = officeCapabilities(f); assert.equal(checkedOfficeRead(f.read, { file: f.file, head: f.head }), f.read);
    assert.equal(c.readConfirmed, true); assert.equal(c.canEdit, true); assert.deepEqual(c.editableUnits.map(u => u.id), ['b'.repeat(64)]);
    const edit = checkedOfficeEdit(f, { ['b'.repeat(64)]: { kind: 'text', value: '改' }, ['c'.repeat(64)]: { kind: 'text', value: '不准改' }, unknown: { kind: 'text', value: '不准新增' } });
    assert.deepEqual(edit.changes, [{ id: 'b'.repeat(64), kind: 'text', value: '改' }]); assert.equal(edit.source_sha256, f.head.sha256);
    assert.equal(edit.workspace_sha256, f.read.workspace.sha256);
  }],
  ['readonly access still exposes the read entry but never render or upload queue', () => {
    const f = officeCapabilitiesFixture(), input = { ...f, file: { ...f.file, can_update: false } };
    assert.equal(officeCapabilities(input).entryVisible, true); assert.equal(officeCapabilities(input).canAttemptRead, true); denied(input);
    denied({ ...f, read: { ...f.read, file: { ...f.read.file, can_update: false } } });
    const workspace = { ...f.read.workspace, units: f.read.workspace.units.map(u => ({ ...u, read_only: true })) }; workspace.sha256 = officeWorkspaceDigest(workspace);
    denied({ ...f, read: { ...f.read, workspace } });
  }],
  ['unknown workspace adapter/kind and missing or errored basis fail closed', () => {
    const f = officeCapabilitiesFixture(); denied({ ...f, read: undefined }); denied({ ...f, unavailable: true });
    for (const patch of [{ adapter: 'future-adapter' }, { kind: 'unknown' }, { sha256: '' }, { units: null }, { warnings: null }]) denied({ ...f, read: { ...f.read, workspace: { ...f.read.workspace, ...patch } as S['OfficeWorkspace'] } });
  }],
  ['stale file, head, source, workspace and scope cannot be reused as edit authority', () => {
    const f = officeCapabilitiesFixture();
    for (const patch of [{ id: id(7) }, { version: 4 }, { current_version_id: id(7) }, { folder_id: id(7) }, { project_id: id(7) }, { classification: 'confidential' as const }, { state: 'trashed' as const }]) denied({ ...f, file: { ...f.file, ...patch } });
    for (const patch of [{ id: id(7) }, { file_id: id(7) }, { sha256: 'd'.repeat(64) }, { scan_state: 'pending' as const }, { scan_state: 'waived' as const }, { availability: 'quarantined' as const }, { size_bytes: '8388609' }, { size_bytes: '0' }]) denied({ ...f, head: { ...f.head, ...patch } });
    denied({ ...f, read: { ...f.read, version_id: id(7) } }); denied({ ...f, read: { ...f.read, source_sha256: 'd'.repeat(64) } });
    denied({ ...f, read: { ...f.read, workspace: { ...f.read.workspace, units: f.read.workspace.units.map(u => ({ ...u, value: '摘要被替换' })) } } });
  }],
  ['wechat and douyin are always readonly even if their upload flag or permissions are spoofed', () => {
    const f = officeCapabilitiesFixture(); for (const platform of ['wechat', 'douyin', 'unknown']) { denied({ ...f, platform, platformOfficeUploadAvailable: true }); assert.equal(officeCapabilities({ ...f, platform }).canAttemptRead, true); }
    assert.equal(officeCapabilities({ ...f, platform: 'android' }).canEdit, true); denied({ ...f, platform: 'android', platformOfficeUploadAvailable: false });
  }],
  ['extraction source support is separate from successful workspace reading and edit permission', () => {
    const f = officeCapabilitiesFixture(); const c = officeCapabilities({ ...f, read: undefined }); assert.equal(c.extract.state, 'source-supported'); assert.equal(c.readConfirmed, false); denied({ ...f, read: undefined });
    assert.match(c.extract.detail, /docx-v2/); assert.match(c.notice, /不证明服务已安装/); assert.match(c.notice, /APK/);
    const xlsx = { ...f.head, media_type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' }; assert.match(officeCapabilities({ ...f, head: xlsx, read: undefined }).extract.detail, /office-v1/);
  }],
  ['new upload/create uses the original directory can_upload and host adapter, never content rights', () => {
    const f = officeCapabilitiesFixture(); const folder = { id: f.file.folder_id, version: 2, name: '目录', state: 'active', can_upload: true } as S['Folder'];
    assert.equal(officeCapabilities({ platform: 'web', platformOfficeUploadAvailable: true, folder }).canCreate, true);
    for (const platform of ['wechat', 'douyin', 'unknown']) assert.equal(officeCapabilities({ platform, platformOfficeUploadAvailable: true, folder }).canCreate, false);
    assert.equal(officeCapabilities({ platform: 'android', platformOfficeUploadAvailable: false, folder }).canCreate, false);
    assert.equal(officeCapabilities({ ...f, folder }).canCreate, false); assert.equal(officeCapabilities({ platform: 'web', platformOfficeUploadAvailable: true, folder: { ...folder, can_upload: false } }).canCreate, false);
  }],
  ['manual eight MiB and secretary one MiB/64/48KiB limits retain their exact source provenance', () => {
    const f = officeCapabilitiesFixture(), limits = officeCapabilityLimits;
    assert.equal(limits.manual.sourceBytes, 8388608); assert.equal(limits.manual.outputBytes, 12582912); assert.equal(limits.secretary.sourceBytes, 1048576); assert.equal(limits.secretary.outputBytes, 1048576); assert.equal(limits.secretary.editChanges, 64); assert.equal(limits.secretary.structuredBytes, 49152);
    assert.equal(limits.manual.sourceRef, 'app/backend/internal/files/office_author_models.go'); assert.ok(limits.secretary.sourceRefs.includes('app/backend/internal/files/agent_office_edit.go'));
    assert.equal(officeCapabilities({ ...f, head: { ...f.head, size_bytes: '8388608' } }).canEdit, true); assert.match(officeCapabilities(f).recovery.detail, /新运行/); assert.match(officeCapabilities(f).recovery.detail, /不继承/);
  }],
  ['workspace digest matches native Go escaping and rejects resealed unknown coordinates', () => {
    const f = officeCapabilitiesFixture(); const workspace = { ...f.read.workspace, units: [{ ...f.read.workspace.units[0], value: '<&>  文😀' }] }; workspace.sha256 = officeWorkspaceDigest(workspace);
    assert.equal(checkedOfficeRead({ ...f.read, workspace }, { file: f.file, head: f.head }).workspace.sha256, workspace.sha256);
    const duplicate = { ...workspace, units: [workspace.units[0], workspace.units[0]] }; duplicate.sha256 = officeWorkspaceDigest(duplicate); denied({ ...f, read: { ...f.read, workspace: duplicate } });
  }],
  ['empty or overlong local draft input keeps permitted create forms available for correction', () => {
    const f = officeCapabilitiesFixture(), folder = { id: f.file.folder_id, version: 2, state: 'active', can_upload: true } as S['Folder'];
    for (const content of ['', ' '.repeat(2), 'x'.repeat(100001)]) {
      let failure: unknown; try { officeDraftDocument('docx', '保留标题', content); } catch (error) { failure = error; }
      assert.ok(failure instanceof OfficeDraftInputError); assert.equal(officeOperationUnavailable(failure), false);
      for (const platform of ['web', 'android']) assert.equal(officeCapabilities({ platform, platformOfficeUploadAvailable: true, folder, unavailable: officeOperationUnavailable(failure) }).canCreate, true);
    }
    assert.deepEqual(officeDraftDocument('docx', '保留标题', '补充正文').paragraphs, ['补充正文']);
  }],
  ['server authority/network/artifact and unknown failures never masquerade as local input errors', () => {
    const f = officeCapabilitiesFixture();
    for (const failure of [new Error('请填写需要写入的内容。'), new Error('OFFICE_BASIS_CHANGED'), new TypeError('fetch failed'), { name: 'OfficeDraftInputError', message: '请填写需要写入的内容。' }, false, 'unknown']) {
      assert.equal(officeOperationUnavailable(failure), true); denied({ ...f, unavailable: officeOperationUnavailable(failure) });
    }
    assert.equal(officeOperationUnavailable(undefined), false); assert.equal(officeOperationUnavailable(null), false);
    denied({ ...f, read: undefined, unavailable: officeOperationUnavailable(new OfficeDraftInputError('请填写需要写入的内容。')) });
  }],
  ['readonly or stale candidate target cannot reach the upload queue', () => {
    const f = officeCapabilitiesFixture(); const artifact = { name: f.file.name, media_type: media, size_bytes: '3', sha256: 'e'.repeat(64), content_base64: 'YWJj', workspace: f.read.workspace, upload: { name: f.file.name, media_type: media, size_bytes: '3', source_fingerprint: 'office-artifact-v1:' + 'e'.repeat(64), folder_id: f.file.folder_id, file_id: f.file.id, base_version_id: f.head.id } } as S['OfficeArtifact'];
    assert.equal(checkedOfficeTargetArtifact(artifact, f), artifact); assert.throws(() => checkedOfficeTargetArtifact(artifact, { ...f, platform: 'wechat' })); assert.throws(() => checkedOfficeTargetArtifact({ ...artifact, upload: { ...artifact.upload, base_version_id: id(7) } }, f));
  }],
];
