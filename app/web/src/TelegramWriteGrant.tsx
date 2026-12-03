import { grantTime } from './telegram-grant-time';
import { telegramGrantAccepted, grantStateLabels, grantToolLabels } from '@copypaste/contracts/telegram-grants';
import { useRef, useState } from 'react';
import { useInfiniteQuery,useMutation,useQuery } from '@tanstack/react-query';
import { api,type Page,type Schemas } from './api';
import { ErrorNotice,Field } from './components';
import { MFAConfirmation } from './MFAConfirmation';
import { useCommandKey } from './BusinessSelectors';
export function TelegramWriteGrant({conversation,run,disabled,created,isCurrent,onRecorded}:{conversation:Schemas['Conversation'];run:Schemas['RunCreate'];disabled:boolean;created(id:string):void;isCurrent?():boolean;onRecorded?(id:string,messageID:string):void}){
 const [channel,setChannel]=useState<Schemas['TelegramChannel']>(),[binding,setBinding]=useState(''),[reason,setReason]=useState(''),[reviewed,setReviewed]=useState(false),[fresh,setFresh]=useState(false),[receipt,setReceipt]=useState<{id:string;messageID:string}>();
 const signature=JSON.stringify(run), latest=useRef({signature,disabled,isCurrent});
 latest.current={signature,disabled,isCurrent};
 const attemptRef=useRef<{body:Schemas['TelegramWriteGrantInput'];key:string;signature:string;inputSignature:string;conversationID:string;isCurrent?:()=>boolean;onRecorded?:typeof onRecorded;accepted?:Schemas['TelegramWriteGrant']}>();
 const channels=useInfiniteQuery({queryKey:['tg-write-channels',conversation.id],initialPageParam:'',queryFn:({pageParam,signal})=>api<Page<Schemas['TelegramChannel']>>('/telegram/channels?limit=20'+(pageParam?'&cursor='+encodeURIComponent(pageParam):''),{signal}),getNextPageParam:p=>p.next_cursor??undefined,gcTime:0,retry:false});
 const status=useQuery({queryKey:['tg-write-bindings'],queryFn:({signal})=>api<Schemas['TelegramStatus']>('/me/telegram',{signal}),gcTime:0});
 const key=useCommandKey();
 const command=useMutation({mutationFn:async()=>{
  if(latest.current.signature!==signature||latest.current.disabled||isCurrent?.()===false)throw new Error('请先重新核对当前会话配置，并保留原请求。');
  if(!channel||!binding||!reviewed||!fresh||!reason.trim())throw new Error('请核对准确群、本人绑定、固定指令、原因及近期身份。');
  const body:Schemas['TelegramWriteGrantInput']={channel_id:channel.id,channel_version:channel.version,binding_id:binding,binding_version:status.data?.bindings.find(b=>b.id===binding)?.version??0,reason,run};
  const inputSignature=JSON.stringify({conversationID:conversation.id,body});
  if(attemptRef.current&&attemptRef.current.inputSignature!==inputSignature)throw new Error('前次预授权结果尚未核对，只能明确重试原请求，不能更换固定内容。');
  if(!attemptRef.current)attemptRef.current={body:JSON.parse(JSON.stringify(body)) as Schemas['TelegramWriteGrantInput'],key:key(body),signature,inputSignature,conversationID:conversation.id,isCurrent,onRecorded};
  const attempt=attemptRef.current;
  if(attempt.isCurrent?.()===false)throw new Error('请先重新核对当前会话配置，并保留原请求。');
  const value=await api<Schemas['TelegramWriteGrant']>('/conversations/'+attempt.conversationID+'/telegram-write-grants',{method:'POST',body:attempt.body,key:attempt.key});
  if(!telegramGrantAccepted(value,attempt.conversationID,attempt.body))throw new Error('预授权回执与核对内容不一致，请重新查阅实际任务。');
  attempt.accepted=value;
  // Preserve the validated original IDs even if the child unmounts before mutation callbacks.
  attempt.onRecorded?.(value.run_id,attempt.body.run.client_message_id);
  return value;
 },onSuccess:v=>{
  const attempt=attemptRef.current;
  if(!attempt||attempt.accepted!==v)return;
  setReceipt({id:v.run_id,messageID:attempt.body.run.client_message_id});
  if(latest.current.signature===attempt.signature&&!latest.current.disabled&&attempt.isCurrent?.()!==false)created(v.run_id);
 },retry:false});
 const activeReceipt=receipt&&attemptRef.current?.accepted&&latest.current.signature===attemptRef.current.signature&&!disabled&&attemptRef.current.isCurrent?.()!==false?attemptRef.current.accepted:undefined;
 const available=channels.data?.pages.flatMap(p=>p.items).filter(ch=>ch.state==='active'&&ch.project_id===conversation.project_id&&ch.allowed_skill_ids.includes('project-update'))??[];
 return <section className="panel"><h2>一次性TG固定项目预授权</h2><p>支持上方已核对的一项准确项目变更。预授权不启动执行；本人必须在所选原群发送固定触发指令。其他写任务继续通过人工衔接。</p><ErrorNotice error={command.error??channels.error??status.error}/>{receipt?<><p>原请求ID：<code>{receipt.messageID}</code> · 原任务ID：<code>{receipt.id}</code></p>{activeReceipt?<><p>{grantStateLabels[activeReceipt.state]} · 有效至 {grantTime(activeReceipt.expires_at)}</p><code className="cp-grant-trigger">{activeReceipt.trigger}</code><p>执行结果留在本人会话，群内公开结果仍需独立审核。</p></>:<p>原请求回执，仅供核对，未关联当前输入。请查阅原任务核对实际结果；不会自动重试或为当前输入建立新请求。</p>}</>:<fieldset disabled={disabled||command.isPending}><Field label="准确原群与主题"><select value={channel?.id??''} onChange={e=>{setChannel(available.find(ch=>ch.id===e.target.value));setBinding('');setReviewed(false);}}><option value="">请选择</option>{available.map(ch=><option value={ch.id} key={ch.id}>{ch.label} · {ch.chat_id} / {ch.topic_id} · v{ch.version}</option>)}</select></Field>{channels.hasNextPage&&<button type="button" className="text-button" disabled={channels.isFetchingNextPage} onClick={()=>void channels.fetchNextPage()}>继续读取群配置</button>}<Field label="本人当前TG绑定"><select value={binding} onChange={e=>{setBinding(e.target.value);setReviewed(false);}}><option value="">请选择</option>{status.data?.bindings.filter(b=>b.state==='active'&&b.bot_id===channel?.bot_id).map(b=><option value={b.id} key={b.id}>{b.telegram_user_id} · v{b.version}</option>)}</select></Field><Field label="预授权原因"><input value={reason} maxLength={200} onChange={e=>{setReason(e.target.value);setReviewed(false);}}/></Field><p>{run.mutation&&grantToolLabels[run.mutation.tool as keyof typeof grantToolLabels]}</p><pre className="prose-text">{JSON.stringify(run.mutation,null,2)}</pre><label className="check-field"><input type="checkbox" checked={reviewed} onChange={e=>setReviewed(e.target.checked)}/>已核对群、主题、本人绑定和上述完整指令，仅授权本次固定更新。</label><MFAConfirmation onFresh={setFresh}/><button type="button" className="button secondary" disabled={!fresh||!reviewed||!channel||!binding||!reason.trim()||!!channels.error||!!status.error} onClick={()=>command.mutate()}>建立一次性固定预授权</button></fieldset>}</section>;
}
export function TelegramGrantReceipt({run}:{run:Schemas['Run']}){
 const id=run.telegram_write_grant_id;
 const q=useQuery({queryKey:['tg-write-grant',id,run.version],queryFn:({signal})=>api<Schemas['TelegramWriteGrant']>('/telegram-write-grants/'+id,{signal}),enabled:!!id,gcTime:0,retry:false});
 return id?<div><ErrorNotice error={q.error}/>{!q.error&&q.data&&q.data.run_id===run.id&&<><p>一次性TG预授权 · {grantStateLabels[q.data.state]} · 到期 {grantTime(q.data.expires_at)}</p>{q.data.state==='pending_trigger'&&<code className="cp-grant-trigger">{q.data.trigger}</code>}<p>查阅不触发执行；取消可使用下方任务取消入口。</p></>}</div>:null;
}
