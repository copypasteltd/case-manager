import { afterEach, describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import type { ReactNode } from 'react';
import { ApiError, getSessionEpoch, type Me } from './api';
import { bindFinanceIntentSession, financeIntents } from './finance-intent';
import { FinanceIntentNotice, FinanceSessionExpired, financeFailureState, financeSessionBinding } from './useFinanceIntent';
import { CostEditor } from './CostEditor';
import { CostPaymentDialog } from './CostPayment';
const id = '00000000-0000-4000-8000-000000000001';
const me = { user: { id }, actions: ['cost.read', 'cost.record', 'payment.read', 'payment.record'], authorization_version: 7, session_expires_at: '2099-01-01T00:00:00Z', mfa_verified_at: null } as Me;
const metadata = { source: 'manual:fixed-original-source', path: '/payments/from-cost', method: 'POST' as const, basis: 'cost:' + id + ' · version 8 · fixed-revision · sha256' };
const authority = () => financeSessionBinding(me) + ':' + getSessionEpoch();
function html(node: ReactNode) {
  const cache = new QueryClient({ defaultOptions: { queries: { retry: false } } }); cache.setQueryData(['me'], me);
  return renderToStaticMarkup(<QueryClientProvider client={cache}><MemoryRouter>{node}</MemoryRouter></QueryClientProvider>);
}
afterEach(() => financeIntents.clear());
describe('finance dialog close protection and reconciliation rendering', () => {
  for (const [scope, make] of [['cost-payment:' + id, () => <CostPaymentDialog id={id} me={me} onClose={() => {}} />], ['cost-create:company', () => <CostEditor onClose={() => {}} />]] as const) {
    it(scope + ' passes pending busy through to Dialog X and exposes the original command rather than a second form', () => {
      const attempt = financeIntents.begin(authority(), scope, metadata), view = html(make());
      expect(view).toMatch(/aria-label="关闭弹窗"[^>]*disabled/); expect(view).toContain('正在提交'); expect(view).toContain(metadata.source); expect(view).toContain(attempt.key);
      expect(view).not.toContain('<form'); expect(view).not.toContain('确认实际付款并核销'); expect(view).not.toContain('保存费用草稿');
    });
    it(scope + ' reopens an unknown original command as read-only and never seeds a new source or retry button', () => {
      const attempt = financeIntents.begin(authority(), scope, metadata); attempt.fail('unknown'); attempt.detach();
      const view = html(make()); expect(view).toContain(metadata.source); expect(view).toContain(attempt.key); expect(view).toContain('写入结果未知');
      expect(view).toContain('只读查阅'); expect(view).not.toContain('<form'); expect(view).not.toContain('明确登记另一笔'); expect(view).not.toMatch(/aria-label="关闭弹窗"[^>]*disabled/);
    });
  }
  it('announces exact confirmed receipt links separately from unknown status and makes no absent-record inference', () => {
    const attempt = financeIntents.begin(authority(), 'notice', metadata); attempt.confirm('/payments/' + id);
    const view = html(<FinanceIntentNotice value={financeIntents.get(authority(), 'notice')} home="/payments" />);
    expect(view).toContain('href="/payments/' + id + '"'); expect(view).toContain('准确回执已核对'); expect(view).toContain('不把列表中未找到当成未入账');
  });
  it('destroys sensitive UI on a changed session and presents only a generic reconciliation warning', () => {
    const view = html(<FinanceSessionExpired onClose={() => {}} />); expect(view).toContain('旧输入与回执已隐藏'); expect(view).not.toContain(metadata.source); expect(view).not.toContain('<form');
    for (const changed of [{ authorization_version: 8 }, { session_expires_at: '2099-01-02T00:00:00Z' }, { user: { id: 'another' } }]) expect(financeSessionBinding({ ...me, ...changed } as Me)).not.toBe(financeSessionBinding(me));
  });
  it('classifies missing, unreadable and post-response failures conservatively for both finance commands', () => {
    for (const [status, code] of [[0, 'RESULT_UNCONFIRMED'], [201, 'INVALID_RESPONSE'], [502, 'REQUEST_FAILED']] as const) expect(financeFailureState(new ApiError(status, code, 'Unknown', 'request'))).toBe('unknown');
    expect(financeFailureState(new Error('Receipt mismatch'))).toBe('unknown');
    for (const status of [401, 403, 404, 409, 412]) expect(financeFailureState(new ApiError(status, 'RECHECK', 'Recheck', ''))).toBe('blocked');
    expect(financeFailureState(new ApiError(422, 'VALIDATION_FAILED', 'Rejected', ''))).toBe('rejected');
  });
});

describe('repair1 pagehide same-session reconciliation presentation', () => {
  for (const [scope, make] of [['cost-payment:' + id, () => <CostPaymentDialog id={id} me={me} onClose={() => {}} />], ['cost-create:company', () => <CostEditor onClose={() => {}} />]] as const) it(scope + ' preserves original source and command when a BFCache page is closed and reopened', () => {
    const events = new EventTarget(), dispose = bindFinanceIntentSession(financeIntents, events), attempt = financeIntents.begin(authority(), scope, metadata);
    events.dispatchEvent(new Event('pagehide'));
    const reopened = html(make());
    expect(reopened).toContain(metadata.source); expect(reopened).toContain(attempt.key); expect(reopened).toContain('写入结果未知'); expect(reopened).not.toContain('<form'); expect(reopened).not.toContain('明确登记另一笔');
    expect(attempt.confirm('/payments/late')).toBe(false); dispose();
  });
});
