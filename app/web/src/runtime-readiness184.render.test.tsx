import { beforeEach, describe, expect, it, vi } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { isValidElement, type ReactElement, type ReactNode } from 'react';
import { ConversationMessages } from './ConversationMessages';
import { TelegramWriteGrant } from './TelegramWriteGrant';
import { RuntimeCapabilitySummary } from './RuntimeCapabilitySummary';
import { runtimeReadBasis } from '@copypaste/contracts/runtime-readiness';
import { runtimeOptionsFixture } from '../../packages/contracts/test/runtime-capabilities-cases';
import type { Me, Schemas } from './api';

// Only hooks/state are controlled: these tests invoke the real caller and retained closures, not source regexes.
const f = vi.hoisted(() => ({
  slots: [] as unknown[], slot: 0, sets: [] as unknown[], epoch: 0, cache: undefined as unknown,
  runtime: { data: undefined as unknown, error: null as unknown, isFetching: false, isPending: false, dataUpdatedAt: 1, refetch: vi.fn() },
  queries: [] as Record<string, unknown>[], mutations: [] as Record<string, any>[], api: vi.fn(),
  channels: [] as unknown[], bindings: [] as unknown[], accepted: vi.fn(), effects: [] as (() => void | (() => void))[],
}));
vi.mock('react', async original => ({ ...await original<typeof import('react')>(),
  useRef: (value: unknown) => { const i=f.slot++; if(!(i in f.slots))f.slots[i]={current:value}; return f.slots[i]; },
  useState: (value: unknown) => { const i=f.slot++; if(!(i in f.slots))f.slots[i]=typeof value==='function'?(value as ()=>unknown)():value; return [f.slots[i], (next: unknown) => {f.sets.push(next);f.slots[i]=typeof next==='function'?(next as (old:unknown)=>unknown)(f.slots[i]):next;}]; },
  useEffect: (callback: () => void | (() => void)) => { f.effects.push(callback); }, useCallback: (callback: unknown) => callback,
}));
vi.mock('react-router-dom', async original => ({ ...await original<typeof import('react-router-dom')>(), useSearchParams: () => [new URLSearchParams()] }));
vi.mock('@tanstack/react-query', async original => ({ ...await original<typeof import('@tanstack/react-query')>(),
  useQueryClient: () => f.cache,
  useQuery: (options: Record<string, any>) => {f.queries.push(options);return options.queryKey[0]==='conversation-runtime'?f.runtime:{data:options.queryKey[0]==='tg-write-bindings'?{bindings:f.bindings}:undefined,error:null,isPending:false};},
  useInfiniteQuery: (options: Record<string, any>) => ({data:{pages:[{items:options.queryKey[0]==='tg-write-channels'?f.channels:[],next_cursor:null}]},error:null,isPending:false,hasNextPage:false}),
  useMutation: (options: Record<string, any>) => {f.mutations.push(options);return {isPending:false,error:null,mutate:vi.fn()};},
}));
vi.mock('./api', async original => ({...await original<typeof import('./api')>(),api:f.api,getSessionEpoch:()=>f.epoch}));
vi.mock('@copypaste/contracts/telegram-grants', async original => ({...await original<typeof import('@copypaste/contracts/telegram-grants')>(),telegramGrantAccepted:f.accepted}));
vi.mock('./MFAConfirmation', () => ({MFAConfirmation:()=>null}));
vi.mock('./ConversationOrganization', () => ({ConversationOrganization:()=>null}));
vi.mock('./ConversationPlans', () => ({ConversationPlans:()=>null}));
vi.mock('./ConversationSources', () => ({ConversationSources:()=>null}));
vi.mock('./ConversationSubscriptionPortfolio', () => ({ConversationSubscriptionPortfolio:()=>null}));
vi.mock('./ConversationFixedDelivery', () => ({ConversationFixedDelivery:()=>null}));
vi.mock('./ConversationMutation', () => ({ConversationMutation:()=>null,MutationReceipt:()=>null}));
vi.mock('./ConversationFileUpdate', () => ({ConversationFileUpdate:()=>null,FileUpdateReceipt:()=>null}));
vi.mock('./ConversationFileCreate', () => ({ConversationFileCreate:()=>null}));
vi.mock('./ConversationFileRecovery', () => ({ConversationFileRecovery:()=>null}));
vi.mock('./ConversationBusinessDraft', () => ({ConversationBusinessDraft:()=>null,BusinessDraftReceipt:()=>null}));
vi.mock('./ConversationBusinessPreparation', () => ({ConversationBusinessRevision:()=>null,BusinessRevisionReceipt:()=>null}));
vi.mock('./ConversationOARequest', () => ({ConversationOARequest:()=>null,OARequestReceipt:()=>null}));
vi.mock('./ConversationPostWrite', () => ({ConversationPostWrite:()=>null,PostWriteReceipt:()=>null}));
vi.mock('./ConversationContractBody', () => ({ConversationContractBody:()=>null,ContractBodyReview:()=>null}));

