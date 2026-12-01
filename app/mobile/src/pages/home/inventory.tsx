import { useEffect, useMemo, useSyncExternalStore } from 'react';
import { Text, View } from '@tarojs/components';
import Taro, { useDidHide, useDidShow } from '@tarojs/taro';
import { inventoryHints, inventoryLabels, inventoryState, inventoryURL, type InventoryKind } from '@copypaste/contracts/work-inventory';
import { client } from '../../platform/taro';
import { semantic } from '../../platform/components';
import { Action, Busy, Empty, Notice, Row, Section } from '../../ui';
import { InventoryController, inventoryBusy } from './inventory-controller';

export function CompleteInventory({ kind, onClose }: { kind: InventoryKind; onClose(): void }) {
  const controller = useMemo(() => new InventoryController(kind, { client }), [kind]);
  const state = useSyncExternalStore(controller.subscribe, controller.getSnapshot, controller.getSnapshot);
  useEffect(() => { void controller.show(); return () => controller.dispose(); }, [controller]);
  useDidShow(() => { void controller.show(); });
  useDidHide(() => controller.hide());
  const busy = inventoryBusy(state), last = state.pages[state.pages.length - 1];
  const visible = state.phase === 'ready' || state.phase === 'paging';
  const status = state.phase === 'initial_loading' ? '正在核对当前完整待办…' :
    state.phase === 'paging' ? '正在读取后续事项；当前列表仍在30秒核对时限内。' :
    state.phase === 'expired' ? '核对时限已到，旧列表已收起；现在可重新核对。' :
    state.phase === 'cancelled' ? '本次读取已取消，旧列表已收起。' :
    state.phase === 'error' ? '本次核对未完成，旧列表已收起。' : '当前列表已核对；打开详情时仍会核对最新权限。';
  return <Section title={inventoryLabels[kind] + ' · 完整列表'}><View className='cp-pad'>
    <Text>{inventoryHints[kind]} 查阅不会结束业务待办。</Text>
    <View {...semantic('status')}><Text className='cp-muted cp-small'>{status}</Text></View>
    <Notice error={state.error} />
    {state.phase === 'initial_loading' && <Busy />}
    {visible && state.pages[0] && <>
      <Text>当前可见{state.pages[0].count}项 · 已列{state.items.length}项</Text>
      {state.items.length ? state.items.map(item => <Row key={item.id} title={item.title} subtitle={inventoryState(kind, item) + (item.due_on ? ' · ' + item.due_on : '')} onClick={() => void Taro.navigateTo({ url: inventoryURL(kind, item, 'mobile') })} />) : <Empty>当前没有符合条件的事项。</Empty>}
    </>}
    {last?.next_cursor && visible && <Action secondary loading={state.phase === 'paging'} onClick={() => void controller.more()}>继续读取后续事项</Action>}
    {busy && <Action secondary onClick={() => controller.cancel()}>取消本次读取</Action>}
    <Action secondary disabled={busy} onClick={() => void controller.reset()}>从首页重新核对</Action>
    <Action secondary onClick={() => { controller.hide(); onClose(); }}>关闭完整列表</Action>
  </View></Section>;
}
