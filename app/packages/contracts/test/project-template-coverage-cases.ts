import assert from 'node:assert/strict';
import { projectTemplateCoverage, projectTemplateCoverageExclusions } from '../src/project-template-coverage';
import { templateFileIssues, templateSchemaBytes, templateUTF8Bytes, TEMPLATE_FILE_BYTES, type ProjectTemplateFile, type ProjectTemplateWithFiles } from '../src/project-initialization';

const id = (n: number) => '00000000-0000-4000-8000-' + String(n).padStart(12, '0');
export const coverageFileFixture = (patch: Partial<ProjectTemplateFile> = {}): ProjectTemplateFile => ({ key: 'readme', folder: '工作资料', name: '说明.md', media_type: 'text/markdown', content: 'A中😀\n{{project.name}}', ...patch });
export const projectTemplateCoverageFixture = (patch: Partial<ProjectTemplateWithFiles> = {}): ProjectTemplateWithFiles => ({ id: id(1), version: 7, revision: 3, key: 'literal-coverage', name: '准确固定模板', description: '中性内容', state: 'published', content_hash: 'a'.repeat(64), schema: { folders: ['合同', '参考资料'], tasks: [{ title: '任务', body: '任务正文不在覆盖摘要重复', priority: 'normal', review_required: true }], milestones: [{ title: '里程碑' }], files: [coverageFileFixture()] }, creator_id: id(2), based_on_id: null, published_at: '2026-12-01T00:00:00Z', published_by: id(2), retired_at: null, retired_by: null, created_at: '2026-11-30T00:00:00Z', updated_at: '2026-12-01T00:00:00Z', ...patch });
export const coverageBasisFixture = () => ({ id: id(1), published_revision: 3, schema_sha256: 'a'.repeat(64) });
const facts = (value: ReturnType<typeof projectTemplateCoverage>) => value.facts.map(row => row.value).join('\n');
function freeze(value: unknown): void { if (value && typeof value === 'object') { Object.values(value).forEach(freeze); Object.freeze(value); } }

