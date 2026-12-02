import { useCallback, useEffect, useRef, useState } from 'react';
import Taro, { useDidHide, useDidShow } from '@tarojs/taro';
import { MobileError, Scope, type Schemas } from './session';
import { client } from './taro';
import { financialURL } from './project-overview';
import { NAVIGATION_ERROR, NavigationController, type NavigationMode, type NavigationResult } from './navigation';
import { finiteListKind, listReturns, listURL } from './list-return';
import type { ListKind } from '@copypaste/contracts/list-navigation';

const navigation = new NavigationController((url, mode) => Taro[mode]({ url }));
export function navigate(target: string | (() => string), mode: NavigationMode = 'navigateTo'): Promise<NavigationResult> { return navigation.run(target, mode); }
let sessionEpoch = client.epoch;
client.subscribe(() => {
  if (!client.authenticated || client.epoch !== sessionEpoch) listReturns.clear();
  sessionEpoch = client.epoch;
});
export type PageClearReason = 'reload' | 'hide' | 'session' | 'error' | 'unmount';
export function usePage<T>(loader: (scope: Scope, me: Schemas['Me']) => Promise<T>, options: { onClear?(reason: PageClearReason): void } = {}) {
  const ref = useRef(loader); ref.current = loader;
  const clearing = useRef(options.onClear); clearing.current = options.onClear;
  const active = useRef(false), redirecting = useRef(false), scope = useRef<Scope | null>(null), epoch = useRef(client.epoch), boundOwner = useRef<string>();
  const [result, setResult] = useState<{ me: Schemas['Me']; value: T }>();
  const [error, setError] = useState<unknown>(), [loading, setLoading] = useState(true);
  const close = useCallback((reason: PageClearReason) => {
    scope.current?.close(); scope.current = null; boundOwner.current = undefined; setResult(undefined); setError(undefined); setLoading(false); clearing.current?.(reason);
  }, []);
  const requireLogin = useCallback(async () => {
    if (!active.current || redirecting.current) return;
    redirecting.current = true;
    const outcome = await navigate('/pages/login/index', 'reLaunch');
    if (!outcome.ok) {
      redirecting.current = false;
      if (active.current) { setLoading(false); setError(new MobileError('NAVIGATION_FAILED', NAVIGATION_ERROR)); }
    }
  }, []);
  const reload = useCallback(async () => {
    close('reload'); if (!active.current) return; setLoading(true);
    if (!client.authenticated) { await requireLogin(); return; }
    const current = new Scope(), originalEpoch = client.epoch; scope.current = current; epoch.current = originalEpoch;
    const live = () => !current.closed && scope.current === current && active.current && client.authenticated && client.epoch === originalEpoch && (!boundOwner.current || listReturns.current(boundOwner.current));
    try {
      const me = await client.request<Schemas['Me']>('/me', { scope: current });
      if (!live()) return;
      boundOwner.current = undefined;
      const owner = listReturns.bind(originalEpoch, me); boundOwner.current = owner;
      const value = await ref.current(current, me);
      if (live()) setResult({ me, value });
    } catch (cause) {
      if (active.current && !client.authenticated) { close('session'); await requireLogin(); }
      else if (live()) { close('error'); setError(cause); }
    } finally { if (live()) setLoading(false); }
  }, [close, requireLogin]);
  useDidShow(() => { active.current = true; redirecting.current = false; void reload(); });
  useDidHide(() => { active.current = false; close('hide'); });
  useEffect(() => {
    const unsubscribeIdentity = listReturns.subscribe(() => { if (boundOwner.current && !listReturns.current(boundOwner.current)) close('session'); });
    const unsubscribe = client.subscribe(() => {
      if (!client.authenticated || client.epoch !== epoch.current) {
        close('session'); epoch.current = client.epoch;
        if (!client.authenticated) void requireLogin(); else if (active.current) void reload();
      }
    });
    return () => { active.current = false; close('unmount'); unsubscribe(); unsubscribeIdentity(); };
  }, [close, requireLogin, reload]);
  const fail = useCallback((cause: unknown) => { if (active.current) { close('error'); setError(cause); } }, [close]);
  return { result, error, loading, reload, fail, scope: scope.current };
}
export function go(kind: string, id?: string): Promise<NavigationResult> {
  return navigate(() => {
    if (['folders', 'files', 'folder', 'file'].includes(kind)) return workspaceURL(id ? (kind === 'folder' ? { folder_id: id } : { file_id: id }) : {});
    if (kind === 'new-project') return '/pages/project/index?section=setup';
    if (id && ['cost', 'payment', 'subscription', 'change'].includes(kind)) return financialURL(kind as 'cost' | 'payment' | 'subscription' | 'change', identifier(id));
    if (kind === 'notifications') return '/pages/notifications/index';
    if (kind === 'conversations' || kind === 'conversation') return '/pages/secretary/index?kind=' + (id ? 'conversation&id=' + identifier(id) : 'list');
    if (['services', 'service', 'incidents', 'incident', 'new-incident'].includes(kind)) return '/pages/status/index?kind=' + kind + (id ? '&id=' + identifier(id) : '');
    if (['contract', 'purchase', 'claim', 'purchase_variance'].includes(kind)) return '/pages/business/index?kind=' + kind + (id ? '&id=' + identifier(id) : '');
    if (kind === 'deliverable' && id) return '/pages/deliverable/index?id=' + identifier(id);
    const finite = !id ? finiteListKind(kind) : undefined;
    if (finite) { listReturns.forget(finite); return listURL(finite, ''); }
    return '/pages/' + (id ? 'detail' : 'list') + '/index?kind=' + encodeURIComponent(kind) + (id ? '&id=' + identifier(id) : '');
  });
}
export function projectSection(id: string, section: 'setup' | 'overview' | 'milestones' | 'risks' | 'issues' | 'members' | 'deliverables' | 'changes' | 'budgets' | 'closeout') {
  return navigate(() => '/pages/project/index?id=' + identifier(id) + '&section=' + section);
}
export function projectResourceForm(kind: 'milestone' | 'risk' | 'issue', projectID: string, resourceID?: string) {
  return navigate(() => '/pages/project/index?section=resource-form&kind=' + kind + '&id=' + identifier(projectID) + (resourceID ? '&resource_id=' + identifier(resourceID) : ''));
}
export function projectTaskForm(projectID: string, taskID?: string, parentID?: string) {
  return navigate(() => '/pages/project/index?section=task-form&id=' + identifier(projectID) + (taskID ? '&task_id=' + identifier(taskID) : '') + (parentID ? '&parent_id=' + identifier(parentID) : ''));
}
export function projectChangeForm(projectID: string, changeID?: string, currency?: string) {
  return navigate(() => '/pages/project/index?section=change-form&id=' + identifier(projectID) + (changeID ? '&change_id=' + identifier(changeID) : '') + (currency ? '&currency=' + encodeURIComponent(currency) : ''));
}
export function goVersion(fileID: string, versionID: string) { return navigate(() => '/pages/detail/index?kind=file&id=' + identifier(fileID) + '&version=' + identifier(versionID)); }
export function readVersion(fileID: string, versionID: string) { return navigate(() => '/pages/content/index?id=' + identifier(fileID) + '&version=' + identifier(versionID)); }
function workspaceURL(scope: { project_id?: string; folder_id?: string; file_id?: string }) {
  const query = Object.entries(scope).filter(([, value]) => value).map(([key, value]) => key + '=' + identifier(value)).join('&');
  return '/pages/files/index' + (query ? '?' + query : '');
}
export function fileWorkspace(scope: { project_id?: string; folder_id?: string; file_id?: string } = {}, replace = false) { return navigate(() => workspaceURL(scope), replace ? 'redirectTo' : 'navigateTo'); }
export function browse(kind: string, scope?: { project_id?: string; folder_id?: string }) {
  if (kind === 'folders' || kind === 'files') return fileWorkspace(scope);
  return navigate(() => {
    const finite = finiteListKind(kind);
    if (finite) { listReturns.forget(finite); return listURL(finite, ''); }
    const suffix = Object.entries(scope ?? {}).filter(([, value]) => value).map(([key, value]) => '&' + key + '=' + encodeURIComponent(value!)).join('');
    return '/pages/list/index?kind=' + encodeURIComponent(kind) + suffix;
  });
}
/** Uses only the current live-session metadata; missing/invalidated provenance falls back to the default list. */
export function returnToList(kind: ListKind, owner: string | undefined, sourceState?: string) {
  return navigate(() => {
    const current = listReturns.read(kind, owner);
    if (!current || current.state !== sourceState) { if (listReturns.current(owner)) listReturns.forget(kind, owner); return listURL(kind, ''); }
    return listURL(kind, current.state);
  }, 'redirectTo');
}
export function identifier(input: unknown): string {
  if (typeof input !== 'string' || !/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(input)) throw new MobileError('INVALID_RESOURCE', '资料地址无效，请从列表重新打开。');
  return input.toLowerCase();
}
