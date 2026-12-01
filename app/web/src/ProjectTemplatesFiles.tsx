import { Field } from './components';
import { standardProjectFolders, templateUTF8Bytes, TEMPLATE_FILE_BYTES, TEMPLATE_FILE_LIMIT, type ProjectTemplateFile, type TemplateFileIssue } from '@copypaste/contracts/project-initialization';

export function ProjectTemplateFiles({ files }: { files: readonly ProjectTemplateFile[] }) {
  return <><h4>固定文本文件（{files.length}）</h4><p className="form-note">逐字生成TXT／Markdown，不替换项目名称等变量。正式文件仍须完成上传、扫描与提交；创建项目不代表文件已经可用。</p>{files.length ? files.map(file => <article className="template-task" key={file.key}><strong>{file.folder || '项目资料根目录'} / {file.name}</strong><p className="muted">{file.key} · {file.media_type} · {templateUTF8Bytes(file.content)} 字节</p><details><summary>查看固定文本：{file.name}</summary><p className="prose-text">{file.content}</p></details></article>) : <p className="muted">此修订不生成固定文本文件。</p>}</>;
}

export function ProjectTemplateFileEditor({ files, folders, issues, onChange }: { files: ProjectTemplateFile[]; folders: string[]; issues: TemplateFileIssue[]; onChange(files: ProjectTemplateFile[]): void }) {
  const options = [...new Set(['', ...standardProjectFolders, ...folders.filter(Boolean)])];
  const update = (index: number, patch: Partial<ProjectTemplateFile>) => onChange(files.map((file, i) => i === index ? { ...file, ...patch } : file));
  const errors = (index: number, field: string) => issues.filter(issue => issue.path === 'files.' + index + '.' + field).map(issue => issue.message).join(' ');
  return <section id="template-files" tabIndex={-1} aria-label="模板固定文本文件"><div className="section-heading compact"><h3>初始化文本文件（{files.length}/{TEMPLATE_FILE_LIMIT}）</h3><button type="button" className="button secondary" disabled={files.length >= TEMPLATE_FILE_LIMIT} onClick={() => onChange([...files, { key: '', folder: '', name: '', media_type: 'text/plain', content: '' }])}>添加固定文本文件</button></div><p className="form-note">每个文件最多48 KiB UTF-8，最多20个；整份模板最多256 KiB JSON。仅支持TXT／Markdown，内容不做变量替换。模板是公司通用配置，请勿填写密码、令牌或真实业务秘密。</p>
    {issues.filter(issue => issue.path === 'files').map((issue, i) => <p key={i} className="notice danger" role="alert">{issue.message}</p>)}
    {files.map((file, index) => <section key={index} className="template-task" aria-label={'固定文本文件 ' + (index + 1)}><h4>文件 {index + 1}</h4>
      <Field label={'文件 ' + (index + 1) + ' 标识'} hint={errors(index, 'key') || '小写字母开头，仅字母、数字或连字符；本修订内唯一。'}><input id={'template-file-' + index + '-key'} required maxLength={64} value={file.key} aria-invalid={!!errors(index, 'key')} onChange={event => update(index, { key: event.target.value })} /></Field>
      <Field label={'文件 ' + (index + 1) + ' 目标目录'} hint={errors(index, 'folder') || '仅可选择项目根、标准目录或上方已声明的一级目录。'}><select id={'template-file-' + index + '-folder'} value={file.folder} aria-invalid={!!errors(index, 'folder')} onChange={event => update(index, { folder: event.target.value })}>{!options.includes(file.folder) && <option value={file.folder}>{file.folder}（已移除，请重选）</option>}{options.map(folder => <option key={folder} value={folder}>{folder || '项目资料根目录'}</option>)}</select></Field>
      <Field label={'文件 ' + (index + 1) + ' 格式'} hint={errors(index, 'media_type')}><select id={'template-file-' + index + '-media_type'} value={file.media_type} onChange={event => update(index, { media_type: event.target.value as ProjectTemplateFile['media_type'] })}><option value="text/plain">TXT（.txt）</option><option value="text/markdown">Markdown（.md／.markdown）</option></select></Field>
      <Field label={'文件 ' + (index + 1) + ' 名称'} hint={errors(index, 'name') || '不含目录或路径；同一目录内规范化后的名称不能重复。'}><input id={'template-file-' + index + '-name'} required maxLength={200} value={file.name} aria-invalid={!!errors(index, 'name')} onChange={event => update(index, { name: event.target.value })} /></Field>
      <Field label={'文件 ' + (index + 1) + ' 完整固定文本'} hint={errors(index, 'content') || (templateUTF8Bytes(file.content) + ' / ' + TEMPLATE_FILE_BYTES + ' 字节 · 统一LF或CRLF换行')}><textarea id={'template-file-' + index + '-content'} required rows={6} maxLength={TEMPLATE_FILE_BYTES} value={file.content} aria-invalid={!!errors(index, 'content')} onChange={event => update(index, { content: event.target.value })} /></Field>
      <button type="button" className="button secondary" onClick={() => onChange(files.filter((_, i) => i !== index))}>移除文件 {index + 1}</button>
    </section>)}
  </section>;
}
