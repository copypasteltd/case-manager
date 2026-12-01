import type { components } from './api';

type S = components['schemas'];
export type ProjectTemplateFile = { key: string; folder: string; name: string; media_type: 'text/plain' | 'text/markdown'; content: string };
export type ProjectTemplateSchemaWithFiles = Omit<S['ProjectTemplateSchema'], 'files'> & { files?: ProjectTemplateFile[] };
export type ProjectTemplateWithFiles = Omit<S['ProjectTemplate'], 'schema'> & { schema: ProjectTemplateSchemaWithFiles };
export type TemplateFileIssue = { path: string; message: string };
export const TEMPLATE_FILE_BYTES = 48 * 1024;
export const TEMPLATE_SCHEMA_BYTES = 256 * 1024;
export const TEMPLATE_FILE_LIMIT = 20;
export const standardProjectFolders = ['合同', '交付', '工作资料'] as const;

export function templateUTF8Bytes(value: string): number {
  let count = 0;
  for (const character of value) {
    const point = character.codePointAt(0)!;
    count += point < 0x80 ? 1 : point < 0x800 ? 2 : point < 0x10000 ? 3 : 4;
  }
  return count;
}
// Go's JSON encoder escapes these characters before enforcing the schema limit.
export function templateSchemaBytes(value: unknown): number {
  const json = JSON.stringify(value).replace(/[<>&\u2028\u2029]/g, character => '\\u' + character.charCodeAt(0).toString(16).padStart(4, '0'));
  return templateUTF8Bytes(json);
}
const normalizedName = (value: string) => value.normalize('NFKC').toLowerCase();
const keyPattern = /^[a-z][a-z0-9-]{0,63}$/;
const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const digest = /^[a-f0-9]{64}$/;
function fileNameValid(value: string): boolean {
  const normalized = normalizedName(value);
  return !!value && [...value].length <= 200 && value.trim() === value && !/[\\/<>:"|?*\p{Cc}\p{Cf}\p{Cs}]/u.test(value + normalized)
    && normalized !== '.' && normalized !== '..' && !/[. ]$/.test(normalized) && !/^(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\.|$)/.test(normalized);
}
export function templateFileIssues(schema: ProjectTemplateSchemaWithFiles): TemplateFileIssue[] {
  const issues: TemplateFileIssue[] = [];
  const files = schema.files ?? [], keys = new Set<string>(), targets = new Set<string>();
  const folders = new Set<string>(['', ...standardProjectFolders, ...schema.folders]);
  if (files.length > TEMPLATE_FILE_LIMIT) issues.push({ path: 'files', message: '每份模板最多20个固定文本文件。' });
  files.forEach((file, i) => {
    const path = 'files.' + i;
    if (!keyPattern.test(file.key) || keys.has(file.key)) issues.push({ path: path + '.key', message: '文件标识须为不重复的小写字母开头的字母、数字或连字符，最长64字符。' });
    keys.add(file.key);
    if (!folders.has(file.folder)) issues.push({ path: path + '.folder', message: '请选择项目根目录、标准目录或本模板已声明的一级目录。' });
    if (!fileNameValid(file.name) || !(file.media_type === 'text/plain' ? /\.txt$/i : /\.(md|markdown)$/i).test(file.name)) issues.push({ path: path + '.name', message: 'TXT需以.txt结尾，Markdown需以.md或.markdown结尾；名称不能包含路径、控制字符或平台保留名。' });
    const target = normalizedName(file.folder) + '/' + normalizedName(file.name);
    if (targets.has(target)) issues.push({ path: path + '.name', message: '同一目录内的文件名称规范化后不能重复。' });
    targets.add(target);
    if (file.media_type !== 'text/plain' && file.media_type !== 'text/markdown') issues.push({ path: path + '.media_type', message: '仅支持TXT或Markdown。' });
    const bytes = templateUTF8Bytes(file.content), hasCRLF = file.content.includes('\r\n'), rest = file.content.replace(/\r\n/g, '');
    if (bytes < 1 || bytes > TEMPLATE_FILE_BYTES || /[\u0000\p{Cs}]/u.test(file.content) || rest.includes('\r') || hasCRLF && rest.includes('\n')) issues.push({ path: path + '.content', message: '内容需为1至49152字节UTF-8，无NUL；仅用统一LF或统一CRLF换行，不做变量替换。' });
  });
  if (templateSchemaBytes(schema) > TEMPLATE_SCHEMA_BYTES) issues.push({ path: 'files', message: '整份模板的JSON内容（含目录、任务、里程碑与转义后文本）不能超过256 KiB。' });
  return issues;
}
export function templateSchemaWithFiles(schema: Omit<ProjectTemplateSchemaWithFiles, 'files'>, files: readonly ProjectTemplateFile[]): ProjectTemplateSchemaWithFiles {
  const value: ProjectTemplateSchemaWithFiles = { ...schema, ...(files.length ? { files: files.map(file => ({ ...file })) } : {}) };
  const issues = templateFileIssues(value);
  if (issues.length) throw new Error(issues[0].message);
  return value;
}

export type InitializationItem = { id: string; key: string; folder_id: string; name: string; media_type: ProjectTemplateFile['media_type']; size_bytes: string; sha256: string; state: 'pending' | 'processing' | 'complete' | 'failed' | 'needs_reauthorization'; error_code: string | null; upload_id: string | null; file_id: string | null; file_version_id: string | null };
export type ProjectInitializationView = { project_id: string; version: number; basis_hash: string; state: 'pending' | 'complete' | 'partial_failed'; items: InitializationItem[]; can_retry: boolean };
export type ProjectInitializationEvent = { id: string; project_id: string; version: number; kind: 'created' | 'retried' | 'progress' | 'failed' | 'completed'; actor_id: string | null; reason: string; error_code: string | null; snapshot: ProjectInitializationView; created_at: string };
export type InitializationHistory = { items: ProjectInitializationEvent[]; next_cursor: string | null };
export type InitializationRetryInput = { expected_version: number; basis_hash: string; reason: string };
export const initializationStateNames = { pending: '初始化待处理', complete: '初始化已完成', partial_failed: '部分初始化未完成' } as const;
export const initializationItemStateNames = { pending: '待处理', processing: '处理中', complete: '已正式提交', failed: '未完成', needs_reauthorization: '需要本人重新授权' } as const;
export const initializationEventNames = { created: '建立固定清单', retried: '人工重试失败项', progress: '处理进展', failed: '处理失败', completed: '处理完成' } as const;
const fail = (): never => { throw new Error('项目初始化依据不完整或已改变，请重新读取当前项目与初始化记录。'); };
function object(value: unknown): Record<string, unknown> { if (!value || typeof value !== 'object' || Array.isArray(value)) return fail(); return value as Record<string, unknown>; }
const identifier = (value: unknown): value is string => typeof value === 'string' && uuid.test(value);
const integer = (value: unknown): value is number => typeof value === 'number' && Number.isSafeInteger(value) && value > 0;
const nullableID = (value: unknown) => value === null || identifier(value);
const safeCode = (value: unknown) => value === null || typeof value === 'string' && /^[A-Za-z0-9_:-]{1,100}$/.test(value);
export function checkedInitialization(value: unknown, projectID: string): ProjectInitializationView {
  const v = object(value);
  if (!identifier(projectID) || v.project_id !== projectID || !integer(v.version) || typeof v.basis_hash !== 'string' || !digest.test(v.basis_hash)
    || !['pending', 'complete', 'partial_failed'].includes(String(v.state)) || typeof v.can_retry !== 'boolean' || !Array.isArray(v.items) || v.items.length > TEMPLATE_FILE_LIMIT) return fail();
  const ids = new Set<string>(), keys = new Set<string>();
  for (const raw of v.items) {
    const item = object(raw);
    if (!identifier(item.id) || ids.has(item.id) || typeof item.key !== 'string' || !keyPattern.test(item.key) || keys.has(item.key) || !identifier(item.folder_id)
      || typeof item.name !== 'string' || !fileNameValid(item.name) || !['text/plain', 'text/markdown'].includes(String(item.media_type))
      || typeof item.size_bytes !== 'string' || !/^[1-9]\d{0,4}$/.test(item.size_bytes) || Number(item.size_bytes) > TEMPLATE_FILE_BYTES
      || typeof item.sha256 !== 'string' || !digest.test(item.sha256) || !['pending', 'processing', 'complete', 'failed', 'needs_reauthorization'].includes(String(item.state))
      || !safeCode(item.error_code) || !nullableID(item.upload_id) || !nullableID(item.file_id) || !nullableID(item.file_version_id)
      || (item.file_id === null) !== (item.file_version_id === null) || item.state === 'complete' && (!item.file_id || !item.file_version_id || item.error_code !== null)
      || item.state !== 'complete' && (item.file_id !== null || item.file_version_id !== null)) return fail();
    ids.add(item.id); keys.add(item.key);
  }
  const items = v.items as InitializationItem[], complete = items.every(item => item.state === 'complete'), failed = items.some(item => item.state === 'failed' || item.state === 'needs_reauthorization');
  if ((v.state === 'complete') !== complete || (v.state === 'partial_failed') !== failed || v.can_retry && !failed) return fail();
  return value as ProjectInitializationView;
}
export function checkedInitializationHistory(value: unknown, projectID: string): InitializationHistory {
  const page = object(value);
  if (!Array.isArray(page.items) || page.items.length > 100 || !(page.next_cursor === null || typeof page.next_cursor === 'string' && page.next_cursor.length > 0 && page.next_cursor.length <= 4096 && !/[\u0000-\u001f\u007f]/.test(page.next_cursor))) return fail();
  const ids = new Set<string>();
  for (const raw of page.items) {
    const event = object(raw);
    if (!identifier(event.id) || ids.has(event.id) || event.project_id !== projectID || !integer(event.version) || !Object.prototype.hasOwnProperty.call(initializationEventNames, String(event.kind))
      || !nullableID(event.actor_id) || typeof event.reason !== 'string' || [...event.reason].length > 2000 || !safeCode(event.error_code)
      || typeof event.created_at !== 'string' || !Number.isFinite(Date.parse(event.created_at))) return fail();
    const snapshot = checkedInitialization(event.snapshot, projectID);
    if (snapshot.version !== event.version || snapshot.can_retry) return fail();
    ids.add(event.id);
  }
  return value as InitializationHistory;
}
export function initializationRetryInput(view: ProjectInitializationView, reason: string, confirmed: boolean, freshMFA: boolean): InitializationRetryInput {
  checkedInitialization(view, view.project_id);
  const why = reason.trim();
  if (!view.can_retry || !confirmed || !freshMFA || !why || [...why].length > 200 || /\u0000/u.test(why)) throw new Error('请重新读取可重试的失败清单、填写1至200字符原因，完成本人两步验证并明确确认。');
  return { expected_version: view.version, basis_hash: view.basis_hash, reason: why };
}
export function initializationRetryReceipt(value: unknown, before: ProjectInitializationView): boolean {
  try {
    const next = checkedInitialization(value, before.project_id);
    if (next.version <= before.version || next.items.length !== before.items.length) return false;
    return before.items.every(item => {
      const after = next.items.find(row => row.id === item.id);
      if (!after || ['key', 'folder_id', 'name', 'media_type', 'size_bytes', 'sha256'].some(key => after[key as keyof InitializationItem] !== item[key as keyof InitializationItem])) return false;
      return item.state !== 'complete' || after.state === 'complete' && after.file_id === item.file_id && after.file_version_id === item.file_version_id && after.upload_id === item.upload_id;
    });
  } catch { return false; }
}
export function initializationFileURL(item: InitializationItem, platform: 'web' | 'mobile'): string | undefined {
  if (item.state !== 'complete' || !identifier(item.file_id) || !identifier(item.file_version_id)) return undefined;
  return platform === 'web' ? '/files/' + item.file_id + '?version=' + item.file_version_id : '/pages/detail/index?kind=file&id=' + item.file_id + '&version=' + item.file_version_id;
}
