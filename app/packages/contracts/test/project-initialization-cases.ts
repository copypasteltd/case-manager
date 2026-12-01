import assert from 'node:assert/strict';
import { checkedInitialization, checkedInitializationHistory, initializationFileURL, initializationRetryInput, initializationRetryReceipt, templateFileIssues, templateSchemaBytes, templateSchemaWithFiles, templateUTF8Bytes, TEMPLATE_FILE_BYTES, type InitializationItem, type ProjectInitializationEvent, type ProjectInitializationView, type ProjectTemplateFile } from '../src/project-initialization';

export const initializationID = (number: number) => '00000000-0000-4000-8000-' + String(number).padStart(12, '0');
export const templateFileFixture = (patch: Partial<ProjectTemplateFile> = {}): ProjectTemplateFile => ({ key: 'instructions', folder: '工作资料', name: '说明.txt', media_type: 'text/plain', content: '固定中性说明。\n不替换{{project.name}}。', ...patch });
const structure = () => ({ folders: ['参考资料'], tasks: [], milestones: [] });
const item = (number: number, state: InitializationItem['state']): InitializationItem => ({ id: initializationID(number), key: 'file-' + number, folder_id: initializationID(10), name: '说明-' + number + '.txt', media_type: 'text/plain', size_bytes: '12', sha256: String(number % 10).repeat(64), state, error_code: state === 'failed' ? 'STORAGE_UNAVAILABLE' : state === 'needs_reauthorization' ? 'AUTHORIZATION_CHANGED' : null, upload_id: state === 'complete' ? initializationID(number + 30) : null, file_id: state === 'complete' ? initializationID(number + 40) : null, file_version_id: state === 'complete' ? initializationID(number + 50) : null });
export function initializationFixture(): ProjectInitializationView { return { project_id: initializationID(1), version: 4, basis_hash: 'a'.repeat(64), state: 'partial_failed', items: [item(2, 'complete'), item(3, 'failed')], can_retry: true }; }
function historyFixture(): ProjectInitializationEvent { const snapshot = initializationFixture(); snapshot.can_retry = false; return { id: initializationID(90), project_id: snapshot.project_id, version: snapshot.version, kind: 'failed', actor_id: initializationID(91), reason: '保留实际处理失败', error_code: 'STORAGE_UNAVAILABLE', snapshot, created_at: '2026-12-01T00:00:00Z' }; }
const clone = <T>(value: T): T => JSON.parse(JSON.stringify(value)) as T;

