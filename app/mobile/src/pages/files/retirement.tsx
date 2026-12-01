import {DerivedRetirement} from './derived-retirement';
import { Text, View } from '@tarojs/components';
import { useState } from 'react';
import { checkedRetirementPlan, checkedCompletedDraftRetirementPlan, checkedRetirementScope, completedDraftRetirementCreate, retirementCandidateLabel, retirementObjectLabel, retirementKinds, retirementStates, retirementBlockers, retirementCreate, retirementDecision, retirementCanRenew, retirementRenewal, checkedRetirementRenewalResult, checkedRetirementAuthorization, type RetirementAuthorization, type RetirementCandidate, type RetirementPlan, type RetirementItem } from '@copypaste/contracts/object-retirement';
import { useCollection, useRecord } from '../../platform/collection';
import { CommandNotice, MFAConfirmation, useCommand } from '../../platform/command';
import { MobileError, type Schemas } from '../../platform/session';
import { Action, Busy, Check, Empty, Fact, Notice, Row, Section, bytes, date } from '../../ui';
import { TextField } from '../business/controls';
import { fileLifecycleReceiptBinding, fileLifecycleReceiptKey, fileLifecycleReceiptPage, lifecycleCoverage, lifecycleErrorReason, type LifecycleBoundReceiptPage, type LifecycleScope } from '@copypaste/contracts/file-lifecycle-evidence';
import { FileLifecycleEvidence, FileLifecycleReceiptEvidence } from './lifecycle-evidence';

