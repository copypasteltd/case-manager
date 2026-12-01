import { standardProjectFolders, templateFileIssues, templateSchemaBytes, templateUTF8Bytes, TEMPLATE_FILE_BYTES, TEMPLATE_FILE_LIMIT, TEMPLATE_SCHEMA_BYTES, type ProjectTemplateSchemaWithFiles, type TemplateFileIssue } from './project-initialization';

export type ProjectTemplateCoverageContext = 'template' | 'plan' | 'initialization';
export type ProjectTemplateCoverageInput = { template?: unknown; basis?: unknown; context?: ProjectTemplateCoverageContext };
export type ProjectTemplateCoverageStatus = 'template' | 'no_template' | 'unpublished' | 'archived' | 'unknown' | 'mismatch' | 'missing_basis' | 'invalid';
export type ProjectTemplateCoverageIdentity = { id: string; key: string; version: number; revision: number; state: 'draft' | 'published' | 'archived'; contentHash: string; publishedAt: string | null };
export type ProjectTemplateCoverageBasis = { id: string; publishedRevision: number; schemaSHA256: string };
export type ProjectTemplateCoverageFile = { index: number; key: string; folder: string; name: string; mediaType: string; bytes: number | null; checksum: null; checksumSource: 'unknown'; issues: readonly TemplateFileIssue[] };
export type ProjectTemplateCoverageFact = { key: string; label: string; value: string };
export type ProjectTemplateCoverage = {
  status: ProjectTemplateCoverageStatus; label: string; detail: string; identity: ProjectTemplateCoverageIdentity | null; basis: ProjectTemplateCoverageBasis | null;
  counts: { standardFolders: number; declaredFolders: number; customFolders: number; reusedStandardFolders: number; duplicateNormalizedFolders: number; totalFolders: number; tasks: number; milestones: number; files: number } | null;
  filesState: 'unknown' | 'legacy_absent' | 'empty' | 'present'; schemaBytes: number | null; files: readonly ProjectTemplateCoverageFile[];
  issues: readonly TemplateFileIssue[]; facts: readonly ProjectTemplateCoverageFact[]; exclusions: readonly string[];
  templateHashVerification: 'not_recomputed';
};

export const projectTemplateCoverageExclusions = [
  '不生成 Office（DOCX／XLSX／PPTX）；仅声明固定 TXT／Markdown。',
  '不读取或下载 URL，不执行 HTML 或 Markdown 中的远程资源。',
  '不插值、不替换项目名称等变量；文本与换行逐字保留。',
  '不自动替换旧项目、不把当前模板关联为旧项目的初始化依据。',
  '不代替公司制度、角色授权、业务审批或签批。',
  '此处仅说明覆盖范围；文件可用仍须核对既有上传、扫描、正式提交及准确版本记录。',
] as const;

const messages: Record<ProjectTemplateCoverageStatus, readonly [string, string]> = {
  template: ['本修订声明覆盖', '只读说明当前读取的固定修订，不是执行、文件生成或业务验收凭据。'],
  no_template: ['未选择项目模板', '仅说明新项目的标准默认结构：合同、交付、工作资料；不推断旧项目的历史初始化。'],
  unpublished: ['未发布修订：仅供核对', '草稿内容不是已发布模板，不声明可用于新项目初始化。'],
  archived: ['已停用修订：仅供核对', '保留读取到的历史内容，不声明当前可选用，也不自动替换既有项目。'],
  unknown: ['模板覆盖未知', '模板身份、固定修订、内容摘要或完整结构不足；不以当前其他模板补齐。'],
  mismatch: ['固定依据不匹配', '读取的模板与计划保存的准确 ID／发布修订／摘要不一致，隐藏覆盖内容；不自动切换到当前模板。'],
  missing_basis: ['缺少准确模板依据', '初始化视图未提供模板 ID／修订／内容摘要，不能把当前模板关联到旧项目；仅查看原初始化记录。'],
  invalid: ['声明内容存在问题', '以下仅为读取到的声明统计；校验未通过，不承诺目录、任务或文件能够生成。'],
};
const record = (value: unknown): value is Record<string, unknown> => !!value && typeof value === 'object' && !Array.isArray(value);
const positive = (value: unknown): value is number => typeof value === 'number' && Number.isSafeInteger(value) && value > 0;
const identifier = (value: unknown): value is string => typeof value === 'string' && /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(value);
const hash = (value: unknown): value is string => typeof value === 'string' && /^[a-f0-9]{64}$/.test(value);
const text = (value: unknown): value is string => typeof value === 'string';
const time = (value: unknown): value is string => typeof value === 'string' && /^\d{4}-\d{2}-\d{2}T.*(?:Z|[+-]\d{2}:\d{2})$/.test(value) && Number.isFinite(Date.parse(value));