const id=(n:number)=>'00000000-0000-4000-8000-'+String(n).padStart(12,'0');
const me:Me={user:{id:id(80),version:1,display_name:'Synthetic member',status:'active'},actions:['conversation.read','conversation.run'],authorization_version:7,session_expires_at:'2099-01-01T00:00:00Z',mfa_verified_at:null};
const c:Schemas['Conversation']={id:id(81),version:3,current_revision_id:id(82),context_security_version:2,state:'active',type:'private',project_id:null,title:'Synthetic conversation',classification:'internal',creator_id:me.user.id,created_at:'2026-01-01T00:00:00Z',updated_at:'2026-01-01T00:00:00Z',members:[{user_id:me.user.id,display_name:me.user.display_name,available:true,is_creator:true}],can_edit:true,can_manage_members:false};
const pendingKey=['secretary-intent',me.user.id,me.authorization_version,c.id,c.version];
function all(node:ReactNode):ReactElement<Record<string, any>>[]{return Array.isArray(node)?node.flatMap(all):isValidElement<Record<string, any>>(node)?[node,...all(node.props.children)]:[];}
function named(tree:ReactNode,name:string){return all(tree).find(node=>typeof node.type==='function'&&node.type.name===name)!;}
function render(conversation=c,identity=me){f.slot=0;f.queries=[];f.mutations=[];f.effects=[];const tree=ConversationMessages({conversation,me:identity});const html=renderToStaticMarkup(<QueryClientProvider client={f.cache as QueryClient}>{tree}</QueryClientProvider>);return {tree,html,send:f.mutations[0]};}
function options(skill='project-create'){const value=runtimeOptionsFixture();value.profiles[0].skill_id=skill;return value;}
function select(tree:ReactNode,profile=id(1)){all(tree).find(node=>node.type==='select')!.props.onChange({target:{value:profile}});}
beforeEach(()=>{f.slots=[];f.slot=0;f.sets=[];f.epoch=0;f.channels=[];f.bindings=[];f.effects=[];f.accepted.mockReset().mockReturnValue(true);f.cache=new QueryClient({defaultOptions:{queries:{retry:false}}});f.api.mockReset();f.runtime={data:options(),error:null,isFetching:false,isPending:false,dataUpdatedAt:1,refetch:vi.fn()};});

type GrantProps=Parameters<typeof TelegramWriteGrant>[0];
function grantView(props:GrantProps){f.slot=0;f.mutations=[];const tree=TelegramWriteGrant(props);return {tree,command:f.mutations[0]};}
function reviewedGrant(props:GrantProps){
  f.channels=[{id:id(94),version:2,state:'active',project_id:c.project_id,bot_id:id(95),allowed_skill_ids:['project-update'],label:'Synthetic group',chat_id:'-1001',topic_id:1}];
  f.bindings=[{id:id(96),version:3,state:'active',bot_id:id(95),telegram_user_id:'1'}];
  let view=grantView(props);all(view.tree).filter(node=>node.type==='select')[0].props.onChange({target:{value:id(94)}});
  view=grantView(props);all(view.tree).filter(node=>node.type==='select')[1].props.onChange({target:{value:id(96)}});
  all(view.tree).find(node=>node.type==='input'&&node.props.maxLength===200)!.props.onChange({target:{value:'Synthetic reviewed reason'}});
  all(view.tree).find(node=>node.type==='input'&&node.props.type==='checkbox')!.props.onChange({target:{checked:true}});
  named(view.tree,'MFAConfirmation').props.onFresh(true);return grantView(props);
}
const grantRun=():Schemas['RunCreate']=>({expected_version:c.version,context_security_version:c.context_security_version,profile_id:id(1),client_message_id:id(92),message:'synthetic A',context_refs:[],mutation:{tool:'update_task',arguments:{id:id(97),expected_version:1,reason:'Synthetic update',title:'A'}}});
function parentGrant(){f.runtime.data=options('project-update');let view=render();select(view.tree);view=render();named(view.tree,'ConversationMutation').props.onChange(grantRun().mutation);all(view.tree).find(node=>node.type==='textarea')!.props.onChange({target:{value:'synthetic A'}});return render();}

