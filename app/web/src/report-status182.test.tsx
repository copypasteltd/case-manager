import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import { checkedReportExport, type ReportExport, type ReportQuery } from '@copypaste/contracts/finance-reports';
import { ApiError, type Me, type Page } from './api';
import { ReportExportRows, ReportExports } from './FinancialReports';

const id = (n: number) => '00000000-0000-4000-8000-' + String(n).padStart(12, '0');
const query: ReportQuery = { kind: 'incurred', from: '2026-12-01', to: '2027-01-01', currency: '', category: '', q: '', project_id: null, company_only: false, supplier_id: null, owner_id: null };
const me = { user: { id: id(1) }, authorization_version: 7, actions: ['report.read', 'report.export'] } as Me;
const record = (state: ReportExport['state'], patch: Partial<ReportExport> = {}): ReportExport => ({
  id: id(2), job_id: id(3), state, filters: query, attempt: 1, as_of: state === 'succeeded' ? '2026-12-01T00:00:00Z' : null,
  can_download: state === 'succeeded', can_cancel: ['queued', 'running', 'retry_wait'].includes(state),
  csv_sha256: state === 'succeeded' ? 'a'.repeat(64) : null,
  csv_bytes: state === 'succeeded' ? 11 : null, row_count: state === 'succeeded' ? 4 : null,
  created_at: '2026-12-01T00:00:00Z', expires_at: '2026-12-02T00:00:00Z', error_code: null, ...patch,
});
const page = (items: ReportExport[], next_cursor: string | null = null): Page<ReportExport> => ({ items, next_cursor });
const rows = (props: Partial<Parameters<typeof ReportExportRows>[0]> = {}) => renderToStaticMarkup(
  <MemoryRouter><ReportExportRows page={page([record('succeeded')])} error={null} fetching={false} busyID="" onDownload={() => {}} onCancel={() => {}} {...props} /></MemoryRouter>
);
const countStatus = (html: string) => html.match(/<p[^>]*role="status"[^>]*>(.*?)<\/p>/)?.[1];

// These render real components; they do not claim browser focus, async effects or server acceptance.
describe('182 report-export domain state presentation', () => {
  for (const [state, label, tone, description, canDownload, canCancel] of [
    ['queued', '等待生成', 'neutral', '导出任务等待生成，尚未生成文件。', false, true],
    ['running', '正在生成', 'info', '正在生成导出文件，请等待当前任务结果。', false, true],
    ['retry_wait', '等待重试', 'warning', '导出任务等待后台重试，尚未生成文件。', false, true],
    ['succeeded', '已生成', 'info', '文件已生成；不代表业务审核通过，下载仍取决于当前权限与有效期。', true, false],
    ['dead', '生成失败', 'danger', '文件生成失败；请重新读取当前任务核对状态。', false, false],
    ['cancelled', '已取消', 'muted', '导出任务已取消；取消不代表删除业务资料，也不授予下载权限。', false, false],
    ['expired', '已过期', 'muted', '导出任务已过有效期，不能再下载；请重新核对当前任务。', false, false],
  ] as const) it(state + ' renders its existing label, domain explanation and exact capabilities', () => {
    const value = checkedReportExport(record(state));
    const html = rows({ page: page([value]) });
    expect(html).toContain('data-tone="' + tone + '"'); expect(html).toContain('>' + label + '</span>');
    expect(html).toContain(description); expect(html).not.toContain('>已验收<');
    expect(html.includes('>下载 CSV</button>')).toBe(canDownload);
    expect(html.includes('>取消任务</button>')).toBe(canCancel);
    expect(countStatus(html)).toBe('当前已列 1 项报表导出任务');
  });

  for (const [can_download, can_cancel] of [[false, false], [true, false], [false, true], [true, true]] as const) {
    it('row view follows capability fields, not succeeded label: ' + can_download + '/' + can_cancel, () => {
      // Deliberately isolated view props: inconsistent combinations still fail the original reader below.
      const html = rows({ page: page([record('succeeded', { can_download, can_cancel })]) });
      expect(html.includes('>下载 CSV</button>')).toBe(can_download);
      expect(html.includes('>取消任务</button>')).toBe(can_cancel);
      expect(html).toContain('>已生成</span>');
    });
  }

  it('a legitimate succeeded record with no current hash grants neither action', () => {
    const value = checkedReportExport(record('succeeded', { can_download: false, csv_sha256: null, csv_bytes: null, row_count: null }));
    const html = rows({ page: page([value]) });
    expect(html).toContain('>已生成</span>'); expect(html).not.toContain('>下载 CSV</button>');
    expect(html).not.toContain('>取消任务</button>');
  });

  it('preserves the exact reader rejection of inconsistent server capabilities', () => {
    for (const value of [record('queued', { can_cancel: false }), record('queued', { can_download: true }), record('succeeded', { can_cancel: true }), record('expired', { can_download: true })])
      expect(() => checkedReportExport(value)).toThrow('导出状态不一致');
  });

  it('unknown view states are muted and never fabricate capabilities or expose raw state text', () => {
    const value = record('dead', { state: '<unknown-state>' as ReportExport['state'] });
    const html = rows({ page: page([value]) });
    expect(html).toContain('data-tone="muted"'); expect(html).toContain('状态待核对');
    expect(html).toContain('状态说明不授予下载或取消权限'); expect(html).not.toContain('unknown-state');
    expect(html).not.toContain('>下载 CSV</button>'); expect(html).not.toContain('>取消任务</button>');
    expect(() => checkedReportExport(value)).toThrow('导出回执不完整');
  });

  it('retains download in-flight labels and disables every other download', () => {
    const html = rows({ page: page([record('succeeded'), record('succeeded', { id: id(4) })]), busyID: id(2) });
    expect(html).toContain('>校验下载中</button>');
    expect((html.match(/disabled=""/g) ?? []).length).toBe(2);
    expect(html).toContain('>下载 CSV</button>');
  });
});

