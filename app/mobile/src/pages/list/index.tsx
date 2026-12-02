import Taro, { usePageScroll, useRouter } from '@tarojs/taro';
import { businessFilters, businessSelection, checkedBusinessContext, projectBusinessActions, projectBusinessHome, projectBusinessKinds, projectBusinessURL, type ProjectBusinessContext, type ProjectBusinessKind } from '@copypaste/contracts/project-business';
import { LIST_RETURN_MAX_DEPTH, listStates, listState } from '@copypaste/contracts/list-navigation';
import { Text, View } from '@tarojs/components';
import { Input, Picker } from '../../platform/components';
import { useEffect, useRef, useState } from 'react';
import { client } from '../../platform/taro';
import { MobileError, type Scope, type Page as ResultPage, type Schemas } from '../../platform/session';
import { go, identifier, navigate, usePage } from '../../platform/page';
import { boundedScroll, finiteListKind, LIST_READ_ERROR, listOwner, listReturns, listURL, mobileListState, rereadList } from '../../platform/list-return';
import { NAVIGATION_ERROR } from '../../platform/navigation';
import type { PageScrollSource } from '../../platform/native-scroll';
import { Action, Busy, Empty, Field, Notice, Page, Row } from '../../ui';
import { ProjectTaskList } from '../project/task-forms';
import { KnowledgeList } from '../knowledge';

