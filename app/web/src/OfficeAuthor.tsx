import { useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { useMutation } from '@tanstack/react-query';
import { api, ensureDownloadSession, type Schemas } from './api';
import { Dialog, Field, ErrorNotice } from './components';
import { useUploadQueue } from './UploadQueue';
import { sourceFingerprint } from './upload';
import { officeChanges, officeHint, officeKinds, type OfficeKind } from '@copypaste/contracts/office-author';
import { checkedOfficeEdit, checkedOfficeRead, checkedOfficeTargetArtifact, officeCapabilities, officeDraftDocument, officeOperationUnavailable, type OfficeCapabilityInput } from '@copypaste/contracts/office-capabilities';

type Props = { folder?: Schemas['Folder']; file?: Schemas['File'] };
export function OfficeAuthorButton({ folder, file }: Props) {
  const [open, setOpen] = useState(false);
  const capability = officeCapabilities({ platform: 'web', platformOfficeUploadAvailable: true, folder, file });
  if (!capability.entryVisible) return null;
  return <><button className='button secondary' onClick={() => setOpen(true)}>{file ? '查阅 Office 内容 / 编辑能力' : '新建 Office 文件'}</button>{open && <OfficeAuthor key={file ? [file.id, file.version, file.current_version_id, file.can_update].join(':') : folder?.id + ':' + folder?.version} folder={folder} file={file} close={() => setOpen(false)} />}</>;
}
function OfficeAuthor({ folder, file, close }: Props & { close(): void }) {
  const queue = useUploadQueue();
  const [kind, setKind] = useState<OfficeKind>('docx'), [name, setName] = useState(''), [title, setTitle] = useState(''), [content, setContent] = useState(''), [table, setTable] = useState('');
  const [basis, setBasis] = useState<Schemas['OfficeRead']>(), [head, setHead] = useState<Schemas['FileVersion']>(), [values, setValues] = useState<Record<string, Schemas['OfficeCell']>>({}), [page, setPage] = useState(0);
  const [artifact, setArtifact] = useState<Schemas['OfficeArtifact']>(), [confirmed, setConfirmed] = useState(false), [joined, setJoined] = useState(false), [createKey] = useState(() => crypto.randomUUID());
  const latest = useRef<OfficeCapabilityInput>({ platform: 'web', platformOfficeUploadAvailable: true, file, folder });
  const read = useMutation({ mutationFn: async () => {
    setBasis(undefined); setHead(undefined); setValues({}); setArtifact(undefined); setConfirmed(false);
    await ensureDownloadSession();
    const selected = latest.current.file!;
    const version = await api<Schemas['FileVersion']>('/files/' + selected.id + '/versions/' + selected.current_version_id);
    const value = await api<Schemas['OfficeRead']>('/files/' + selected.id + '/versions/' + selected.current_version_id + '/office');
    checkedOfficeRead(value, { file: latest.current.file!, head: version });
    return { value, version };
  }, onSuccess: ({ value, version }) => { setBasis(value); setHead(version); setPage(0); } });
  const render = useMutation({ mutationFn: async () => {
    const input = latest.current;
    if (!officeCapabilities(input).canRender) throw new Error('当前没有可生成候选的准确 Office 依据。');
    const body = file ? checkedOfficeEdit(input, values) : { expected_version: folder!.version, name, document: officeDraftDocument(kind, title, content, table) };
    await ensureDownloadSession();
    const value = await api<Schemas['OfficeArtifact']>((file ? '/files/' + file.id : '/folders/' + folder!.id) + '/office-render', { method: 'POST', body });
    return checkedOfficeTargetArtifact(value, latest.current);
  }, onSuccess: value => { setArtifact(value); setConfirmed(false); } });
  const submit = useMutation({ mutationFn: async () => {
    const a = checkedOfficeTargetArtifact(artifact!, latest.current);
    const bytes = Uint8Array.from(atob(a.content_base64), ch => ch.charCodeAt(0));
    const source = new File([bytes], a.name, { type: a.media_type, lastModified: 0 });
    if (await sourceFingerprint(source, undefined, a.upload.source_fingerprint) !== a.upload.source_fingerprint) throw new Error('生成文件的完整摘要不一致。');
    checkedOfficeTargetArtifact(a, latest.current);
    await queue.create(source, a.upload, createKey);
  }, onSuccess: () => setJoined(true) });
  const error = read.error ?? render.error ?? submit.error;
  const unavailable = read.error != null || officeOperationUnavailable(render.error) || submit.error != null;
  const input: OfficeCapabilityInput = { platform: 'web', platformOfficeUploadAvailable: true, file, folder, head, read: basis, unavailable };
  latest.current = input;
  const capability = officeCapabilities(input), units = capability.readConfirmed ? basis!.workspace.units : [];
  const busy = read.isPending || render.isPending || submit.isPending;
  const editable = new Set(capability.editableUnits.map(unit => unit.id));
  const facts = [capability.read, capability.extract, capability.create, capability.exactUnitEdit, capability.recovery];
  return <Dialog title={file ? 'Office 内容与操作能力' : '新建 Office 文件'} onClose={close} busy={busy}>
    <p className='muted'>{capability.notice}</p>
    <details><summary>按操作核对能力与限制</summary>{facts.map(fact => <p key={fact.label}><strong>{fact.label}</strong>（{fact.source} / {fact.state}）<br />{fact.detail}</p>)}<p className='muted'>人工原件 ≤8MiB、候选 ≤12MiB；秘书原件/候选 ≤1MiB、编辑 ≤64 项、结构化输入 ≤48KiB。Android 这里只说明原生源码适配器，非实际 APK 验收。</p></details>
    <ErrorNotice error={error} />
    {joined ? <p role='status'>已加入上传队列。<Link to='/uploads'>查看传输、扫描和正式提交</Link></p> : artifact && capability.canQueue ? <>
      <h3>{artifact.name}</h3><p>{artifact.size_bytes} 字节 · {artifact.workspace.units.length} 个内容片段</p>
      {artifact.workspace.warnings.map(text => <p className='muted' key={text}>{text}</p>)}
      {artifact.workspace.units.slice(0, 10).map(unit => <p key={unit.id}><strong>{unit.group} · {unit.label}</strong> {unit.value}</p>)}
      <p className='muted'>预览展示前 10 个片段；文件 SHA-256：<code>{artifact.sha256}</code></p>
      <label className='checkbox-label'><input type='checkbox' checked={confirmed} onChange={e => setConfirmed(e.target.checked)} />我已核对内容和目标，确认加入上传队列。</label>
      <div className='dialog-actions'><button className='button secondary' disabled={busy} onClick={() => { setArtifact(undefined); setConfirmed(false); }}>返回修改</button><button className='button primary' disabled={busy || !confirmed || !capability.canQueue} onClick={() => submit.mutate()}>加入上传队列</button></div>
    </> : <>
      {file ? <><p>读取目标：{file.name} · 当前版本内容；无更新权限也可尝试只读读取。</p><button className='button secondary' disabled={busy} onClick={() => { render.reset(); submit.reset(); read.mutate(); }}>{basis ? '重新读取准确依据（清空修改）' : '尝试读取当前 Office 内容'}</button>
        {capability.readConfirmed && basis?.workspace.warnings.map(text => <p key={text} className='muted'>{text}</p>)}
        {units.slice(page * 20, page * 20 + 20).map(unit => editable.has(unit.id) ? <Field key={unit.id} label={unit.group + ' · ' + unit.label} hint={unit.kind === 'formula' ? '安全公式子集；由原编辑器重算' : undefined}>
          <textarea rows={2} maxLength={8192} disabled={busy} value={values[unit.id]?.value ?? unit.value} onChange={e => setValues(current => ({ ...current, [unit.id]: { kind: unit.kind, value: e.target.value } }))} />
        </Field> : <p key={unit.id}><strong>{unit.group} · {unit.label} · 只读</strong><br />{unit.value}</p>)}
        {units.length > 20 && <div className='dialog-actions'><button className='button secondary' disabled={page === 0 || busy} onClick={() => setPage(p => p - 1)}>上一页</button><span>{page + 1} / {Math.ceil(units.length / 20)}</span><button className='button secondary' disabled={(page + 1) * 20 >= units.length || busy} onClick={() => setPage(p => p + 1)}>下一页</button></div>}
      </> : capability.canCreate && <>
        <Field label='文件类型'><select value={kind} disabled={busy} onChange={e => setKind(e.target.value as OfficeKind)}>{Object.entries(officeKinds).map(([key, label]) => <option key={key} value={key}>{label}</option>)}</select></Field>
        <Field label='文件名称'><input value={name} maxLength={180} disabled={busy} onChange={e => setName(e.target.value)} /></Field>
        <Field label='文档标题'><input value={title} maxLength={256} disabled={busy} onChange={e => setTitle(e.target.value)} /></Field>
        <Field label='文档内容' hint={officeHint[kind]}><textarea rows={8} maxLength={100000} value={content} disabled={busy} onChange={e => setContent(e.target.value)} /></Field>
        {kind === 'docx' && <Field label='可选表格' hint='从表格粘贴，Tab 分列、换行分行；各行列数一致。'><textarea rows={4} value={table} disabled={busy} maxLength={50000} onChange={e => setTable(e.target.value)} /></Field>}
      </>}
      <div className='dialog-actions'><button className='button secondary' disabled={busy} onClick={close}>关闭</button>{capability.canRender && <button className='button primary' disabled={busy || (file ? !basis || !officeChanges(basis.workspace, values).length : !name.trim())} onClick={() => render.mutate()}>生成并核对候选文件</button>}</div>
    </>}
  </Dialog>;
}