export const projectTemplateCoverageCases: ReadonlyArray<readonly [string, () => void | Promise<void>]> = [
  ['published exact template separates three standard folders from custom and reused names', () => {
    const template = projectTemplateCoverageFixture(), value = projectTemplateCoverage({ template });
    assert.equal(value.status, 'template'); assert.deepEqual(value.counts, { standardFolders: 3, declaredFolders: 2, customFolders: 1, reusedStandardFolders: 1, duplicateNormalizedFolders: 0, totalFolders: 4, tasks: 1, milestones: 1, files: 1 });
    assert.deepEqual(value.identity, { id: template.id, key: template.key, version: 7, revision: 3, state: 'published', contentHash: template.content_hash, publishedAt: template.published_at });
    assert.equal(value.schemaBytes, templateSchemaBytes(template.schema)); assert.match(facts(value), /参考资料/);
  }],
  ['normalized duplicate folder declarations are counted once and explicitly invalid rather than inflated', () => {
    const template = projectTemplateCoverageFixture(); template.schema.folders = ['合同', '合同', 'Ａ', 'a', 'É', 'E\u0301', 'Straße', 'STRASSE', 'Σ', 'ς'];
    const value = projectTemplateCoverage({ template }); assert.equal(value.status, 'invalid'); assert.equal(value.counts?.customFolders, 4); assert.equal(value.counts?.totalFolders, 7); assert.equal(value.counts?.duplicateNormalizedFolders, 5); assert.equal(value.counts?.reusedStandardFolders, 1);
    assert.ok(value.issues.some(issue => issue.path === 'folders.3'));
    template.schema.folders = ['I', 'ı']; assert.equal(projectTemplateCoverage({ template }).counts?.customFolders, 2);
  }],
  ['no template describes only new-project defaults and invents no fixed revision', () => {
    for (const template of [undefined, null]) { const value = projectTemplateCoverage({ template }); assert.equal(value.status, 'no_template'); assert.equal(value.identity, null); assert.equal(value.counts?.totalFolders, 3); assert.equal(value.counts?.tasks, 0); assert.equal(value.counts?.milestones, 0); assert.equal(value.counts?.files, 0); assert.deepEqual(value.files, []); assert.match(value.detail, /不推断旧项目/); }
  }],
  ['legacy absent files and explicitly empty files stay distinct without invented success or history', () => {
    const template = projectTemplateCoverageFixture(); delete template.schema.files; const legacy = projectTemplateCoverage({ template });
    assert.equal(legacy.filesState, 'legacy_absent'); assert.equal(legacy.counts?.files, 0); assert.match(facts(legacy), /旧修订未声明 files/);
    template.schema.files = []; const empty = projectTemplateCoverage({ template }); assert.equal(empty.filesState, 'empty'); assert.match(facts(empty), /明确为空/);
  }],
  ['draft and archived revisions remain read-only declarations and never imply current publication', () => {
    assert.equal(projectTemplateCoverage({ template: projectTemplateCoverageFixture({ state: 'draft', published_at: null }) }).status, 'unpublished');
    const archived = projectTemplateCoverage({ template: projectTemplateCoverageFixture({ state: 'archived' }) }); assert.equal(archived.status, 'archived'); assert.equal(archived.identity?.state, 'archived'); assert.match(archived.detail, /不声明当前可选用/);
    assert.equal(projectTemplateCoverage({ template: projectTemplateCoverageFixture({ published_at: null }) }).identity?.publishedAt, null);
    assert.equal(projectTemplateCoverage({ template: projectTemplateCoverageFixture({ published_at: 'invalid' }) }).identity?.publishedAt, null);
  }],
  ['per-file byte metadata preserves literal CJK astral text and never repeats or interpolates the body', () => {
    const template = projectTemplateCoverageFixture(), source = template.schema.files![0].content, value = projectTemplateCoverage({ template });
    assert.equal(templateUTF8Bytes('A中😀'), 8); assert.equal(value.files[0].bytes, templateUTF8Bytes(source)); assert.equal(template.schema.files![0].content, source);
    assert.equal(Object.prototype.hasOwnProperty.call(value.files[0], 'content'), false); assert.equal(JSON.stringify(value).includes('{{project.name}}'), false);
    assert.equal(value.files[0].checksum, null); assert.equal(value.files[0].checksumSource, 'unknown'); assert.match(facts(value), /不是每文件/);
  }],
  ['file validation reuses existing templateFileIssues for invalid paths and unsupported Office declarations', () => {
    const template = projectTemplateCoverageFixture(); template.schema.files = [coverageFileFixture({ folder: '../outside', name: 'book.docx', media_type: 'application/office' as 'text/plain', content: 'bad\u0000text' })];
    const expected = templateFileIssues(template.schema), value = projectTemplateCoverage({ template }); assert.equal(value.status, 'invalid'); assert.deepEqual(value.issues, expected); assert.equal(value.files[0].issues.length, expected.length);
  }],
  ['exact file UTF-8 boundary accepts 49152 bytes and rejects overlong CJK empty NUL and surrogate text', () => {
    const template = projectTemplateCoverageFixture(); template.schema.files = [coverageFileFixture({ content: 'a'.repeat(TEMPLATE_FILE_BYTES) })]; assert.equal(projectTemplateCoverage({ template }).status, 'template');
    for (const content of ['', 'a'.repeat(TEMPLATE_FILE_BYTES + 1), '中'.repeat(TEMPLATE_FILE_BYTES / 3 + 1), 'x\u0000', '\ud800']) { template.schema.files = [coverageFileFixture({ content })]; const value = projectTemplateCoverage({ template }); assert.equal(value.status, 'invalid'); assert.ok(value.issues.some(issue => issue.path === 'files.0.content')); }
  }],
  ['line-ending rules remain uniform LF or CRLF and never silently normalize literal bytes', () => {
    const template = projectTemplateCoverageFixture(); for (const content of ['one\ntwo\n', 'one\r\ntwo\r\n']) { template.schema.files = [coverageFileFixture({ content })]; assert.equal(projectTemplateCoverage({ template }).status, 'template'); assert.equal(template.schema.files[0].content, content); }
    for (const content of ['one\rtwo', 'one\r\ntwo\n']) { template.schema.files = [coverageFileFixture({ content })]; assert.equal(projectTemplateCoverage({ template }).status, 'invalid'); }
  }],
  ['whole escaped schema and file-inventory limits are enforced without hidden truncation of counts', () => {
    const template = projectTemplateCoverageFixture(); template.schema.files = Array.from({ length: 21 }, (_, i) => coverageFileFixture({ key: 'file-' + i, name: i + '.md' })); const inventory = projectTemplateCoverage({ template });
    assert.equal(inventory.status, 'invalid'); assert.equal(inventory.counts?.files, 21); assert.equal(inventory.files.length, 20); assert.match(facts(inventory), /仅显示前20条/);
    template.schema.files = []; template.schema.tasks[0].body = '<'.repeat(45000); const large = projectTemplateCoverage({ template }); assert.equal(large.status, 'invalid'); assert.ok((large.schemaBytes ?? 0) > 262144); assert.ok(large.issues.some(issue => issue.path === 'files'));
  }],
  ['normalized duplicate target names and duplicate file keys remain invalid on both clients', () => {
    const template = projectTemplateCoverageFixture(); template.schema.files = [coverageFileFixture({ name: 'A.md' }), coverageFileFixture({ name: 'Ａ.MD' })];
    const value = projectTemplateCoverage({ template }); assert.equal(value.status, 'invalid'); assert.ok(value.issues.some(issue => issue.path === 'files.1.name')); assert.ok(value.issues.some(issue => issue.path === 'files.1.key'));
  }],
  ['unknown malformed template and malformed complete-schema fields never become zero coverage', () => {
    const template = projectTemplateCoverageFixture();
    for (const patch of [{ id: 'bad' }, { version: 0 }, { revision: 0 }, { state: 'unknown' }, { content_hash: 'not-a-hash' }, { schema: null }, { schema: { folders: [], tasks: [], milestones: [], files: null } }, { schema: { folders: [], tasks: [], milestones: [], files: [{}] } }, { schema: { folders: [], tasks: [{}], milestones: [] } }]) { const value = projectTemplateCoverage({ template: { ...template, ...patch } }); assert.equal(value.status, 'unknown'); assert.equal(value.counts, null); assert.deepEqual(value.files, []); }
  }],
  ['forged per-file sha256 and copied template hashes never masquerade as checksum provenance', () => {
    const template = projectTemplateCoverageFixture(); const forged = { ...template, schema: { ...template.schema, files: [{ ...template.schema.files![0], sha256: template.content_hash, checksum: 'b'.repeat(64) }] } };
    const value = projectTemplateCoverage({ template: forged }); assert.equal(value.files[0].checksum, null); assert.equal(value.files[0].checksumSource, 'unknown'); assert.equal(value.templateHashVerification, 'not_recomputed');
    const differentClaim = projectTemplateCoverage({ template: { ...template, content_hash: 'f'.repeat(64) } }); assert.equal(differentClaim.identity?.contentHash, 'f'.repeat(64)); assert.equal(differentClaim.templateHashVerification, 'not_recomputed'); assert.match(facts(differentClaim), /不重算或认证/);
  }],
  ['plan coverage compares only the already-stored exact id revision and schema hash without current lookup', () => {
    const template = projectTemplateCoverageFixture(), pinned = coverageBasisFixture(); const value = projectTemplateCoverage({ template, basis: pinned, context: 'plan' }); assert.equal(value.status, 'template'); assert.equal(value.basis?.publishedRevision, template.revision);
    for (const patch of [{ id: id(90) }, { published_revision: 4 }, { schema_sha256: 'b'.repeat(64) }]) { const mismatch = projectTemplateCoverage({ template, basis: { ...pinned, ...patch }, context: 'plan' }); assert.equal(mismatch.status, 'mismatch'); assert.equal(mismatch.counts, null); assert.deepEqual(mismatch.files, []); }
    assert.equal(projectTemplateCoverage({ basis: pinned, context: 'plan' }).status, 'unknown');
  }],
  ['missing plan basis and identity-free initialization never associate the current template with an old project', () => {
    const template = projectTemplateCoverageFixture(); for (const basis of [undefined, {}, { id: template.id }, { ...coverageBasisFixture(), schema_sha256: 'bad' }]) { const value = projectTemplateCoverage({ template, basis, context: 'plan' }); assert.equal(value.status, 'missing_basis'); assert.equal(value.counts, null); }
    for (const basis of [undefined, coverageBasisFixture(), { project_id: id(30), basis_hash: template.content_hash, items: [] }]) { const value = projectTemplateCoverage({ template, basis, context: 'initialization' }); assert.equal(value.status, 'missing_basis'); assert.equal(value.identity, null); assert.equal(value.basis, null); assert.equal(value.counts, null); assert.deepEqual(value.files, []); }
  }],
  ['projection never mutates frozen template plan basis or caller-owned nested arrays', () => {
    const template = projectTemplateCoverageFixture(), basis = coverageBasisFixture(), before = JSON.stringify({ template, basis }); freeze(template); freeze(basis);
    const value = projectTemplateCoverage({ template, basis, context: 'plan' }); assert.equal(value.status, 'template'); assert.equal(JSON.stringify({ template, basis }), before); assert.notEqual(value.files[0], template.schema.files![0]);
  }],
  ['all states keep explicit no Office URL interpolation old-project replacement or company-signoff boundaries', () => {
    for (const value of [projectTemplateCoverage(), projectTemplateCoverage({ template: projectTemplateCoverageFixture() }), projectTemplateCoverage({ template: {} }), projectTemplateCoverage({ context: 'initialization' })]) { assert.deepEqual(value.exclusions, projectTemplateCoverageExclusions); const text = value.exclusions.join(' '); for (const part of ['Office', 'URL', '不插值', '不自动替换旧项目', '公司制度', '签批', '正式提交']) assert.ok(text.includes(part)); }
  }],
];
