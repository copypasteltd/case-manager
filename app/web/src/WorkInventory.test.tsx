import { describe, expect, it } from 'vitest';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { taskInventoryKinds } from '@copypaste/contracts/work-inventory';
import { taskInventoryFixture, taskInventoryItem } from '../../packages/contracts/test/task-inventory-cases';
import { ApiError, type Me, type Schemas } from './api';
import { WorkInventory, WorkInventoryRows } from './WorkInventory';
import { TaskWorkbench } from './TaskWorkbench';
describe('task inventory link presentation and current read authority', () => {
  for (const kind of taskInventoryKinds) it(kind + ' opens the exact project task through the existing route', () => {
    const page = taskInventoryFixture(kind), row = page.items[0];
    const html = renderToStaticMarkup(<MemoryRouter><WorkInventoryRows kind={kind} pages={[page]} error={null} fetching={false} onClose={() => {}} /></MemoryRouter>);
    expect(html).toContain('href="/projects/' + row.project_id + '?task=' + row.id + '"'); expect(html).not.toContain('href="/tasks/');
    expect(html).toContain(row.title); expect(html).toContain('进行中');
  });
  for (const failure of [new ApiError(403, 'FORBIDDEN', '当前权限不足', ''), new ApiError(404, 'NOT_FOUND', '当前事项不可见', '')]) it('hides cached titles, counts and deep links on ' + failure.status, () => {
    const html = renderToStaticMarkup(<MemoryRouter><WorkInventoryRows kind="my_tasks" pages={[taskInventoryFixture('my_tasks')]} error={failure} fetching={false} onClose={() => {}} /></MemoryRouter>);
    expect(html).not.toContain('准确任务'); expect(html).not.toContain('当前可见'); expect(html).not.toContain('href='); expect(html).toContain(failure.message);
  });
  it('hides a malformed or currently refreshing task list instead of retaining prior authorization facts', () => {
    const page = taskInventoryFixture('my_tasks');
    for (const props of [{ pages: [page], fetching: true }, { pages: [{ ...page, items: [{ ...page.items[0], project_id: null }] }], fetching: false }]) {
      const html = renderToStaticMarkup(<MemoryRouter><WorkInventoryRows kind="my_tasks" {...props} error={null} onClose={() => {}} /></MemoryRouter>);
      expect(html).not.toContain('准确任务'); expect(html).not.toContain('当前可见'); expect(html).not.toContain('href=');
    }
  });
  it('keeps all four complete task groups and distinct current counts in the workbench', () => {
    const dashboard = { my_open_tasks: 5, my_overdue_tasks: 2, participating_tasks: 3, unassigned_tasks: 4 } as Schemas['Dashboard'];
    const html = renderToStaticMarkup(<TaskWorkbench value={dashboard} me={{} as Me} />);
    for (const title of ['我的未完成任务 · 5', '我的逾期任务 · 2', '我参与的任务 · 3', '可安排的未分配任务 · 4']) expect(html).toContain(title);
    expect(html).toContain('参与记录不增加资料访问权限');
  });
});

