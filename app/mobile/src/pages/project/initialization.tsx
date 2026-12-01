import { Text, View } from '@tarojs/components';
import Taro from '@tarojs/taro';
import { useState } from 'react';
import { checkedInitialization, checkedInitializationHistory, initializationEventNames, initializationFileURL, initializationItemStateNames, initializationRetryInput, initializationRetryReceipt, initializationStateNames, type ProjectInitializationEvent, type ProjectInitializationView } from '@copypaste/contracts/project-initialization';
import { useCollection, useRecord } from '../../platform/collection';
import { CommandNotice, MFAConfirmation, useCommand } from '../../platform/command';
import { client } from '../../platform/taro';
import { MobileError, type Schemas } from '../../platform/session';
import { TextField } from '../business/controls';
import { Action, Busy, Check, Empty, Fact, Notice, Section, date } from '../../ui';

export function ProjectInitializationItems({ value, historical = false }: { value: ProjectInitializationView; historical?: boolean }) {
  return <>{!value.items.length ? <Empty>此项目没有固定文本文件清单；不补造旧项目的文件或处理历史。</Empty> : value.items.map(item => {
    const url = initializationFileURL(item, 'mobile');
    return <View className='cp-pad' key={item.id}><Text className='cp-row-title'>{item.name} · {initializationItemStateNames[item.state]}</Text><Text className='cp-small cp-paragraph'>{item.key} · {item.media_type} · {item.size_bytes} 字节</Text><Fact label='固定目标目录'><Text className='cp-code'>{item.folder_id}</Text></Fact><Fact label='固定内容SHA-256'><Text className='cp-code'>{item.sha256}</Text></Fact>{item.state === 'needs_reauthorization' && <Text className='cp-notice cp-paragraph'>原会话或授权已失效。当前有权本人须重新核对并完成两步验证后明确接手，不复用旧许可。</Text>}{item.error_code && <Text className='cp-muted cp-small cp-paragraph'>处理代码：{item.error_code}。请核对配置、权限和实际上传；未完成不能视为文件可用。</Text>}{url && <Action secondary onClick={() => void Taro.navigateTo({ url })}>{historical ? '按当前权限查看历史准确版本' : '查看准确正式文件版本'}</Action>}</View>;
  })}</>;
}

export default function ProjectInitialization({ project, me, onCommitted }: { project: Schemas['Project']; me: Schemas['Me']; onCommitted?(): void }) {
  const record = useRecord<unknown>('/projects/' + project.id + '/initialization');
  const [history, setHistory] = useState(false), [retrying, setRetrying] = useState(false);
  let value: ProjectInitializationView | undefined, error = record.error;
  if (!record.loading && !error && record.value) { try { value = checkedInitialization(record.value, project.id); } catch { error = new MobileError('INVALID_RESPONSE', '初始化清单未能核对，请重新读取当前项目与初始化记录。'); } }
  const canRetry = value?.can_retry && me.actions.includes('project.update') && !['closing', 'archived', 'cancelled'].includes(project.state);
  const refresh = () => { setRetrying(false); record.reload(); onCommitted?.(); };
  return <Section title='项目初始化文件'><View className='cp-pad'><Text className='cp-muted cp-small'>固定文本文件另经上传、扫描与正式提交。项目已创建不代表文件已经可用；请按准确版本核对。</Text><Notice error={error} />{record.loading ? <Busy /> : value && <><Fact label='当前初始化'><Text>{initializationStateNames[value.state]} · 清单版本 {value.version}</Text><Text>已正式提交 {value.items.filter(item => item.state === 'complete').length}/{value.items.length} 项</Text></Fact><Fact label='当前固定依据'><Text className='cp-code'>{value.basis_hash}</Text></Fact><ProjectInitializationItems value={value} />{value.state !== 'complete' && <Text className='cp-notice cp-paragraph'>处理中的条目请稍后手动刷新；不自动重试写入。重试仅处理失败或需重新授权项，已完成的正式版本不变。</Text>}{canRetry ? <Action disabled={retrying} onClick={() => setRetrying(true)}>核对并重试未完成项</Action> : value.state === 'partial_failed' && <Text className='cp-muted cp-small cp-paragraph'>当前项目状态或目标目录/文件权限不允许重试；历史记录不赋予操作权限。</Text>}{retrying && canRetry && <RetryInitialization key={value.version + ':' + value.basis_hash} basis={value} me={me} onCommitted={refresh} onClose={() => setRetrying(false)} />}<Action secondary onClick={() => setHistory(open => !open)}>{history ? '收起初始化历史' : '查看初始化历史'}</Action>{history && <InitializationHistory key={project.id + ':' + value.version} projectID={project.id} />}</>}<Action secondary loading={record.loading} onClick={refresh}>重新读取初始化与权限</Action></View></Section>;
}