export const projectInitializationCases: ReadonlyArray<readonly [string, () => void]> = [
  ['keeps old schemas without an empty files field and literal content unchanged', () => {
    assert.deepEqual(templateSchemaWithFiles(structure(), []), structure());
    const file = templateFileFixture(), schema = templateSchemaWithFiles(structure(), [file]);
    assert.equal(schema.files![0].content, file.content); assert.notEqual(schema.files![0], file); assert.equal(templateFileIssues(schema).length, 0);
  }],
  ['accepts root standard and exact declared folders without interpolating', () => {
    for (const folder of ['', '合同', '交付', '工作资料', '参考资料']) assert.equal(templateFileIssues({ ...structure(), files: [templateFileFixture({ folder })] }).length, 0);
    for (const folder of ['../工作资料', '参考资料/子目录', '未声明', '工作資料']) assert.ok(templateFileIssues({ ...structure(), files: [templateFileFixture({ folder })] }).some(issue => issue.path.endsWith('.folder')));
  }],
  ['counts UTF-8 bytes including CJK and astral characters and bounds every source', () => {
    assert.equal(templateUTF8Bytes('A中😀'), 8);
    assert.equal(templateFileIssues({ ...structure(), files: [templateFileFixture({ content: 'a'.repeat(TEMPLATE_FILE_BYTES) })] }).length, 0);
    for (const content of ['', '中'.repeat(TEMPLATE_FILE_BYTES / 3 + 1), 'a'.repeat(TEMPLATE_FILE_BYTES + 1), 'bad\u0000text', '\ud800']) assert.ok(templateFileIssues({ ...structure(), files: [templateFileFixture({ content })] }).some(issue => issue.path.endsWith('.content')));
  }],
  ['accepts unified LF or CRLF and rejects bare CR or mixed newlines', () => {
    for (const content of ['one\ntwo\n', 'one\r\ntwo\r\n', 'one']) assert.equal(templateFileIssues({ ...structure(), files: [templateFileFixture({ content })] }).length, 0);
    for (const content of ['one\rtwo', 'one\r\ntwo\n']) assert.ok(templateFileIssues({ ...structure(), files: [templateFileFixture({ content })] }).some(issue => issue.path.endsWith('.content')));
  }],
  ['requires unique bounded keys and normalized per-folder file names', () => {
    for (const key of ['Upper', '1start', 'bad/key', 'x'.repeat(65)]) assert.ok(templateFileIssues({ ...structure(), files: [templateFileFixture({ key })] }).some(issue => issue.path.endsWith('.key')));
    assert.ok(templateFileIssues({ ...structure(), files: [templateFileFixture(), templateFileFixture({ name: 'other.txt' })] }).some(issue => issue.path.endsWith('.key')));
    assert.ok(templateFileIssues({ ...structure(), files: [templateFileFixture({ name: 'A.txt' }), templateFileFixture({ key: 'second', name: 'Ａ.TXT' })] }).some(issue => issue.path.endsWith('.name')));
    assert.equal(templateFileIssues({ ...structure(), files: [templateFileFixture({ folder: '' }), templateFileFixture({ key: 'second', folder: '合同' })] }).length, 0);
  }],
  ['rejects path names reserved names wrong extensions and unsupported formats', () => {
    for (const name of ['../说明.txt', 'a\\b.txt', 'NUL.txt', 'bad\u200b.txt', 'file.md', 'a.txt ']) assert.ok(templateFileIssues({ ...structure(), files: [templateFileFixture({ name })] }).some(issue => issue.path.endsWith('.name')));
    assert.equal(templateFileIssues({ ...structure(), files: [templateFileFixture({ media_type: 'text/markdown', name: 'readme.markdown' })] }).length, 0);
    assert.ok(templateFileIssues({ ...structure(), files: [templateFileFixture({ media_type: 'text/html' as 'text/plain' })] }).some(issue => issue.path.endsWith('.media_type')));
  }],
  ['bounds the file inventory and the Go-escaped whole schema including other content', () => {
    assert.ok(templateFileIssues({ ...structure(), files: Array.from({ length: 21 }, (_, n) => templateFileFixture({ key: 'file-' + n, name: n + '.txt' })) }).some(issue => issue.path === 'files'));
    assert.equal(templateSchemaBytes({ content: '<>&\u2028\u2029' }), 44);
    const files = Array.from({ length: 6 }, (_, n) => templateFileFixture({ key: 'file-' + n, name: n + '.txt', content: 'a'.repeat(TEMPLATE_FILE_BYTES) }));
    assert.ok(templateFileIssues({ ...structure(), files }).some(issue => issue.path === 'files'));
    assert.ok(templateFileIssues({ ...structure(), tasks: [{ title: 'x', body: '<'.repeat(45000), priority: 'normal', review_required: false }] }).some(issue => issue.path === 'files'));
  }],
  ['accepts an empty completed legacy view without inventing files or history', () => {
    const value = { ...initializationFixture(), version: 1, state: 'complete' as const, items: [], can_retry: false };
    assert.equal(checkedInitialization(value, value.project_id), value); assert.deepEqual(checkedInitializationHistory({ items: [], next_cursor: null }, value.project_id).items, []);
  }],
  ['accepts mixed in-flight and authorization-stopped items without claiming success', () => {
    const value = initializationFixture(); value.items.push(item(4, 'processing'), item(5, 'needs_reauthorization')); assert.equal(checkedInitialization(value, value.project_id), value);
    const pending = { ...value, state: 'pending' as const, can_retry: false, items: [item(2, 'complete'), item(4, 'processing')] }; assert.equal(checkedInitialization(pending, pending.project_id), pending);
  }],
  ['rejects foreign duplicated malformed or invented completed initialization evidence', () => {
    const value = initializationFixture(); assert.throws(() => checkedInitialization(value, initializationID(99)));
    for (const patch of [{ version: 0 }, { version: Number.MAX_SAFE_INTEGER + 1 }, { basis_hash: 'bad' }, { state: 'complete' }, { items: [value.items[0], value.items[0]] }, { items: [item(2, 'complete'), { ...item(3, 'failed'), file_id: initializationID(60), file_version_id: initializationID(61) }] }]) assert.throws(() => checkedInitialization({ ...value, ...patch }, value.project_id));
    for (const patch of [{ size_bytes: '012' }, { size_bytes: '49153' }, { folder_id: '../private' }, { sha256: 'bad' }, { file_version_id: null }, { error_code: 'https://secret.example/token' }]) assert.throws(() => checkedInitialization({ ...value, items: [{ ...value.items[0], ...patch }, value.items[1]] }, value.project_id));
  }],
  ['requires current retry capability reviewed fixed basis reason and fresh human MFA', () => {
    const value = initializationFixture();
    assert.deepEqual(initializationRetryInput(value, '  人工接手固定失败项  ', true, true), { expected_version: 4, basis_hash: value.basis_hash, reason: '人工接手固定失败项' });
    for (const [reason, confirmed, fresh] of [['', true, true], ['x'.repeat(201), true, true], ['明确原因', false, true], ['明确原因', true, false]] as const) assert.throws(() => initializationRetryInput(value, reason, confirmed, fresh));
    assert.throws(() => initializationRetryInput({ ...value, can_retry: false }, '无当前权限', true, true));
  }],
  ['pins retry receipts to the original inventory and retains all previously committed versions', () => {
    const before = initializationFixture(), after = clone(before); after.version++; after.basis_hash = 'b'.repeat(64); after.items[1].state = 'processing'; after.items[1].error_code = null; after.state = 'pending'; after.can_retry = false;
    assert.equal(initializationRetryReceipt(after, before), true);
    for (const patch of [{ file_version_id: initializationID(99) }, { file_id: initializationID(98) }, { upload_id: initializationID(97) }, { sha256: 'c'.repeat(64) }, { state: 'failed' as const }]) { const broken = clone(after); Object.assign(broken.items[0], patch); assert.equal(initializationRetryReceipt(broken, before), false); }
    assert.equal(initializationRetryReceipt({ ...after, version: before.version }, before), false);
    const replaced = clone(after); replaced.items[1].name = 'different.txt'; assert.equal(initializationRetryReceipt(replaced, before), false);
  }],
  ['historical snapshots never grant current retry capability or cross-project evidence', () => {
    const event = historyFixture(), page = { items: [event], next_cursor: 'opaque-next' };
    assert.equal(checkedInitializationHistory(page, event.project_id), page);
    for (const patch of [{ version: 99 }, { project_id: initializationID(98) }, { kind: 'invented' }, { actor_id: 'missing' }, { error_code: 'unsafe code' }, { created_at: 'bad' }, { snapshot: { ...event.snapshot, can_retry: true } }]) assert.throws(() => checkedInitializationHistory({ items: [{ ...event, ...patch }], next_cursor: null }, event.project_id));
    assert.throws(() => checkedInitializationHistory({ items: [event, event], next_cursor: null }, event.project_id));
    assert.throws(() => checkedInitializationHistory({ items: [], next_cursor: 'bad\nvalue' }, event.project_id));
  }],
  ['only committed receipts provide exact formal version links on both client families', () => {
    const value = initializationFixture(), complete = value.items[0];
    assert.equal(initializationFileURL(complete, 'web'), '/files/' + complete.file_id + '?version=' + complete.file_version_id);
    assert.equal(initializationFileURL(complete, 'mobile'), '/pages/detail/index?kind=file&id=' + complete.file_id + '&version=' + complete.file_version_id);
    for (const state of ['failed', 'needs_reauthorization', 'processing', 'pending'] as const) assert.equal(initializationFileURL({ ...complete, state }, 'web'), undefined);
    assert.equal(initializationFileURL({ ...complete, file_version_id: null }, 'mobile'), undefined);
  }],
];