describe('184 real Web runtime consumers with controlled hooks and SSR (not browser acceptance)',()=>{
  it('uses the full public basis and keeps the read-only query prefix and lifecycle policy',()=>{
    render();expect(f.queries[0]).toMatchObject({queryKey:['conversation-runtime',runtimeReadBasis(me,c,0)],enabled:true,gcTime:0,retry:false,refetchInterval:5000,staleTime:0});
    render({...c,version:c.version+1});expect(f.queries[0].queryKey).toEqual(['conversation-runtime',runtimeReadBasis(me,{...c,version:4},0)]);
    render(c,{...me,session_expires_at:'not-a-session'});expect(f.queries[0].enabled).toBe(false);
  });
  it('shows only validated current options and never selects a profile on render',()=>{
    const {tree,html}=render();expect(html).toContain('value="'+id(1)+'"');expect(all(tree).find(node=>node.type==='select')!.props.value).toBe('');expect(named(tree,'ConversationPlans').props.onReference).toBeTypeOf('function');expect(f.api).not.toHaveBeenCalled();
  });
  it('hides all option/form/reference/TG consumers for fetching,error,malformed and unavailable reads',()=>{
    for(const patch of [{isFetching:true},{error:new Error('synthetic-private-error')},{data:{...options(),available:false}},{data:{available:false,reason:'RUNTIME_UNAVAILABLE',profiles:[]}},{data:{...options(),profiles:[{id:'malformed'}]}}]){
      f.runtime={...f.runtime,data:options(),error:null,isFetching:false,...patch};const{tree,html}=render();expect(html).not.toContain('<form');expect(html).not.toContain(id(1));expect(html).not.toContain('synthetic-private-error');expect(named(tree,'ConversationPlans').props.onReference).toBeUndefined();expect(named(tree,'ConversationOrganization').props.onReference).toBeUndefined();expect(named(tree,'TelegramWriteGrant')).toBeUndefined();
    }
  });
  it('rejects a retained send before canonicalization, pending creation or POST on new reads/epochs/bases',async()=>{
    let view=render();select(view.tree);view=render();const oldSend=view.send;
    for(const update of [()=>{f.runtime.isFetching=true;render();},()=>{f.runtime.isFetching=false;f.runtime.dataUpdatedAt++;render();},()=>{f.epoch++;},()=>{render({...c,context_security_version:3});}]){update();await expect(oldSend.mutationFn()).rejects.toThrow('请先重新核对');expect((f.cache as QueryClient).getQueryData(pendingKey)).toBeUndefined();}
    expect(f.api).not.toHaveBeenCalled();
  });
  it('a held plan callback cannot silently select a different profile or act after retry/basis change',()=>{
    const old=named(render().tree,'ConversationPlans').props.onReference;const input={id:id(90),project:{name:'Synthetic plan'}};
    f.runtime.data={...options(),profiles:[{...options().profiles[0],id:id(2)}]};f.runtime.dataUpdatedAt++;render();f.sets=[];old(input);expect(f.sets).toEqual([]);
    const next=render();named(next.tree,'RuntimeCapabilitySummary').props.onRetry();f.sets=[];named(next.tree,'ConversationPlans').props.onReference(input);expect(f.sets).toEqual([]);expect(f.runtime.refetch).toHaveBeenCalledOnce();
  });
  it('explicit fresh plan reference still pins its matching profile without posting',()=>{
    const view=render();named(view.tree,'ConversationPlans').props.onReference({id:id(90),project:{name:'Synthetic plan'}});const next=render();expect(all(next.tree).find(node=>node.type==='select')!.props.value).toBe(id(1));expect(f.api).not.toHaveBeenCalled();
  });
  it('preserves the exact held payload/key and independent read reconciliation while options are unknown',async()=>{
    const held={key:id(91),payload:{expected_version:c.version,context_security_version:c.context_security_version,profile_id:id(1),client_message_id:id(92),message:'original synthetic message',context_refs:[]}};
    (f.cache as QueryClient).setQueryData(pendingKey,held);const before=JSON.stringify(held);f.runtime.isFetching=true;const view=render();
    expect(view.html).toContain('重新读取消息核对结果');expect(view.html).toContain('实际消息记录');expect(view.html).not.toContain('<form');const resume=all(view.tree).find(node=>node.type==='button'&&node.props.children==='允许以原请求继续核对')!;expect(resume.props.disabled).toBe(true);f.sets=[];resume.props.onClick();expect(f.sets).toEqual([]);await expect(view.send.mutationFn()).rejects.toThrow('请先重新核对');
    expect(JSON.stringify((f.cache as QueryClient).getQueryData(pendingKey))).toBe(before);expect(f.api).not.toHaveBeenCalled();
  });
  it('TG child mutation itself refuses stale callbacks before its POST and ignores stale publication',async()=>{
    let current=false;const created=vi.fn();f.slot=0;f.mutations=[];TelegramWriteGrant({conversation:c,run:{expected_version:c.version,context_security_version:c.context_security_version,profile_id:id(1),client_message_id:id(92),message:'synthetic',context_refs:[]},disabled:false,isCurrent:()=>current,created});
    const command=f.mutations[0];await expect(command.mutationFn()).rejects.toThrow('请先重新核对');command.onSuccess({run_id:id(93)});expect(created).not.toHaveBeenCalled();expect(f.api).not.toHaveBeenCalled();current=true;
  });
  it('parent invalidates A on same-profile composer changes and retains only read-only original IDs without blocking B',()=>{
    let view=parentGrant();const old=named(view.tree,'TelegramWriteGrant').props;expect(old.isCurrent()).toBe(true);
    all(view.tree).find(node=>node.type==='textarea')!.props.onChange({target:{value:'synthetic B'}});view=render();
    expect(old.isCurrent()).toBe(false);f.sets=[];old.created(id(93));expect(f.sets).toEqual([]);
    old.onRecorded(id(93),old.run.client_message_id);expect(f.sets).toHaveLength(1);view=render();
    const input=all(view.tree).find(node=>node.type==='textarea')!;expect(input.props.value).toBe('synthetic B');expect(input.props.disabled).toBe(false);
    expect(named(view.tree,'TelegramWriteGrant').props.run.profile_id).toBe(old.run.profile_id);expect(view.html).toContain(old.run.client_message_id);expect(view.html).toContain(id(93));
    const progress=all(view.tree).find(node=>node.type==='button'&&node.props.children==='查看原TG请求进度')!;
    expect(all(all(view.tree).find(node=>node.type==='form')!).includes(progress)).toBe(false);f.sets=[];progress.props.onClick();expect(f.sets).toEqual([id(93)]);expect(f.api).not.toHaveBeenCalled();
  });
  it('parent generation also rejects retained callbacks after exact references or mutation changes, including A to B to A',()=>{
    let view=parentGrant();const old=named(view.tree,'TelegramWriteGrant').props;
    named(view.tree,'ConversationSources').props.onSelect({type:'task',id:id(98),version_id:null,resource_version:1,title:'Synthetic ref'});view=render();expect(old.isCurrent()).toBe(false);
    const refGrant=named(view.tree,'TelegramWriteGrant').props;named(view.tree,'ConversationMutation').props.onChange({...grantRun().mutation!,arguments:{...grantRun().mutation!.arguments,title:'B'}});view=render();expect(refGrant.isCurrent()).toBe(false);
    const mutationGrant=named(view.tree,'TelegramWriteGrant').props;named(view.tree,'ConversationMutation').props.onChange(grantRun().mutation);render();expect(mutationGrant.isCurrent()).toBe(false);expect(refGrant.isCurrent()).toBe(false);
    f.sets=[];old.created(id(93));refGrant.created(id(93));mutationGrant.created(id(93));expect(f.sets).toEqual([]);expect(f.api).not.toHaveBeenCalled();
  });
  it('original parent receipt callback survives child removal for unknown runtime, but not basis/epoch/unmount changes',()=>{
    const old=named(parentGrant().tree,'TelegramWriteGrant').props;f.runtime.isFetching=true;let view=render();expect(named(view.tree,'TelegramWriteGrant')).toBeUndefined();expect(old.isCurrent()).toBe(false);
    old.onRecorded(id(93),old.run.client_message_id);view=render();expect(view.html).toContain('查看原TG请求进度');expect(view.html).toContain(old.run.client_message_id);expect(view.html).not.toContain('<form');
    f.epoch++;f.sets=[];old.onRecorded(id(99),old.run.client_message_id);expect(f.sets).toEqual([]);expect(render().html).not.toContain('查看原TG请求进度');
    f.epoch=0;render(c,{...me,authorization_version:8});f.sets=[];old.onRecorded(id(99),old.run.client_message_id);expect(f.sets).toEqual([]);
    f.runtime.isFetching=false;const next=render();const current=named(next.tree,'TelegramWriteGrant').props;const cleanups=f.effects.map(effect=>effect()).filter((value):value is ()=>void=>typeof value==='function');cleanups.forEach(cleanup=>cleanup());
    f.sets=[];current.onRecorded(id(99),current.run.client_message_id);expect(f.sets).toEqual([]);expect(f.api).not.toHaveBeenCalled();
  });
  it('child deferred A acceptance records original IDs but never creates B, replaces its attempt, or posts a stale invocation',async()=>{
    let resolve!:(value:Schemas['TelegramWriteGrant'])=>void;f.api.mockImplementationOnce(()=>new Promise<Schemas['TelegramWriteGrant']>(done=>{resolve=done;}));
    const created=vi.fn(),onRecorded=vi.fn(),run=grantRun(),props={conversation:c,run,disabled:false,isCurrent:()=>true,created,onRecorded};
    const a=reviewedGrant(props),flight=a.command.mutationFn();expect(f.api).toHaveBeenCalledOnce();const posted=f.api.mock.calls[0][1];const original=JSON.stringify(posted.body);
    const b=grantView({...props,run:{...run,message:'synthetic B',mutation:{...run.mutation!,arguments:{...run.mutation!.arguments,title:'B'}}}});
    await expect(b.command.mutationFn()).rejects.toThrow('前次预授权结果尚未核对');await expect(a.command.mutationFn()).rejects.toThrow('请先重新核对');expect(f.api).toHaveBeenCalledOnce();expect(JSON.stringify(posted.body)).toBe(original);
    const receipt={run_id:id(93)} as Schemas['TelegramWriteGrant'];resolve(receipt);const accepted=await flight;expect(f.accepted).toHaveBeenCalledWith(receipt,c.id,posted.body);expect(onRecorded).toHaveBeenCalledWith(id(93),run.client_message_id);b.command.onSuccess(accepted);expect(created).not.toHaveBeenCalled();
    const view=grantView({...props,run:{...run,message:'synthetic B'}}),html=renderToStaticMarkup(view.tree);expect(html).toContain('原请求回执，仅供核对，未关联当前输入');expect(html).toContain(run.client_message_id);expect(html).toContain(id(93));expect(html).not.toContain('cp-grant-trigger');expect(f.api).toHaveBeenCalledOnce();
  });
  it('unknown child failures preserve the original body/key for explicit exact retry; changed full input is refused',async()=>{
    const props={conversation:c,run:grantRun(),disabled:false,created:vi.fn()},view=reviewedGrant(props);f.api.mockRejectedValueOnce(new Error('synthetic unknown'));
    await expect(view.command.mutationFn()).rejects.toThrow('synthetic unknown');const first=f.api.mock.calls[0][1];
    all(view.tree).find(node=>node.type==='input'&&node.props.maxLength===200)!.props.onChange({target:{value:'different reason'}});
    let next=grantView(props);await expect(next.command.mutationFn()).rejects.toThrow('请核对准确群');
    all(next.tree).find(node=>node.type==='input'&&node.props.type==='checkbox')!.props.onChange({target:{checked:true}});next=grantView(props);await expect(next.command.mutationFn()).rejects.toThrow('前次预授权结果尚未核对');expect(f.api).toHaveBeenCalledOnce();
    all(next.tree).find(node=>node.type==='input'&&node.props.maxLength===200)!.props.onChange({target:{value:'Synthetic reviewed reason'}});all(next.tree).find(node=>node.type==='input'&&node.props.type==='checkbox')!.props.onChange({target:{checked:true}});next=grantView(props);
    const receipt={run_id:id(93)} as Schemas['TelegramWriteGrant'];f.api.mockResolvedValueOnce(receipt);const result=await next.command.mutationFn();expect(f.api.mock.calls[1][1].body).toBe(first.body);expect(f.api.mock.calls[1][1].key).toBe(first.key);next.command.onSuccess(result);expect(props.created).toHaveBeenCalledWith(id(93));
  });
  it('summary renders fixed guidance and a disabled read retry without private reason/health inference',()=>{
    const html=renderToStaticMarkup(<RuntimeCapabilitySummary value={{available:false,reason:'private-token-do-not-echo',profiles:[]}} loading onRetry={()=>{}}/>);expect(html).toContain('重新核对当前配置');expect(html).toContain('disabled=""');expect(html).toContain('未知');expect(html).not.toContain('private-token-do-not-echo');
  });
});