describe('182 report-export current-read feedback', () => {
  for (const [name, props, label] of [
    ['initial', { page: undefined, fetching: true }, '正在读取我的报表导出任务'],
    ['next', { page: undefined, fetching: true, nextPage: true }, '正在读取下一页报表导出任务'],
    ['recheck', { fetching: true }, '正在核对我的报表导出任务'],
  ] as const) it(name + ' clears old rows, row counts and actions until current read settles', () => {
    const html = rows(props);
    expect(html).toContain('role="status"'); expect(html).toContain(label);
    expect(html).toContain('aria-live="polite"'); expect(countStatus(html)).toBe('');
    expect(html).not.toContain('data-export-id'); expect(html).not.toContain('当前已列');
    expect(html).not.toContain('条明细'); expect(html).not.toContain('>下载 CSV</button>');
    expect(html).not.toContain('>取消任务</button>');
  });

  it('announces current empty records rather than a stale or invented total', () => {
    const html = rows({ page: page([]) });
    expect(countStatus(html)).toContain('当前已列 0 项');
    expect(countStatus(html)).toContain('当前没有符合条件、仍在授权范围内的导出任务');
    expect(html).not.toContain('data-export-id');
  });

  for (const error of [new ApiError(403, 'FORBIDDEN', '当前权限不足', ''), new ApiError(404, 'NOT_FOUND', '任务当前不可见', ''), new Error('当前导出资料无效')]) {
    it('retains alert and no stale facts on ' + error.message, () => {
      const html = rows({ error });
      expect(html).toContain('role="alert"'); expect(html).toContain(error.message);
      expect(countStatus(html)).toBe(''); expect(html).not.toContain('当前已列');
      expect(html).not.toContain('data-export-id'); expect(html).not.toContain('条明细');
      expect(html).not.toContain('>下载 CSV</button>'); expect(html).not.toContain('>取消任务</button>');
    });
  }

  it('invalid payload failure after prior data cannot reveal prior actions or rows', () => {
    let error: unknown;
    try { checkedReportExport(record('succeeded', { id: 'invalid' })); } catch (cause) { error = cause; }
    expect(error).toBeInstanceOf(Error);
    const html = rows({ error });
    expect(html).toContain('role="alert"'); expect(html).not.toContain('data-export-id');
    expect(countStatus(html)).toBe(''); expect(html).not.toContain('>下载 CSV</button>');
  });

  it('uses the actual QueryClient history component without changing command reason or paging controls', () => {
    const cache = new QueryClient({ defaultOptions: { queries: { retry: false, staleTime: Infinity } } });
    const path = '/finance/report-exports?' + new URLSearchParams({ kind: '', state: '', limit: '10' });
    cache.setQueryData(['financial-exports', me.user.id, me.authorization_version, path], page([checkedReportExport(record('succeeded'))], 'exact-next'));
    const html = renderToStaticMarkup(<QueryClientProvider client={cache}><MemoryRouter><ReportExports query={query} me={me} /></MemoryRouter></QueryClientProvider>);
    expect(html).toContain('当前已列 1 项报表导出任务'); expect(html).toContain('导出用途');
    expect(html).toContain('刷新我的任务'); expect(html).toContain('上一页任务'); expect(html).toContain('下一页任务');
    expect(html).toContain('按当前条件生成 CSV'); expect(html).not.toContain('autofocus'); cache.clear();
  });
});
