import { telegramGrantAccepted, grantStateLabels, grantToolLabels } from '@copypaste/contracts/telegram-grants';
import { Text,View } from '@tarojs/components';
import { useRef, useState } from 'react';
import { useCollection,useRecord } from '../../platform/collection';
import { useCommand,MFAConfirmation,CommandNotice } from '../../platform/command';
import type { Schemas } from '../../platform/session';
import { Action,Check,Fact,Notice,Section,date } from '../../ui';
import { SelectField,TextField } from '../business/controls';
export function TelegramWriteGrant({conversation,run,disabled,created,isCurrent,onRecorded}:{conversation:Schemas['Conversation'];run:Schemas['RunCreate'];disabled:boolean;created(id:string):void;isCurrent?():boolean;onRecorded?(id:string,messageID:string):void}){
 const channels=useCollection<Schemas['TelegramChannel']>('/telegram/channels?limit=20'),status=useRecord<Schemas['TelegramStatus']>('/me/telegram');
 const[channelID,setChannel]=useState(''),[binding,setBinding]=useState(''),[reason,setReason]=useState(''),[fresh,setFresh]=useState(false),[reviewed,setReviewed]=useState(false),[receipt,setReceipt]=useState<Schemas['TelegramWriteGrant']>();
 const signature=JSON.stringify(run),channel=channels.items.find(ch=>ch.id===channelID),bindingVersion=status.value?.bindings.find(b=>b.id===binding)?.version??0;
 const controls=JSON.stringify([channelID,channel?.version,binding,bindingVersion,reason,fresh,reviewed,!!channels.error,!!status.error]);
 const latest=useRef({signature,controls,isCurrent,disabled,busy:false,blocked:false});
 const flightRef=useRef<{body:Schemas['TelegramWriteGrantInput'];signature:string;conversationID:string;isCurrent?:()=>boolean;created(id:string):void;onRecorded?(id:string,messageID:string):void}>();
 const command=useCommand<Schemas['TelegramWriteGrant']>(v=>{
  const flight=flightRef.current;if(!flight||!telegramGrantAccepted(v,flight.conversationID,flight.body))return;
  setReceipt(v);flight.onRecorded?.(v.run_id,flight.body.run.client_message_id);
  if(latest.current.signature===flight.signature&&!latest.current.disabled&&flight.isCurrent?.()!==false&&latest.current.isCurrent?.()!==false)flight.created(v.run_id);
 },'tg-fixed-grant:'+conversation.id+':'+run.client_message_id,v=>{const flight=flightRef.current;return !!flight&&telegramGrantAccepted(v,flight.conversationID,flight.body);});
 latest.current={signature,controls,isCurrent,disabled,busy:command.busy,blocked:command.blocked};
 const flight=flightRef.current,body=channel?{channel_id:channel.id,channel_version:channel.version,binding_id:binding,binding_version:bindingVersion,reason,run}:undefined;
 const differentFlight=!!flight&&JSON.stringify(body)!==JSON.stringify(flight.body);
 const currentReceipt=!!flight&&signature===flight.signature&&flight.isCurrent?.()!==false&&isCurrent?.()!==false;
 function submit(){
  if(disabled||latest.current.disabled||latest.current.signature!==signature||latest.current.controls!==controls||latest.current.busy||latest.current.blocked||command.busy||command.blocked||isCurrent?.()===false||latest.current.isCurrent?.()===false||!body||!binding||!reason.trim()||!fresh||!reviewed||channels.error||status.error||differentFlight)return;
  const captured=flightRef.current??{body:JSON.parse(JSON.stringify(body)) as Schemas['TelegramWriteGrantInput'],signature,conversationID:conversation.id,isCurrent,created,onRecorded};
  flightRef.current=captured;void command.submit('/conversations/'+conversation.id+'/telegram-write-grants',captured.body);
 }
 return <Section title="一次性TG固定项目预授权"><View className="cp-pad"><Text>支持已核对的一项准确项目变更。建立后不启动执行；本人须在所选原群发送固定指令。结果不自动公开到群。</Text><Notice error={command.error??channels.error??status.error}/><CommandNotice blocked={command.blocked}/>{receipt?<><Text>原TG请求 · 任务 {receipt.run_id} · client_message_id {receipt.client_message_id}</Text><Text>{grantStateLabels[receipt.state]} · 到期 {date(receipt.expires_at)}</Text>{currentReceipt?<Text className="cp-grant-trigger" selectable>{receipt.trigger}</Text>:<Text>仅保留原请求回执供查阅，不关联或触发当前输入。</Text>}</>:<>{flight&&(differentFlight||command.blocked)&&<Text>原TG请求结果尚待核对（只读） · client_message_id {flight.body.run.client_message_id}；不会更改原请求或按新输入重发。</Text>}<SelectField label="原群与主题" value={channelID} options={[[ '', '请选择' ],...channels.items.filter(ch=>ch.state==='active'&&ch.project_id===conversation.project_id&&ch.allowed_skill_ids.includes('project-update')).map(ch=>[ch.id,ch.label+' · '+ch.chat_id+'/'+ch.topic_id+' · v'+ch.version] as const)]} onChange={v=>{setChannel(v);setBinding('');setReviewed(false);}} disabled={disabled||command.busy||differentFlight}/>{channels.next&&<Action secondary loading={channels.moreBusy} onClick={()=>void channels.more()}>继续读取群配置</Action>}<SelectField label="本人当前TG绑定" value={binding} options={[[ '', '请选择' ],...(status.value?.bindings.filter(b=>b.state==='active'&&b.bot_id===channel?.bot_id).map(b=>[b.id,b.telegram_user_id+' · v'+b.version] as const)??[])]} onChange={v=>{setBinding(v);setReviewed(false);}} disabled={disabled||command.busy||differentFlight}/><TextField name="tg-write-reason" label="预授权原因" value={reason} max={200} onChange={v=>{setReason(v);setReviewed(false);}} disabled={disabled||command.busy||differentFlight}/><Text>{run.mutation&&grantToolLabels[run.mutation.tool as keyof typeof grantToolLabels]}</Text><Fact label="完整固定指令"><Text selectable>{JSON.stringify(run.mutation,null,2)}</Text></Fact><Check checked={reviewed} onChange={setReviewed} disabled={disabled||command.busy||differentFlight}>已核对原群、主题、本人绑定与完整指令，仅授权本次更新。</Check><MFAConfirmation onFresh={setFresh} disabled={disabled||command.busy||differentFlight}/><Action disabled={disabled||command.blocked||differentFlight||!channel||!binding||!reason.trim()||!fresh||!reviewed||!!channels.error||!!status.error} loading={command.busy} onClick={submit}>建立一次性固定预授权</Action></>}</View></Section>;
}
export function TelegramGrantReceipt({run}:{run:Schemas['Run']}){
 const q=useRecord<Schemas['TelegramWriteGrant']>(run.telegram_write_grant_id?'/telegram-write-grants/'+run.telegram_write_grant_id:null);
 return run.telegram_write_grant_id?<View><Notice error={q.error}/>{!q.error&&q.value&&q.value.run_id===run.id&&<><Text>一次性TG预授权 · {grantStateLabels[q.value.state]} · 到期 {date(q.value.expires_at)}</Text>{q.value.state==='pending_trigger'&&<Text className="cp-grant-trigger" selectable>{q.value.trigger}</Text>}<Text>取消请使用任务取消入口；查阅不触发执行。</Text></>}</View>:null;
}