// NFKC caseless equality for counts, never rewriting the source display names.
// Preserve dotless i: default Unicode folding does not collapse it to ASCII i.
const folderKey = (value: string) => value.normalize('NFKC').split('ı').map(part => part.toUpperCase().toLowerCase()).join('ı').replace(/ß/g, 'ss').normalize('NFKC');
function folderValid(value: string): boolean {
  const key = folderKey(value);
  return !!value && [...value].length <= 200 && value.trim() === value && !/[\\/<>:"|?*\p{Cc}\p{Cf}\p{Cs}]/u.test(value + key)
    && !['.', '..'].includes(key) && !/[. ]$/.test(key) && !/^(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\.|$)/.test(key);
}
function identity(value: unknown): ProjectTemplateCoverageIdentity | null {
  if (!record(value) || !identifier(value.id) || !positive(value.version) || !positive(value.revision) || !text(value.key) || !/^[a-z][a-z0-9-]{0,63}$/.test(value.key)
    || !['draft', 'published', 'archived'].includes(String(value.state)) || !hash(value.content_hash)) return null;
  return { id: value.id, key: value.key, version: value.version, revision: value.revision, state: value.state as ProjectTemplateCoverageIdentity['state'], contentHash: value.content_hash, publishedAt: time(value.published_at) ? value.published_at : null };
}
function basis(value: unknown): ProjectTemplateCoverageBasis | null {
  if (!record(value) || !identifier(value.id) || !positive(value.published_revision) || !hash(value.schema_sha256)) return null;
  return { id: value.id, publishedRevision: value.published_revision, schemaSHA256: value.schema_sha256 };
}
function result(status: ProjectTemplateCoverageStatus, id: ProjectTemplateCoverageIdentity | null = null, pinned: ProjectTemplateCoverageBasis | null = null): ProjectTemplateCoverage {
  const [label, detail] = messages[status];
  return { status, label, detail, identity: id, basis: pinned, counts: null, filesState: 'unknown', schemaBytes: null, files: [], issues: [],
    facts: [{ key: 'coverage', label: '目录／任务／里程碑／固定文件', value: '未知：未取得与准确依据一致的完整模板结构。' }], exclusions: projectTemplateCoverageExclusions, templateHashVerification: 'not_recomputed' };
}
function schemaShape(value: unknown): value is ProjectTemplateSchemaWithFiles {
  return record(value) && Array.isArray(value.folders) && value.folders.every(text) && Array.isArray(value.tasks) && value.tasks.every(task => record(task) && text(task.title) && text(task.body) && text(task.priority) && typeof task.review_required === 'boolean')
    && Array.isArray(value.milestones) && value.milestones.every(item => record(item) && text(item.title))
    && (value.files === undefined || Array.isArray(value.files) && value.files.every(file => record(file) && ['key', 'folder', 'name', 'media_type', 'content'].every(key => text(file[key]))));
}
function describe(schema: ProjectTemplateSchemaWithFiles, value: ProjectTemplateCoverage): ProjectTemplateCoverage {
  let issues: TemplateFileIssue[], bytes: number;
  try { issues = templateFileIssues(schema); bytes = templateSchemaBytes(schema); } catch { return result('unknown', value.identity, value.basis); }
  const standard = new Set<string>(standardProjectFolders.map(folderKey)), declared = new Set<string>();
  schema.folders.forEach((name, index) => {
    const key = folderKey(name);
    if (!folderValid(name)) issues.push({ path: 'folders.' + index, message: '目录声明包含无效名称；不能据此承诺生成。' });
    if (declared.has(key)) issues.push({ path: 'folders.' + index, message: '目录名称规范化后重复；统计去重，不把重复声明当作额外目录。' });
    declared.add(key);
  });
  if (schema.folders.length > 100 || schema.tasks.length > 200 || schema.milestones.length > 100) issues.push({ path: 'schema', message: '结构超过既有上限：100个目录、200项任务、100个里程碑。' });
  schema.tasks.forEach((task, index) => { if (!task.title.trim() || [...task.title.trim()].length > 200 || [...task.body].length > 20000 || !['low', 'normal', 'high', 'urgent'].includes(task.priority)) issues.push({ path: 'tasks.' + index, message: '任务声明不满足既有名称、说明或优先级范围。' }); });
  schema.milestones.forEach((item, index) => { if (!item.title.trim() || [...item.title.trim()].length > 200) issues.push({ path: 'milestones.' + index, message: '里程碑标题声明无效。' }); });
  const files = schema.files ?? [], custom = [...declared].filter(key => !standard.has(key));
  const counts = { standardFolders: standard.size, declaredFolders: schema.folders.length, customFolders: custom.length, reusedStandardFolders: [...declared].filter(key => standard.has(key)).length, duplicateNormalizedFolders: schema.folders.length - declared.size, totalFolders: standard.size + custom.length, tasks: schema.tasks.length, milestones: schema.milestones.length, files: files.length };
  return { ...value, ...(issues.length ? { status: 'invalid' as const, label: messages.invalid[0], detail: messages.invalid[1] } : {}), counts, issues, schemaBytes: bytes,
    filesState: schema.files === undefined ? 'legacy_absent' : files.length ? 'present' : 'empty',
    files: files.slice(0, TEMPLATE_FILE_LIMIT).map((file, index) => ({ index, key: file.key, folder: file.folder, name: file.name, mediaType: file.media_type, bytes: templateUTF8Bytes(file.content), checksum: null, checksumSource: 'unknown' as const, issues: issues.filter(issue => issue.path.startsWith('files.' + index + '.')) })),
    facts: [
      { key: 'folders', label: '目录声明（按规范化名称去重）', value: '标准 ' + counts.standardFolders + ' 个（合同、交付、工作资料）＋自定义 ' + counts.customFolders + ' 个＝共 ' + counts.totalFolders + ' 个；标准同名复用 ' + counts.reusedStandardFolders + ' 个，重复声明 ' + counts.duplicateNormalizedFolders + ' 个。' + (custom.length ? ' 自定义：' + schema.folders.filter((name, index, all) => !standard.has(folderKey(name)) && all.findIndex(other => folderKey(other) === folderKey(name)) === index).join('、') : '') },
      { key: 'tasks', label: '任务声明', value: counts.tasks + ' 项待开始任务；不表示已执行或验收。' },
      { key: 'milestones', label: '里程碑声明', value: counts.milestones + ' 个开放里程碑；日期与后续验收另行安排。' },
      { key: 'files', label: '固定 TXT／Markdown 声明', value: files.length + ' 个；' + (schema.files === undefined ? '旧修订未声明 files，不补造文件或历史。' : files.length ? '仅逐字文本，不表示文件已经可用。' : '明确为空，不生成固定文本文件。') + (files.length > TEMPLATE_FILE_LIMIT ? '超限，仅显示前20条声明。' : '') },
      { key: 'limits', label: '复用既有 UTF-8／JSON 校验', value: '每文件1–' + TEMPLATE_FILE_BYTES + ' bytes（48 KiB），最多' + TEMPLATE_FILE_LIMIT + '文件；完整schema ' + bytes + '／' + TEMPLATE_SCHEMA_BYTES + ' bytes（256 KiB，含转义）；统一LF或CRLF，无NUL。' },
      { key: 'checksum', label: '摘要的来源与边界', value: 'content_hash 是接口声明的模板完整内容摘要（含schema），不是每文件 checksum；此处不重算或认证模板摘要。每文件校验和来源 unknown（未知），不把模板摘要冒充文件摘要。' },
    ] };
}

/** Pure read projection of an already-read template; never fetches, mutates, initializes or resolves a current revision. */
export function projectTemplateCoverage(input: ProjectTemplateCoverageInput = {}): ProjectTemplateCoverage {
  const context = input.context ?? 'template';
  // The existing initialization view has no template identity; even caller-supplied current templates cannot supply historical authority.
  if (context === 'initialization') return result('missing_basis');
  const id = identity(input.template), pinned = basis(input.basis);
  if (context === 'plan' || input.basis !== undefined) {
    if (!pinned) return result('missing_basis');
    if (!id) return result('unknown', null, pinned);
    if (id.id !== pinned.id || id.revision !== pinned.publishedRevision || id.contentHash !== pinned.schemaSHA256) return result('mismatch', id, pinned);
  }
  if (input.template === undefined || input.template === null) {
    const value = result('no_template');
    return { ...value, counts: { standardFolders: 3, declaredFolders: 0, customFolders: 0, reusedStandardFolders: 0, duplicateNormalizedFolders: 0, totalFolders: 3, tasks: 0, milestones: 0, files: 0 }, filesState: 'empty',
      facts: [{ key: 'folders', label: '新项目标准默认目录', value: '3 个：合同、交付、工作资料；自定义目录0个。' }, { key: 'structure', label: '模板任务／里程碑／固定文件', value: '均为0；未选模板，不补造模板内容或旧项目依据。' }] };
  }
  if (!id || !record(input.template) || !schemaShape(input.template.schema)) return result('unknown', id, pinned);
  const status = id.state === 'draft' ? 'unpublished' : id.state === 'archived' ? 'archived' : 'template';
  return describe(input.template.schema, result(status, id, pinned));
}