// Actual component markup only; browser focus and live async acceptance are separate.
describe('182 complete-work current-read feedback', () => {
  const page = taskInventoryFixture('my_tasks');
  const renderRows = (props: Partial<Parameters<typeof WorkInventoryRows>[0]> = {}) => renderToStaticMarkup(
    <MemoryRouter><WorkInventoryRows kind="my_tasks" pages={[page]} error={null} fetching={false} onClose={() => {}} {...props} /></MemoryRouter>
  );
  const countStatus = (html: string) => html.match(/<p[^>]*role="status"[^>]*>(.*?)<\/p>/)?.[1];

  for (const [name, props, label] of [
    ['initial', { pages: undefined, fetching: true }, '正在读取完整待办'],
    ['next page', { fetching: true, fetchingNextPage: true }, '正在读取下一页待办'],
    ['background recheck', { fetching: true }, '正在重新核对完整待办'],
  ] as const) it(name + ' names the read and clears old facts', () => {
    const html = renderRows(props);
    expect(html).toContain('role="status"'); expect(html).toContain(label);
    expect(html).toContain('aria-live="polite"'); expect(html).toContain('aria-atomic="true"');
    expect(countStatus(html)).toBe(''); expect(html).not.toContain('当前已列');
    expect(html).not.toContain(page.items[0].title); expect(html).not.toContain('href=');
    expect(html).not.toContain('正在读取工作空间');
  });

  it('announces rendered checked items rather than the unrendered server count', () => {
    const html = renderRows({ pages: [{ ...page, count: 37, next_cursor: 'exact-next-cursor' }] });
    expect(countStatus(html)).toContain('当前已列 1 项待办');
    expect(html).not.toContain('37'); expect(html).not.toContain('当前可见');
    expect(html).toContain(page.items[0].title);
    expect(html).toContain('href="/projects/' + page.items[0].project_id + '?task=' + page.items[0].id + '"');
  });

  it('announces checked current emptiness without an old item or link', () => {
    const html = renderRows({ pages: [{ ...page, count: 0, items: [] }] });
    expect(countStatus(html)).toContain('当前已列 0 项待办');
    expect(countStatus(html)).toContain('当前没有符合条件的事项');
    expect(html).not.toContain(page.items[0].title); expect(html).not.toContain('href=');
  });

  it('counts every rendered page after the original basis and order agree', () => {
    const first = { ...page, count: 2, next_cursor: 'next' };
    const last = { ...page, count: 2, items: [taskInventoryItem({ id: '00000000-0000-4000-8000-000000000001', title: '后续准确任务' })] };
    const html = renderRows({ pages: [first, last] });
    expect(countStatus(html)).toContain('当前已列 2 项待办');
    expect(html).toContain('后续准确任务'); expect((html.match(/class="todo-row"/g) ?? []).length).toBe(2);
  });

  for (const error of [new ApiError(403, 'FORBIDDEN', '当前权限不足', ''), new ApiError(404, 'NOT_FOUND', '当前事项不可见', ''), new Error('当前读取失败')]) {
    it('keeps the existing error alert and clears the count: ' + error.message, () => {
      const html = renderRows({ error });
      expect(html).toContain('role="alert"'); expect(html).toContain(error.message);
      expect(countStatus(html)).toBe(''); expect(html).not.toContain('当前已列');
      expect(html).not.toContain(page.items[0].title); expect(html).not.toContain('href=');
      expect(html).toContain('请关闭后重新打开此分组');
    });
  }

  it('rejects malformed current rows and changed page basis without stale facts', () => {
    for (const pages of [
      [{ ...page, items: [{ ...page.items[0], project_id: null }] }],
      [{ ...page, count: 2, next_cursor: 'next' }, { ...page, count: 2, basis_sha256: 'b'.repeat(64) }],
    ]) {
      const html = renderRows({ pages });
      expect(html).toContain('role="alert"'); expect(countStatus(html)).toBe('');
      expect(html).not.toContain(page.items[0].title); expect(html).not.toContain('href=');
    }
  });

  it('actual QueryClient component retains original next and current-check controls', () => {
    const me = { user: { id: 'synthetic-user' }, authorization_version: 7, session_expires_at: '2099-01-01T00:00:00Z' } as Me;
    const cache = new QueryClient({ defaultOptions: { queries: { retry: false, staleTime: Infinity } } });
    cache.setQueryData(['complete-work', 'my_tasks', me.user.id, me.authorization_version, me.session_expires_at], { pages: [{ ...page, count: 2, next_cursor: 'next' }], pageParams: [''] });
    const html = renderToStaticMarkup(<QueryClientProvider client={cache}><MemoryRouter><WorkInventory kind="my_tasks" me={me} onClose={() => {}} /></MemoryRouter></QueryClientProvider>);
    expect(html).toContain('继续读取后续事项'); expect(html).toContain('重新核对当前列表');
    expect(html).toContain('当前已列 1 项待办'); expect(html).not.toContain('当前可见 2 项');
    expect(html).not.toContain('autofocus'); cache.clear();
  });
});