export function ObjectRetirement({ file, me }: { file: Schemas['File']; me: Schemas['Me'] }) {
 const [open,setOpen] = useState(false), [revision,setRevision] = useState(0), [selected,setSelected] = useState<string>();
 function refresh(id = selected) { setSelected(id); setRevision(v => v + 1); }
 return <Section title='原件保留与清理'><DerivedRetirement file={file} me={me}/><Text className='cp-muted cp-paragraph'>盘点这个文件的历史正式原件与已提交上传的草稿，经过保留期、观察期和人工批准后逐项处理。</Text><Action secondary onClick={() => setOpen(!open)}>{open ? '收起原件清理' : '盘点历史与草稿原件'}</Action>{open && <><Action secondary onClick={() => refresh()}>刷新原件与清单</Action><Workspace key={[file.id,file.version,me.user.id,me.authorization_version,revision].join(':')} file={file} me={me} selected={selected} refresh={refresh} /></>}</Section>;
}
export function CompletedDraftRetirement({folder,me}:{folder:Schemas['Folder'];me:Schemas['Me']}) {
 const [open,setOpen]=useState(false),[revision,setRevision]=useState(0),[selected,setSelected]=useState<string>();
 function refresh(id=selected){setSelected(id);setRevision(v=>v+1);}
 return <Section title='已完成上传草稿'><Text className='cp-muted cp-paragraph'>盘点本目录尚未提交的新文件和替换上传。保留期从最新完成观察时间计算；批准后永久停止这次上传。</Text><Action secondary onClick={()=>setOpen(!open)}>{open?'收起上传草稿':'盘点未提交的上传'}</Action>{open && <><Action secondary onClick={()=>refresh()}>刷新原件与清单</Action><Workspace key={[folder.id,folder.version,me.user.id,me.authorization_version,revision].join(':')} file={folder} completed me={me} selected={selected} refresh={refresh}/></>}</Section>;
}
function asError(e: unknown) { return e instanceof MobileError ? e : new MobileError('RETIREMENT_INVALID',e instanceof Error ? e.message : '请刷新核对原件清单。'); }
function Workspace({ file,completed=false,me,selected,refresh }: { completed?:boolean; file:Schemas['File']|Schemas['Folder']; me:Schemas['Me']; selected?:string; refresh(id?:string):void }) {
 const checked=completed?checkedCompletedDraftRetirementPlan:checkedRetirementPlan,base=completed?'/folders/'+file.id+'/completed-draft-retirement':'/files/'+file.id+'/object-retirement';
 const candidates = useCollection<RetirementCandidate>(base+'-candidates?limit=20'), plans = useCollection<RetirementPlan>(base+'-plans?limit=10');
 const [candidate,setCandidate] = useState<RetirementCandidate>(), [reason,setReason] = useState(''), [id,setID] = useState(selected), [action,setAction] = useState<'approve'|'cancel'|'reauthorize'|RetirementItem>(), [receipt,setReceipt] = useState<string>(), [localError,setLocalError] = useState<unknown>();
 const detail = useRecord<RetirementPlan>(id ? '/object-retirement-plans/' + id : null);
 const command = useCommand<RetirementPlan>(p => refresh(p.id),[file.id,file.version,me.user.id,me.authorization_version,completed?'completed-retirement-create':'retirement-create'].join(':'),p => checked(p,file.id).state === 'observing' && p.snapshot.target_id === candidate?.target_id && p.snapshot.kind === candidate?.kind);
 let plan:RetirementPlan|undefined,integrity:unknown;
 try { if (detail.value && !detail.error) plan = checked(detail.value,file.id,id); plans.items.forEach(p => checked(p,file.id)); } catch (e) { integrity = asError(e); }
 const scope:LifecycleScope={kind:completed?'folder':'file',id:file.id,plan_id:id??''},receiptItem=plan?.items.find(item=>item.id===receipt);
 const locked = command.busy || command.blocked;
 return <View><Notice error={candidates.error ?? plans.error ?? detail.error ?? integrity ?? localError ?? command.error} /><CommandNotice blocked={command.blocked} />
 <Section title='固定候选'>{candidates.loading ? <Busy /> : !candidates.error && candidates.items.length ? candidates.items.map(row => <Fact key={row.kind + row.target_id} label={retirementCandidateLabel(row)}><Text>{bytes(row.size_bytes)} · {row.retain_until ? '保留至 ' + date(row.retain_until) : '保留制度待明确'}</Text><Check checked={candidate?.kind === row.kind && candidate.target_id === row.target_id} disabled={!row.eligible || locked} onChange={value => setCandidate(value ? row : undefined)}>选择{retirementCandidateLabel(row)}</Check>{row.blocking_reasons.map(code => <Text key={code} className='cp-muted cp-paragraph'>{retirementBlockers[code] ?? code}</Text>)}</Fact>) : !candidates.error && <Empty>没有可见的固定原件候选。</Empty>}
 {candidates.next && <Action secondary loading={candidates.moreBusy} onClick={() => void candidates.more()}>加载更多原件候选</Action>}<TextField name='retirement-reason' label='原件清理原因' multiline value={reason} onChange={setReason} disabled={locked} /><Action secondary loading={command.busy} disabled={command.blocked || !candidate || !reason.trim() || !!candidates.error} onClick={() => { try { if (!candidate) return; const body = completed?completedDraftRetirementCreate(candidate,reason):retirementCreate(candidate,reason); setLocalError(undefined); void command.submit(base+'-plans',body); } catch (e) { setLocalError(asError(e)); } }}>建立原件观察清单</Action></Section>
 <Section title='原件清单记录'>{plans.loading ? <Busy /> : !plans.error && !integrity && plans.items.map(p => <Row key={p.id} title={retirementStates[p.state] + ' · ' + retirementKinds[p.snapshot.kind]} subtitle={p.reason} onClick={() => { setID(p.id); setAction(undefined); setReceipt(undefined); }} />)}{plans.next && <Action secondary loading={plans.moreBusy} onClick={() => void plans.more()}>加载更多原件清单</Action>}</Section>
 {detail.loading && <Busy />}{plan && !integrity && <Section title={retirementStates[plan.state]}><FileLifecycleEvidence plan={plan} scope={scope} inventory={lifecycleCoverage(!plans.loading,!!plans.next,!!plans.error)} /><Text>{retirementCandidateLabel(plan.snapshot)}</Text><Text className='cp-notice'>批准会不可逆地停用所选原件。停止只停止剩余清理；已有结果和历史元数据继续保留。</Text><Fact label='观察期结束'><Text>{date(plan.ready_after)}</Text></Fact><Fact label='初次批准有效期至'><Text>{date(plan.expires_at)}</Text></Fact><Fact label='固定清单摘要'><Text className='cp-code' selectable>{plan.snapshot_sha256}</Text></Fact>
 {plan.authorization && <Text>最近重新授权：第{plan.authorization.sequence}次 · {date(plan.authorization.authorized_at)} · {plan.authorization.reason}</Text>}<Authorizations key={[plan.id,plan.version,plan.snapshot_sha256].join(':')} plan={plan} />
 {plan.items.map(item => <Fact key={item.id} label={retirementObjectLabel(item) + ' · ' + retirementStates[item.state]}><Text className='cp-code' selectable>{item.id}</Text><Text>ordinal {item.ordinal} · provider {item.provider} · role {item.role ?? '未单列'} · 修订 {item.version} · generation {item.generation} · {item.attempts}次结果{item.last_error ? ' · ' + lifecycleErrorReason(item.last_error) : ''}</Text>{item.confirmed_at && <Text>确认于 {date(item.confirmed_at)}</Text>}<Action secondary onClick={() => setReceipt(item.id)}>查阅原件回执</Action>{plan!.state === 'approved' && ['failed','blocked'].includes(item.state) && <Action secondary onClick={() => setAction(item)}>重试此原件</Action>}</Fact>)}
 {retirementCanRenew(plan) && <Action secondary onClick={() => setAction('reauthorize')}>重新授权剩余原件</Action>}{plan.state === 'observing' && <Action onClick={() => setAction('approve')}>核对原件并批准</Action>}{['observing','approved'].includes(plan.state) && <Action secondary onClick={() => setAction('cancel')}>停止剩余原件清理</Action>}<Action secondary onClick={() => refresh(plan!.id)}>刷新原件清单</Action>{action && <Decision key={[plan.id,plan.version,typeof action === 'string' ? action : action.id + action.version].join(':')} plan={plan} action={action} me={me} close={() => setAction(undefined)} saved={p => refresh(p.id)} />}{receiptItem && <Receipts key={fileLifecycleReceiptKey(fileLifecycleReceiptBinding(plan,scope,receiptItem))} plan={plan} scope={scope} item={receiptItem} />}</Section>}
 </View>;
}
function Decision({plan,action,me,close,saved}:{plan:RetirementPlan;action:'approve'|'cancel'|'reauthorize'|RetirementItem;me:Schemas['Me'];close():void;saved(p:RetirementPlan):void}) {
 const [reason,setReason] = useState(''), [ack,setAck] = useState(false), [fresh,setFresh] = useState(false), [error,setError] = useState<unknown>();
 const item = typeof action === 'string' ? undefined : action, mode = item ? 'retry' : action as 'approve'|'cancel'|'reauthorize', title = mode === 'reauthorize' ? '确认重新授权并继续' : mode === 'approve' ? '批准原件清理' : mode === 'cancel' ? '确认停止剩余清理' : '确认重试此原件';
 const command = useCommand<RetirementPlan>(saved,[plan.id,plan.version,mode,item?.id,item?.version,me.authorization_version].join(':'),p => {
  checkedRetirementScope(p,plan);
  return p.snapshot_sha256 === plan.snapshot_sha256 && (item ? p.items.some(v => v.id === item.id && v.generation === item.generation + 1 && v.state === 'queued') : (mode === 'reauthorize' ? checkedRetirementRenewalResult(plan,p) : p.state === (mode === 'approve' ? 'approved' : 'cancelled')));
 });
 function submit() {
  try { if (!ack || !fresh) throw new Error('请核对范围并完成本次身份验证。'); const body = item ? { expected_version:item.version } : mode === 'reauthorize' ? retirementRenewal(plan,reason,ack) : retirementDecision(plan,reason,ack,mode as 'approve'|'cancel'); setError(undefined); void command.submit(item ? '/object-retirement-items/' + item.id + '/retry' : '/object-retirement-plans/' + plan.id + '/' + mode,body); } catch (e) { setError(asError(e)); }
 }
 const locked = command.busy || command.blocked;
 return <Section title={title}><Text className='cp-paragraph'>仅处理这份固定清单。批准后保留停用屏障；停止不能恢复已经删除的原件。</Text><Notice error={error ?? command.error} /><CommandNotice blocked={command.blocked} />{!item && <TextField name='retirement-decision-reason' label='原件操作依据' multiline value={reason} onChange={setReason} disabled={locked} />}<Check checked={ack} onChange={setAck} disabled={locked}>我已核对原件范围、摘要及不可逆影响</Check><MFAConfirmation disabled={locked} onFresh={setFresh} /><Action loading={command.busy} disabled={command.blocked || !ack || !fresh || !item && !reason.trim()} onClick={submit}>{title}</Action><Action secondary disabled={command.busy} onClick={close}>返回原件清单</Action></Section>;
}
function Receipts({plan,scope,item}:{plan:RetirementPlan;scope:LifecycleScope;item:RetirementItem}) {
 // The mount key pins the exact request basis. Do not relabel a late response
 // using props from a newer plan, item revision or generation.
 const [binding]=useState(()=>fileLifecycleReceiptBinding(plan,scope,item));
 const rows = useCollection<Schemas['CleanupReceipt']>(binding.path+'?limit=20');let receipts:readonly LifecycleBoundReceiptPage[]|undefined,invalid=false;
 try { if(!rows.loading&&!rows.error)receipts=[fileLifecycleReceiptPage(plan,scope,item,binding,{items:rows.items,next_cursor:rows.next})]; } catch { invalid=true; }
 return <Section title='原件逐次回执'>{(rows.error||invalid)&&<Text className='cp-notice'>当前回执未能按本清单读取；请刷新核对，不展示未验证结果。</Text>}{rows.loading&&<Busy />}<FileLifecycleReceiptEvidence plan={plan} scope={scope} item={item} receipts={receipts} coverage={lifecycleCoverage(!rows.loading,!!rows.next,!!rows.error||invalid)} />{rows.next && <Action secondary loading={rows.moreBusy} onClick={() => void rows.more()}>加载更多原件回执</Action>}</Section>;
}

function Authorizations({plan}:{plan:RetirementPlan}) {
 const [open,setOpen]=useState(false);
 const rows=useCollection<RetirementAuthorization>(open ? '/object-retirement-plans/'+plan.id+'/authorizations?limit=10' : null);
 let integrity:unknown;try{rows.items.forEach(v=>checkedRetirementAuthorization(v,plan));}catch(e){integrity=asError(e);}
 return <Section title='重新授权记录'><Action secondary onClick={()=>setOpen(!open)}>{open?'收起重新授权记录':'查阅重新授权记录'}</Action>{open && <><Notice error={rows.error??integrity}/>{rows.loading?<Busy/>:!rows.error&&!integrity&&rows.items.map(v=><Fact key={v.id} label={'第'+v.sequence+'次重新授权 · '+date(v.authorized_at)}><Text>{v.reason} · {v.items.length}项剩余原件 · {v.channel}</Text></Fact>)}{!rows.loading&&!rows.error&&!integrity&&!rows.items.length&&<Empty>保留初次批准，目前没有重新授权记录。</Empty>}{rows.next&&<Action secondary loading={rows.moreBusy} onClick={()=>void rows.more()}>加载更多重新授权记录</Action>}</>}</Section>;
}