function RetryInitialization({ basis, me, onCommitted, onClose }: { basis: ProjectInitializationView; me: Schemas['Me']; onCommitted(): void; onClose(): void }) {
  const [reason, setReason] = useState(''), [confirmed, setConfirmed] = useState(false), [fresh, setFresh] = useState(false), [error, setError] = useState<unknown>();
  const binding = JSON.stringify([client.epoch, me.user.id, me.authorization_version, 'project-initialization-retry', basis.project_id, basis.version, basis.basis_hash]);
  const command = useCommand<unknown>(onCommitted, binding, value => initializationRetryReceipt(value, basis));
  const disabled = command.busy || command.blocked;
  return <Section title='明确接手固定未完成项'><View className='cp-pad'><Notice error={error ?? command.error} /><CommandNotice blocked={command.blocked} /><Text className='cp-paragraph'>清单版本 {basis.version}。只处理失败或需要重新授权的条目，不更换模板修订、不覆盖已正式提交文件。</Text><TextField name='initialization-retry-reason' label='本次重试原因' value={reason} max={200} multiline disabled={disabled} onChange={reason => { setReason(reason); setConfirmed(false); }} /><Check checked={confirmed} disabled={disabled} onChange={setConfirmed}>我已核对当前固定清单与目标目录，由本人接手未完成项，保留已完成版本</Check><MFAConfirmation onFresh={setFresh} disabled={disabled} /><Action loading={command.busy} disabled={disabled || !fresh || !confirmed || !reason.trim()} onClick={() => {
    try { const input = initializationRetryInput(basis, reason, confirmed, fresh); setError(undefined); void command.submit('/projects/' + basis.project_id + '/initialization/retry', input); }
    catch (cause) { setError(new MobileError('INPUT_REQUIRED', cause instanceof Error ? cause.message : '请核对当前清单与操作声明。')); }
  }}>确认重试固定未完成项</Action><Action secondary disabled={command.busy} onClick={onClose}>关闭本次重试</Action><Text className='cp-muted cp-small'>输入仅在此表单内保留，关闭或刷新不保存。若结果未知，请先读取当前清单与历史，不要重建项目或重复文件；重新读取后须重新核对、确认并验证身份。</Text></View></Section>;
}

function InitializationHistory({ projectID }: { projectID: string }) {
  const history = useCollection<ProjectInitializationEvent>('/projects/' + projectID + '/initialization/history?limit=20');
  const [expanded, setExpanded] = useState<string>();
  let items: ProjectInitializationEvent[] = [], error = history.error;
  if (!error) {
    try { checkedInitializationHistory({ items: [], next_cursor: history.next }, projectID); const ids = new Set<string>(); for (const event of history.items) { checkedInitializationHistory({ items: [event], next_cursor: null }, projectID); if (ids.has(event.id)) throw new Error('duplicate'); ids.add(event.id); } items = history.items; }
    catch { error = new MobileError('INVALID_RESPONSE', '初始化历史未能完整核对，请重新读取。'); }
  }
  return <Section title='固定处理历史'><Notice error={error} />{history.loading ? <Busy /> : !items.length && !error ? <Empty>尚无已记录历史，不补算旧项目文件处理。</Empty> : items.map(item => <View className='cp-pad' key={item.id}><Text className='cp-row-title'>{initializationEventNames[item.kind]} · 清单版本 {item.version}</Text><Text className='cp-paragraph'>{item.reason || '未记录人工原因'}</Text><Text className='cp-muted cp-small'>{date(item.created_at)} · {item.actor_id ? '操作者标识 ' + item.actor_id : '系统处理'}</Text>{item.error_code && <Text className='cp-small cp-paragraph'>处理代码：{item.error_code}</Text>}<Action secondary onClick={() => setExpanded(expanded === item.id ? undefined : item.id)}>{expanded === item.id ? '收起' : '查看'}当时固定清单</Action>{expanded === item.id && <><Text className='cp-paragraph'>{initializationStateNames[item.snapshot.state]}</Text><ProjectInitializationItems value={item.snapshot} historical /></>}</View>)}{history.next && !error && <Action secondary loading={history.moreBusy} onClick={() => void history.more()}>加载更早初始化记录</Action>}<Action secondary loading={history.loading} onClick={history.reload}>重新读取处理历史</Action><Text className='cp-muted cp-small cp-paragraph'>历史只表示当时事实。准确文件链接仍按当前普通权限读取，不提供新权限或重试能力。</Text></Section>;
}
