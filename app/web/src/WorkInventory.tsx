import { useInfiniteQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { checkedInventory, mergeInventory, inventoryHints, inventoryLabels, inventoryState, inventoryURL, type InventoryKind, type WorkInventory as Inventory } from '@copypaste/contracts/work-inventory';
import { api, type Me } from './api';
import { Busy, Dialog, Empty, ErrorNotice, date } from './components';
export function WorkInventory({ kind, me, onClose }: { kind: InventoryKind; me: Me; onClose(): void }) {
  const q = useInfiniteQuery({ queryKey: ['complete-work', kind, me.user.id, me.authorization_version, me.session_expires_at], initialPageParam: '', queryFn: ({ pageParam, signal }) => api<Inventory>('/dashboard/work-items/' + kind + '?limit=20' + (pageParam ? '&cursor=' + encodeURIComponent(pageParam) : ''), { signal }).then(v => checkedInventory(v, kind)), getNextPageParam: v => v.next_cursor ?? undefined, gcTime: 0, retry: false, refetchInterval: 30000, refetchOnWindowFocus: 'always' });
  const { failure } = inventoryView(kind, q.data?.pages, q.error, q.isFetching);
  return <Dialog title={inventoryLabels[kind] + ' · 完整列表'} onClose={onClose}><p className="form-note">{inventoryHints[kind]} 列表变化时请从首页重新读取；查阅不会结束业务待办。</p><WorkInventoryRows kind={kind} pages={q.data?.pages} error={q.error} fetching={q.isFetching} fetchingNextPage={q.isFetchingNextPage} onClose={onClose} />
    {q.hasNextPage && !failure && <button className="button secondary" disabled={q.isFetching} onClick={() => void q.fetchNextPage()}>继续读取后续事项</button>}
    <button className="button secondary" disabled={q.isFetching} onClick={() => void q.refetch({ cancelRefetch: true })}>重新核对当前列表</button>
  </Dialog>;
}
function inventoryView(kind: InventoryKind, pages: Inventory[] | undefined, error: unknown, fetching: boolean) {
  let items: ReturnType<typeof mergeInventory> = [], failure = error;
  if (!failure && !fetching && pages) { try { items = mergeInventory(pages, kind); } catch (cause) { failure = cause; } }
  return { items, failure, head: pages?.[0] };
}
export function WorkInventoryRows({ kind, pages, error, fetching, fetchingNextPage = false, onClose }: { kind: InventoryKind; pages?: Inventory[]; error: unknown; fetching: boolean; fetchingNextPage?: boolean; onClose(): void }) {
  const { items, failure, head } = inventoryView(kind, pages, error, fetching);
  const ready = !fetching && !failure && Boolean(head);
  const busyLabel = !pages?.length ? '正在读取完整待办' : fetchingNextPage ? '正在读取下一页待办' : '正在重新核对完整待办';
  return <>
    <ErrorNotice error={failure} />
    <p className="form-note" role="status" aria-live="polite" aria-atomic="true">{ready ? `当前已列 ${items.length} 项待办${items.length ? '' : ' · 当前没有符合条件的事项'} · 截至 ${date(head!.as_of)}` : ''}</p>
    {fetching ? <Busy label={busyLabel} /> : ready && <>{items.length ? items.map(i => <Link className="todo-row" key={i.id} to={inventoryURL(kind, i, 'web')} onClick={onClose}><div><strong>{i.title}</strong><small>{inventoryState(kind, i)}{i.due_on ? ' · ' + i.due_on : ''}</small></div><span aria-hidden="true">↗</span></Link>) : <Empty title="当前没有符合条件的事项" detail="请按当前权限在各业务模块继续查阅。" />}</>}
    {Boolean(failure) && <p className="notice neutral">请关闭后重新打开此分组，以当前权限和业务依据从首页读取。</p>}
  </>;
}
