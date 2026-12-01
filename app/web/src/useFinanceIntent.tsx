import { useEffect, useRef, useState, useSyncExternalStore, type ReactNode } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { api, ApiError, getSessionEpoch, type Me } from './api';
import { Busy, Dialog, ErrorNotice } from './components';
import { financeConfirmationGuard, financeIntents, type FinanceAttempt, type FinanceIntent, type FinanceRevisionBasis } from './finance-intent';

export const financeSessionBinding = (me: Me) => JSON.stringify([me.user.id, me.authorization_version, me.session_expires_at]);
export function FinanceSessionBoundary({ children, onClose }: { children(me: Me): ReactNode; onClose(): void }) {
  const cache = useQueryClient();
  const cached = cache.getQueriesData<Me>({ queryKey: ['me'] }).flatMap(([, value]) => value ? [value] : []).at(-1);
  const session = useQuery({ queryKey: ['me'], queryFn: ({ signal }) => api<Me>('/me', { signal }), initialData: cached, retry: false });
  if (session.error || !session.data) return <Dialog title="核对当前财务会话" onClose={onClose}>{session.isPending ? <Busy /> : <ErrorNotice error={session.error ?? new Error('请重新核对当前会话。')} />}</Dialog>;
  return children(session.data);
}

// Check these two forms against the full human-session binding, including epoch.
// A renewed session may read/reconcile, but must never inherit a write approval.
export function useFinanceIntent(scope: string, me: Me) {
  const cache = useQueryClient(), binding = financeSessionBinding(me), epoch = getSessionEpoch();
  const authority = binding + ':' + epoch;
  const [initialAuthority] = useState(authority), [initialScope] = useState(scope), [invalidated, setInvalidated] = useState(false);
  const mounted = useRef(false), revoked = useRef(false), active = useRef<FinanceAttempt>();
  const [error, setError] = useState<unknown>();
  const valid = !invalidated && scope === initialScope && authority === initialAuthority && Date.parse(me.session_expires_at) > Date.now();
  const latest = useRef({ authority, scope, valid }); latest.current = { authority, scope, valid };
  const view = useSyncExternalStore(financeIntents.subscribe, () => financeIntents.get(authority, scope), () => financeIntents.get(authority, scope));
  useEffect(() => {
    mounted.current = true;
    const invalidate = () => { revoked.current = true; active.current?.detach(); financeIntents.clear(initialAuthority); setInvalidated(true); };
    if (authority !== initialAuthority || scope !== initialScope) invalidate();
    const checkCache = () => {
      const changed = cache.getQueriesData<Me>({ queryKey: ['me'] }).some(([, value]) => value && financeSessionBinding(value) !== binding);
      if (changed) invalidate();
    };
    const timer = setTimeout(invalidate, Math.min(2_147_483_647, Math.max(0, Date.parse(me.session_expires_at) - Date.now())));
    const unsubscribe = cache.getQueryCache().subscribe(checkCache);
    window.addEventListener('cp:session-expired', invalidate); window.addEventListener('cp:session-epoch', invalidate);
    const suspend = () => { revoked.current = true; active.current?.detach(); financeIntents.suspend(initialAuthority); setInvalidated(true); };
    window.addEventListener('pagehide', suspend);
    return () => {
      mounted.current = false; active.current?.detach(); clearTimeout(timer); unsubscribe();
      window.removeEventListener('cp:session-expired', invalidate); window.removeEventListener('cp:session-epoch', invalidate); window.removeEventListener('pagehide', suspend);
    };
  }, [authority, binding, cache, initialAuthority, initialScope, me.session_expires_at, scope]);
  const current = () => mounted.current && !revoked.current && latest.current.valid && latest.current.authority === initialAuthority && latest.current.scope === initialScope && getSessionEpoch() === epoch && Date.parse(me.session_expires_at) > Date.now();
  async function submit<T>({ body, source, basis, path, method = 'POST', accept, resultPath, confirmedBasis, onConfirmed }: {
    body: unknown; source: string; basis: string; path: string; method?: 'POST' | 'PATCH';
    accept(value: unknown): value is T; resultPath(value: T): string; confirmedBasis?(value: T): FinanceRevisionBasis; onConfirmed(value: T, guard: () => boolean): void | Promise<void>;
  }) {
    if (!current()) return;
    let attempt: FinanceAttempt;
    try { attempt = financeIntents.begin(authority, scope, { source, basis, path, method }); }
    catch (cause) { setError(cause); return; }
    active.current = attempt; setError(undefined);
    const guard = financeConfirmationGuard(attempt, current);
    try {
      const value = await api<unknown>(path, { method, body, key: attempt.key, signal: attempt.signal });
      if (!attempt.current() || !current()) return;
      if (!accept(value)) throw new Error('FINANCE_RECEIPT_UNCERTAIN');
      if (!attempt.confirm(resultPath(value), confirmedBasis?.(value))) throw new Error('FINANCE_RECEIPT_UNCERTAIN');
      // Cache/navigation failures after a valid receipt must not unlock a write.
      try { await onConfirmed(value, guard); } catch { if (guard()) setError(new Error('回执已核对，请从原记录继续查阅；请勿重复登记。')); }
    } catch (cause) {
      if (!attempt.current() || !current()) return;
      const state = financeFailureState(cause);
      attempt.fail(state, cause instanceof ApiError ? cause.requestID : undefined);
      setError(state === 'unknown' ? undefined : cause);
    }
  }
  return { view, error, valid, busy: view?.state === 'pending', locked: Boolean(view && view.state !== 'rejected'),
    submit, setError, current,
    close: (onClose: () => void) => { if (financeIntents.canClose(authority, scope)) onClose(); },
    canStartRevision: (fresh: FinanceRevisionBasis, key: string) => financeIntents.canStartRevision(authority, scope, fresh, key),
    startRevision: (fresh: FinanceRevisionBasis, key: string) => current() && financeIntents.startRevision(authority, scope, fresh, key),
    startAnother: () => { if (!current()) return false; return financeIntents.startAnother(authority, scope); },
  };
}
export function financeFailureState(cause: unknown): 'unknown' | 'blocked' | 'rejected' {
  if (!(cause instanceof ApiError) || cause.status === 0 || cause.status >= 500 || ['RESULT_UNCONFIRMED', 'INVALID_RESPONSE'].includes(cause.code)) return 'unknown';
  return [401, 403, 404, 409, 412].includes(cause.status) ? 'blocked' : 'rejected';
}
export function FinanceIntentNotice({ value, home }: { value?: FinanceIntent; home: string }) {
  if (!value) return null;
  const label = { pending: '财务命令正在提交，不能关闭或重复登记。', unknown: '此命令的写入结果未知；关闭或离页不代表撤销，不能更换来源标识重复登记。', confirmed: '此命令的准确回执已核对；请从原记录继续查阅。', blocked: '此命令需要重新核对权限、来源或版本；未获当前依据前不再提交。', rejected: '服务明确拒绝了此命令；更正前请保留原来源及命令编号。' }[value.state];
  return <section className={'notice ' + (value.state === 'confirmed' ? 'neutral' : 'warning')} role="status" aria-live="polite"><strong>{label}</strong><dl>
    <dt>原永久来源标识</dt><dd className="cost-source-key">{value.source}</dd><dt>原命令编号</dt><dd className="cost-source-key">{value.commandKey}</dd>
    <dt>原准确依据</dt><dd className="cost-source-key">{value.basis}</dd><dt>命令入口</dt><dd className="cost-source-key">{value.method} {value.path}</dd>
    {value.requestID && <><dt>请求编号</dt><dd>{value.requestID}</dd></>}
  </dl>{value.state !== 'pending' && <Link className="text-button" to={value.resultPath ?? home}>只读查阅{value.resultPath ? '原记录' : '记录列表'}并核对来源</Link>}<p>这里只保留本标签页当前会话的核对标识，不自动重放写入，也不把列表中未找到当成未入账。</p></section>;
}
export function FinanceSessionExpired({ onClose }: { onClose(): void }) {
  return <Dialog title="财务会话已变化" onClose={onClose}><p className="notice warning" role="alert">原会话或授权已变化，旧输入与回执已隐藏。请关闭后以当前权限核对记录；原未决命令不能自动重放，离页不代表写入已撤销。</p></Dialog>;
}
