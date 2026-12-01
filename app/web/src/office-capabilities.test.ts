import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { officeCapabilitiesCases, officeCapabilitiesFixture } from '../../packages/contracts/test/office-capabilities-cases';
import { OfficeDraftInputError } from '@copypaste/contracts/office-capabilities';
import type { Schemas } from './api';
import { OfficeAuthorButton } from './OfficeAuthor';

const harness = vi.hoisted(() => ({ stateAt: 0, mutationAt: 0, state: [] as unknown[], errors: [null, null, null] as unknown[], mutations: [] as Array<{ mutationFn(): Promise<unknown> }>, api: vi.fn(), ensure: vi.fn(), queue: vi.fn() }));
vi.mock('react', async importOriginal => {
  const actual = await importOriginal<typeof import('react')>();
  return { ...actual, useState: (initial: unknown) => {
    const at = harness.stateAt++;
    if (!(at in harness.state)) harness.state[at] = typeof initial === 'function' ? (initial as () => unknown)() : initial;
    return [harness.state[at], (value: unknown) => { harness.state[at] = typeof value === 'function' ? (value as (old: unknown) => unknown)(harness.state[at]) : value; }];
  } };
});
vi.mock('@tanstack/react-query', () => ({ useMutation: (options: { mutationFn(): Promise<unknown> }) => {
  const at = harness.mutationAt++; harness.mutations[at] = options;
  return { error: harness.errors[at], isPending: false, reset: () => {}, mutate: () => {} };
} }));
vi.mock('./api', () => ({ api: harness.api, ensureDownloadSession: harness.ensure, ApiError: class extends Error {} }));
vi.mock('./UploadQueue', () => ({ useUploadQueue: () => ({ create: harness.queue }) }));
vi.mock('react-router-dom', () => ({ Link: ({ to, children }: { to: string; children: unknown }) => createElement('a', { href: to }, children as string) }));
function page(folder: Schemas['Folder']) {
  harness.stateAt = 0; harness.mutationAt = 0;
  return renderToStaticMarkup(createElement(OfficeAuthorButton, { folder }));
}
beforeEach(() => {
  harness.state = [true, 'docx', '保留名称.docx', '保留标题', '', '', undefined, undefined, {}, 0, undefined, false, false, 'fixed-key'];
  harness.errors = [null, null, null]; harness.mutations = [];
  harness.api.mockReset(); harness.ensure.mockReset(); harness.queue.mockReset();
});
describe('source-bound Office operation capabilities', () => { for (const [name, run] of officeCapabilitiesCases) it(name, run); });
describe('Office create local validation presentation', () => {
  const fixture = officeCapabilitiesFixture();
  const folder = { id: fixture.file.folder_id, version: 2, state: 'active', can_upload: true } as Schemas['Folder'];
  it('keeps name/title/content fields after empty-body generation fails locally, then accepts corrected input', async () => {
    expect(page(folder)).toContain('保留名称.docx');
    let failure: unknown; try { await harness.mutations[1].mutationFn(); } catch (error) { failure = error; }
    expect(failure).toBeInstanceOf(OfficeDraftInputError);
    expect(harness.ensure).not.toHaveBeenCalled(); expect(harness.api).not.toHaveBeenCalled(); expect(harness.queue).not.toHaveBeenCalled();
    harness.errors[1] = failure;
    const invalid = page(folder);
    expect(invalid).toContain('请填写需要写入的内容。'); expect(invalid).toContain('保留名称.docx'); expect(invalid).toContain('保留标题'); expect(invalid).toContain('文档内容'); expect(invalid).toContain('生成并核对候选文件');
    harness.state[4] = '补充正文'; harness.api.mockRejectedValue(new Error('stop before artifact'));
    expect(page(folder)).toContain('补充正文');
    await expect(harness.mutations[1].mutationFn()).rejects.toThrow('stop before artifact');
    expect(harness.api).toHaveBeenCalledWith('/folders/' + folder.id + '/office-render', expect.objectContaining({ body: expect.objectContaining({ name: '保留名称.docx', document: expect.objectContaining({ paragraphs: ['补充正文'] }) }) }));
  });
  it('does not exempt read/submit errors or a server error with local-looking text', () => {
    for (const [slot, error] of [[0, new OfficeDraftInputError('读取失败')], [2, new OfficeDraftInputError('排队失败')], [1, new Error('请填写需要写入的内容。')]] as const) {
      harness.errors = [null, null, null]; harness.errors[slot] = error;
      const html = page(folder); expect(html).not.toContain('value="保留名称.docx"'); expect(html).not.toContain('生成并核对候选文件');
    }
    expect(harness.api).not.toHaveBeenCalled(); expect(harness.queue).not.toHaveBeenCalled();
  });
});