type Item = Schemas['Project'] | Schemas['Task'] | Schemas['Folder'] | Schemas['File'] | Schemas['Post'] | Schemas['Request'] | Schemas['ApprovalTask'] | Schemas['Conversation'] | Schemas['Contract'] | Schemas['Spend'] | Schemas['Cost'] | Schemas['Payment'] | Schemas['Subscription'];
const lists = { projects: ['项目', '/projects', 'project'], tasks: ['项目任务', '', 'task'], folders: ['文件目录', '/folders', 'folder'], files: ['文件', '/files', 'file'], posts: ['知识与记录', '/posts', 'post'], requests: ['业务申请', '/requests', 'request'], approvals: ['待我审批', '/approval-tasks', 'request'], conversations: ['公司秘书', '/conversations', 'conversation'], contracts: ['合同', '/contracts', 'contract'], purchases: ['采购', '/purchases', 'purchase'], claims: ['报销', '/claims', 'claim'], costs: ['实际费用', '/costs', 'cost'], payments: ['收付款', '/payments', 'payment'], subscriptions: ['订阅', '/subscriptions', 'subscription'] } as const;
const stateNames: Record<string, string> = { '': '全部状态', draft: '草稿', active: '进行中', on_hold: '暂缓', closing: '结项中', archived: '已归档', cancelled: '已取消', in_review: '审核中', approved: '已批准', returned: '已退回', rejected: '已拒绝', withdrawn: '已撤回' };
type Kind = keyof typeof lists;
export default function ListPage() {
  const params = useRouter().params;
  return params.kind === 'tasks' ? <ProjectTaskList projectID={params.project_id} /> : params.kind === 'posts' ? <KnowledgeList projectID={params.project_id} /> : <RegularListPage key={[params.kind, params.project_id, params.folder_id, params.company_only].join(':')} />;
}
function RegularListPage() {
  const router = useRouter(), params = router.params, kind = params.kind as Kind, entry = Object.prototype.hasOwnProperty.call(lists, kind) ? lists[kind] : undefined;
  const finite = finiteListKind(kind), state = finite ? mobileListState(finite, params, router.path) : '';
  const [search, setSearch] = useState(''), query = useRef('');
  const [extra, setExtra] = useState<Item[]>([]), [cursor, setCursor] = useState<string | null>(), [moreBusy, setMoreBusy] = useState(false);
  const loadedDepth = useRef(1), scrollTop = useRef(0), boundOwner = useRef<string>(), moreFlight = useRef<Scope>();
  const [restore, setRestore] = useState<{ sequence: number; top: number }>(), restoreSequence = useRef(0);
  const [filterBusy, setFilterBusy] = useState(false), [filterError, setFilterError] = useState<unknown>(), filterFlight = useRef(false);
  const businessKind = projectBusinessKinds.includes(kind as ProjectBusinessKind) ? kind as ProjectBusinessKind : undefined;
  function path(next?: string, text = query.current, selected = state) {
    if (!entry) throw new MobileError('INVALID_RESOURCE', '列表地址无效，请返回工作台。');
    const project = params.project_id ? identifier(params.project_id) : null, folder = params.folder_id ? identifier(params.folder_id) : null;
    if (kind === 'tasks' && !project) throw new MobileError('INVALID_RESOURCE', '请先选择项目。');
    const filters = businessKind ? new URLSearchParams(businessFilters(businessSelection(params.project_id, params.company_only), businessKind)).toString() : project && kind !== 'tasks' ? 'project_id=' + project : '';
    return (kind === 'tasks' ? '/projects/' + project + '/tasks' : entry[1]) + '?limit=20' + (finite && selected ? '&state=' + selected : '') + (text ? '&q=' + encodeURIComponent(text) : '') + (next ? '&cursor=' + encodeURIComponent(next) : '') + (filters ? '&' + filters : '') + (folder && kind === 'folders' ? '&parent_id=' + folder : folder && kind === 'files' ? '&folder_id=' + folder : '');
  }
  const page = usePage(async (scope, me) => {
    const owner = listOwner(client.epoch, me), requestedQuery = query.current, selected = state;
    boundOwner.current = owner;
    let context: ProjectBusinessContext | undefined;
    if (businessKind) { const selection = businessSelection(params.project_id, params.company_only); if (selection.projectID) context = checkedBusinessContext(await client.request<ProjectBusinessContext>('/projects/' + selection.projectID + '/business-context', { scope }), selection.projectID); }
    if (finite) {
      if (!owner) throw new MobileError('INVALID_RESPONSE', LIST_READ_ERROR);
      if (requestedQuery) listReturns.forget(finite, owner);
      const fresh = await rereadList<Item>({ kind: finite, state: selected, owner, memory: listReturns, closed: () => scope.closed, read: next => client.request<ResultPage<Item>>(path(next, requestedQuery, selected), { scope }) });
      return { ...fresh, context, owner, state: selected };
    }
    const list = await client.request<ResultPage<Item>>(path(undefined, requestedQuery, selected), { scope });
    return { list, context, owner, state: selected, depth: 1, scroll: 0 };
  }, { onClear(reason) {
    const owner = boundOwner.current;
    setExtra([]); setCursor(undefined); setMoreBusy(false); moreFlight.current = undefined; loadedDepth.current = 1; scrollTop.current = 0; setRestore(undefined);
    setFilterError(undefined); setFilterBusy(false); filterFlight.current = false; boundOwner.current = undefined;
    if (reason === 'hide' || reason === 'session' || reason === 'unmount') { query.current = ''; setSearch(''); }
    if (finite && reason === 'error') listReturns.forget(finite, owner);
  } });
  const previousState = useRef(state);
  useEffect(() => {
    if (previousState.current === state) return;
    previousState.current = state; query.current = ''; setSearch(''); if (finite) listReturns.forget(finite);
    void page.reload();
  }, [state, finite, page.reload]);
  const current = page.result?.value, live = () => !!page.scope && !page.scope.closed && !page.loading && !page.error && !!current && current.state === state && listReturns.current(current.owner);
  useEffect(() => {
    if (!current || !page.scope || page.scope.closed || !listReturns.current(current.owner)) return;
    loadedDepth.current = current.depth; scrollTop.current = boundedScroll(current.scroll);
    if (finite) { listReturns.save(current.owner, { kind: finite, state: current.state, depth: current.depth, scroll: scrollTop.current }); setRestore({ sequence: ++restoreSequence.current, top: scrollTop.current }); }
  }, [page.result]);
  const scroll: PageScrollSource = {
    restore,
    canRestore: live,
    onScroll(top) {
      if (!finite || !live()) return;
      scrollTop.current = boundedScroll(top); listReturns.save(current!.owner, { kind: finite, state, depth: Math.min(loadedDepth.current, LIST_RETURN_MAX_DEPTH), scroll: loadedDepth.current > LIST_RETURN_MAX_DEPTH ? 0 : scrollTop.current });
    },
    onRestored(sequence) { setRestore(old => old?.sequence === sequence ? undefined : old); },
  };
  usePageScroll(event => scroll.onScroll(event.scrollTop));
  useEffect(() => {
    if (process.env.TARO_ENV === 'rn' || !restore || !live()) return;
    let cancelled = false;
    const scope = page.scope!, owner = current!.owner;
    void Promise.resolve().then(async () => {
      await new Promise<void>(resolve => Taro.nextTick(resolve));
      if (cancelled || scope.closed || !listReturns.current(owner)) return;
      await Taro.pageScrollTo({ scrollTop: restore.top, duration: 0 });
      if (!cancelled && !scope.closed && listReturns.current(owner)) scroll.onRestored(restore.sequence);
    }).catch(() => { if (!cancelled && !scope.closed && listReturns.current(owner)) page.fail(new MobileError('SCROLL_RESTORE_FAILED', '暂时无法恢复列表位置，请刷新后重试。')); });
    return () => { cancelled = true; };
  }, [restore?.sequence, page.result]);
  const first = !page.error && current?.state === state ? current.list : undefined, items = first ? [...first.items, ...extra] : [], next = cursor === undefined ? first?.next_cursor : cursor;
  const context = !page.error ? current?.context : undefined;
  const canCreate = businessKind && page.result && !page.error && (params.project_id !== undefined ? context?.capabilities.find(cap => cap.kind === businessKind)?.can_create : page.result.me.actions.includes(projectBusinessActions[businessKind]));
  function create() {
    if (!businessKind || !canCreate) return;
    if (context) return navigate(() => projectBusinessURL(businessKind, context.project.id, 'mobile', true));
    if (businessKind === 'subscriptions' || businessKind === 'costs' || businessKind === 'payments') return navigate('/pages/finance/index?kind=' + ({ subscriptions: 'subscription', costs: 'cost', payments: 'payment' }[businessKind]) + '&action=create');
    return go(entry![2]);
  }
  async function more() {
    const scope = page.scope, owner = current?.owner;
    if (!next || !scope || scope.closed || moreFlight.current === scope || !listReturns.current(owner)) return;
    moreFlight.current = scope; setMoreBusy(true);
    try {
      const value = await client.request<ResultPage<Item>>(path(next), { scope });
      if (!scope.closed && listReturns.current(owner)) {
        setExtra(old => [...old, ...value.items]); setCursor(value.next_cursor); loadedDepth.current++;
        if (finite) listReturns.save(owner, { kind: finite, state, depth: Math.min(loadedDepth.current, LIST_RETURN_MAX_DEPTH), scroll: loadedDepth.current > LIST_RETURN_MAX_DEPTH ? 0 : scrollTop.current });
      }
    } catch { if (!scope.closed && listReturns.current(owner)) page.fail(new MobileError('LIST_READ_FAILED', LIST_READ_ERROR)); }
    finally { if (moreFlight.current === scope) { moreFlight.current = undefined; if (!scope.closed) setMoreBusy(false); } }
  }
  async function open(item: Item) {
    if (!entry || !live()) return;
    const owner = current!.owner;
    if (finite) { listReturns.save(owner, { kind: finite, state, depth: Math.min(loadedDepth.current, LIST_RETURN_MAX_DEPTH), scroll: loadedDepth.current > LIST_RETURN_MAX_DEPTH ? 0 : boundedScroll(scrollTop.current) }); listReturns.arm(finite, owner); }
    const outcome = await go(entry[2], 'request_title' in item ? item.request_id : item.id);
    if (!outcome.ok && finite) listReturns.forget(finite, owner);
    return outcome;
  }
  async function filter(value: unknown) {
    const scope = page.scope;
    if (!finite || filterFlight.current || !scope || scope.closed) return;
    const selected = listState(finite, value); if (selected === state) return;
    filterFlight.current = true; setFilterBusy(true); setFilterError(undefined);
    const outcome = await navigate(() => { listReturns.forget(finite); return listURL(finite, selected); }, 'redirectTo');
    if (!scope.closed) { filterFlight.current = false; setFilterBusy(false); if (!outcome.ok) setFilterError(new MobileError('NAVIGATION_FAILED', NAVIGATION_ERROR)); }
  }
  async function refresh() { query.current = search.trim(); if (finite) listReturns.forget(finite); await page.reload(); }
  return <Page title={entry?.[0] ?? '资料列表'} home scroll={finite ? scroll : undefined}>
    {finite && <Field label='资料状态'><Picker ariaLabel='资料状态' mode='selector' disabled={page.loading || filterBusy} range={listStates[finite].map(value => stateNames[value])} value={(listStates[finite] as readonly string[]).indexOf(state)} onChange={event => { void filter(listStates[finite][Number(event.detail.value)]); }}><View className='cp-input'><Text>{stateNames[state]}</Text></View></Picker></Field>}
    <Field label='查找资料'><Input ariaLabel='查找资料' className='cp-input' value={search} maxlength={200} placeholder='按标题或名称查找' placeholderClass='cp-placeholder' onInput={event => setSearch(event.detail.value)} onConfirm={() => { void refresh(); }} /><Action secondary loading={page.loading} onClick={refresh}>查找 / 刷新</Action></Field>
    <Notice error={page.error ?? filterError} />
    {context && <View className='cp-notice'><Text className='cp-row-title'>{context.project.name}</Text><Text>当前列表与新建草稿保留此项目；金额汇总仍按实际分摊。</Text><Action secondary onClick={() => navigate(() => projectBusinessHome(context.project.id, 'mobile'))}>返回项目业务概览</Action><Action secondary onClick={() => go(kind)}>退出项目范围</Action></View>}
    {canCreate && <Action onClick={create}>{'起草' + entry![0]}</Action>}
    {page.result && kind === 'projects' && page.result.me.actions.includes('project.create') && <Action onClick={() => go('new-project')}>新建项目</Action>}
    {page.loading ? <Busy /> : first && <><Text className='cp-muted cp-small'>仅显示你当前有权访问的资料。</Text><View className='cp-panel cp-section'>{items.length ? items.map(item => {
      const title = 'request_title' in item ? item.request_title : 'name' in item ? item.name : 'product' in item ? item.product : item.title;
      const subtitle = 'request_title' in item ? '步骤 ' + item.seq + ' · ' + item.title : 'project_no' in item ? item.project_no : 'classification' in item ? ({ internal: '公司内部', project_restricted: '项目受限', confidential: '机密' }[item.classification ?? 'internal']) : undefined;
      return <Row key={item.id} title={title} subtitle={subtitle} state={'state' in item ? item.state : item.approval_state} onClick={() => open(item)} />;
    }) : <Empty>这里暂时没有符合条件的资料。</Empty>}</View>{next && <Action secondary onClick={more} loading={moreBusy}>加载更多</Action>}</>}
  </Page>;
}
