import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { taskInventoryKinds } from '@copypaste/contracts/work-inventory';
import { taskInventoryFixture } from '../../packages/contracts/test/task-inventory-cases';
import { ApiError, type Me, type Schemas } from './api';
import { WorkInventoryRows } from './WorkInventory';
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
