import { Text, View } from '@tarojs/components';
import { useRef, useState } from 'react';
import { client } from '../../platform/taro';
import { MobileError, type Schemas } from '../../platform/session';
import { officeWritable as platformOfficeUploadAvailable, queueOfficeArtifact } from '../../platform/office-upload';
import { Action, Check, Notice, Section } from '../../ui';
import { SelectField, TextField } from '../business/controls';
import { officeChanges, officeHint, officeKinds, type OfficeKind } from '@copypaste/contracts/office-author';
import { checkedOfficeEdit, checkedOfficeRead, checkedOfficeTargetArtifact, officeCapabilities, officeDraftDocument, officeOperationUnavailable, OfficeDraftInputError, type OfficeCapabilityInput } from '@copypaste/contracts/office-capabilities';

export function OfficePanel({ folder, file }: { folder?: Schemas['Folder']; file?: Schemas['File'] }) {
  const [open, setOpen] = useState(false), [busy, setBusy] = useState(false), [error, setError] = useState<unknown>();
  const [kind, setKind] = useState<OfficeKind>('docx'), [name, setName] = useState(''), [title, setTitle] = useState(''), [content, setContent] = useState(''), [table, setTable] = useState('');
  const [basis, setBasis] = useState<Schemas['OfficeRead']>(), [head, setHead] = useState<Schemas['FileVersion']>(), [values, setValues] = useState<Record<string, Schemas['OfficeCell']>>({}), [page, setPage] = useState(0), [confirmed, setConfirmed] = useState(false), [artifact, setArtifact] = useState<Schemas['OfficeArtifact']>();
  const [errorOperation, setErrorOperation] = useState<'read' | 'render' | 'submit'>('read');
  const unavailable = errorOperation === 'render' ? officeOperationUnavailable(error) : error != null;
  const input: OfficeCapabilityInput = { platform: client.device, platformOfficeUploadAvailable, folder, file, head, read: basis, unavailable };
  const latest = useRef(input); latest.current = input;
  const capability = officeCapabilities(input);
  if (!capability.entryVisible) return null;
  async function action(fn: () => Promise<void>, operation: 'read' | 'render' | 'submit') { setBusy(true); setErrorOperation(operation); setError(undefined); try { await fn(); } catch (e) { setError(e instanceof MobileError || e instanceof OfficeDraftInputError ? e : new MobileError('OFFICE_UNCONFIRMED', e instanceof Error ? e.message : '文档操作未确认，请核对。')); } finally { setBusy(false); } }
  async function read() {
    setBasis(undefined); setHead(undefined); setValues({}); setArtifact(undefined); setConfirmed(false);
    const selected = latest.current.file!;
    const version = await client.request<Schemas['FileVersion']>('/files/' + selected.id + '/versions/' + selected.current_version_id);
    const value = await client.request<Schemas['OfficeRead']>('/files/' + selected.id + '/versions/' + selected.current_version_id + '/office');
    checkedOfficeRead(value, { file: latest.current.file!, head: version });
    setBasis(value); setHead(version); setPage(0);
  }
  async function render() {
    const current = latest.current;
    if (!officeCapabilities(current).canRender) throw new Error('当前没有可生成候选的准确 Office 依据。');
    const body = file ? checkedOfficeEdit(current, values) : { expected_version: folder!.version, name, document: officeDraftDocument(kind, title, content, table) };
    const value = await client.request<Schemas['OfficeArtifact']>((file ? '/files/' + file.id : '/folders/' + folder!.id) + '/office-render', { method: 'POST', body, key: client.operationKey() });
    setArtifact(checkedOfficeTargetArtifact(value, latest.current)); setConfirmed(false);
  }
  if (!open) return <Action secondary onClick={() => { setOpen(true); if (file) void action(read, 'read'); }}>{file ? '查阅 Office 内容 / 编辑能力' : '新建 Office 文件'}</Action>;
  const units = capability.readConfirmed ? basis!.workspace.units : [], editable = new Set(capability.editableUnits.map(unit => unit.id));
  return <Section title={file ? 'Office 内容与操作能力' : '新建 Office 文件'}><View className='cp-pad'><Notice error={error} />
    <Text className='cp-muted cp-small'>{capability.notice}</Text>
    {[capability.read, capability.extract, capability.create, capability.exactUnitEdit, capability.recovery].map(fact => <View key={fact.label}><Text className='cp-label'>{fact.label} · {fact.source} / {fact.state}</Text><Text className='cp-muted cp-small'>{fact.detail}</Text></View>)}
    <Text className='cp-muted cp-small'>人工原件 ≤8MiB、候选 ≤12MiB；秘书原件/候选 ≤1MiB、编辑 ≤64 项、结构化输入 ≤48KiB。Android 这里只说明原生源码适配器，非实际 APK 验收；微信/抖音 Office 始终只读。</Text>
    {artifact && capability.canQueue ? <><Text className='cp-row-title'>{artifact.name}</Text>{artifact.workspace.warnings.map(text => <Text key={text}>{text}</Text>)}{artifact.workspace.units.slice(0, 10).map(unit => <Text key={unit.id}>{unit.group} · {unit.label}：{unit.value}</Text>)}<Text className='cp-code' selectable>{artifact.sha256}</Text><Check checked={confirmed} disabled={busy} onChange={setConfirmed}>我已核对候选内容，确认加入上传队列。</Check><Action disabled={!confirmed || !capability.canQueue} loading={busy} onClick={() => void action(async () => { const value = checkedOfficeTargetArtifact(artifact, latest.current); await queueOfficeArtifact(value); setArtifact(undefined); setOpen(false); }, 'submit')}>加入上传队列</Action><Action secondary disabled={busy} onClick={() => setArtifact(undefined)}>返回修改</Action></> : <>
      {file ? <><Action secondary disabled={busy} onClick={() => void action(read, 'read')}>重新读取准确依据并清空修改</Action>{capability.readConfirmed && basis?.workspace.warnings.map(text => <Text key={text}>{text}</Text>)}
        {units.slice(page * 20, page * 20 + 20).map(unit => editable.has(unit.id) ? <TextField key={unit.id} name={'office-' + unit.id} label={unit.group + ' · ' + unit.label + '（' + unit.kind + '）'} value={values[unit.id]?.value ?? unit.value} onChange={value => setValues(old => ({ ...old, [unit.id]: { kind: unit.kind, value } }))} disabled={busy} multiline max={8192} /> : <View key={unit.id}><Text className='cp-label'>{unit.group} · {unit.label} · 只读</Text><Text selectable>{unit.value}</Text></View>)}
        {units.length > 20 && <><Text>{page + 1} / {Math.ceil(units.length / 20)}</Text><Action secondary disabled={busy || page === 0} onClick={() => setPage(p => p - 1)}>上一页</Action><Action secondary disabled={busy || (page + 1) * 20 >= units.length} onClick={() => setPage(p => p + 1)}>下一页</Action></>}
      </> : capability.canCreate && <>
        <SelectField label='文件类型' value={kind} options={Object.entries(officeKinds) as [string,string][]} onChange={value => setKind(value as OfficeKind)} disabled={busy} />
        <TextField name='office-name' label='文件名称' value={name} onChange={setName} disabled={busy} max={180} />
        <TextField name='office-title' label='文档标题' value={title} onChange={setTitle} disabled={busy} max={256} />
        <TextField name='office-content' label={'文档内容 · ' + officeHint[kind]} value={content} onChange={setContent} disabled={busy} multiline max={100000} />
        {kind === 'docx' && <TextField name='office-table' label='可选表格：Tab 分列，换行分行' value={table} onChange={setTable} disabled={busy} multiline max={50000} />}
      </>}
      {capability.canRender && <Action loading={busy} disabled={file ? !basis || !officeChanges(basis.workspace, values).length : !name.trim()} onClick={() => void action(render, 'render')}>生成并核对候选文件</Action>}
    </>}
    <Action secondary disabled={busy} onClick={() => { setOpen(false); setBasis(undefined); setHead(undefined); setValues({}); setArtifact(undefined); setError(undefined); }}>关闭文档工作区</Action>
  </View></Section>;
}
