import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ProjectsPage, ProjectDetail } from './Projects';
import { RequestsPage, RequestDetail } from './Requests';
import { bindListNavigationIdentity, clearListNavigation, webListReturns, type ListReturn } from './list-navigation';
import type { Me, Page, Project, Schemas } from './api';
import type { ReactNode } from 'react';

const fixtures = vi.hoisted(() => ({
  infinite: { data: undefined as unknown, error: null as unknown, isPending: true, isRefetching: false, isFetchingNextPage: false, hasNextPage: false, fetchNextPage: vi.fn() },
  detail: { data: undefined as unknown, error: new Error('synthetic-detail-denied'), isPending: false },
  options: [] as { queryKey: unknown[]; queryFn: (context: { pageParam: string; signal: AbortSignal }) => Promise<unknown> }[],
  api: vi.fn(),
}));
vi.mock('@tanstack/react-query', async importOriginal => ({
  ...await importOriginal<typeof import('@tanstack/react-query')>(),
  useInfiniteQuery: (options: (typeof fixtures.options)[number]) => { fixtures.options.push(options); return fixtures.infinite; },
  useQuery: () => fixtures.detail,
}));
vi.mock('./api', async importOriginal => ({ ...await importOriginal<typeof import('./api')>(), api: fixtures.api, getSessionEpoch: () => 0 }));

const me = { user: { id: 'synthetic-user' }, authorization_version: 7, actions: ['request.read'] } as Me;
const project = { id: 'synthetic-project', name: 'fresh-project-row', project_no: 'SYNTHETIC-P', state: 'draft', classification: 'internal' } as Project;
const request = { id: 'synthetic-request', title: 'fresh-request-row', state: 'draft', classification: 'internal', payload: { kind: 'change' } } as Schemas['Request'];
function render(path: string, node: ReactNode, state: ListReturn | null = null) {
  const cache = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  const html = renderToStaticMarkup(<QueryClientProvider client={cache}><MemoryRouter initialEntries={[{ pathname: path.split('?')[0], search: path.includes('?') ? '?' + path.split('?')[1] : '', state, key: 'synthetic-entry' }]}>{node}</MemoryRouter></QueryClientProvider>);
  cache.clear(); return html;
}
function loaded(items: unknown[]) { fixtures.infinite.data = { pages: [{ items, next_cursor: null }], pageParams: [''] }; fixtures.infinite.isPending = false; }

beforeEach(() => {
  clearListNavigation(); bindListNavigationIdentity(me); fixtures.options.length = 0; fixtures.api.mockReset();
  fixtures.infinite.data = undefined; fixtures.infinite.error = null; fixtures.infinite.isPending = true; fixtures.infinite.isRefetching = false; fixtures.infinite.hasNextPage = false;
});
afterEach(clearListNavigation);

describe('Web174 actual finite list SSR consumers (mock API, no browser acceptance)', () => {
  it('URL state drives both list controls; q and arbitrary return never prefill search', () => {
    const projects = render('/projects?state=active', <ProjectsPage me={me} />);
    expect(projects).toContain('<option value="active" selected="">');
    const requests = render('/requests?state=approved', <RequestsPage me={me} />);
    expect(requests).toContain('<option value="approved" selected="">');
    for (const path of ['/projects?state=draft&q=private-do-not-remember', '/projects?state=draft&state=active', '/projects?return=https://outside.invalid']) {
      const html = render(path, <ProjectsPage me={me} />);
      expect(html).toContain('<option value="" selected="">'); expect(html).not.toContain('private-do-not-remember'); expect(html).not.toContain('outside.invalid');
    }
  });
  it('both actual lists hide preloaded old data on query failure and fresh re-read', () => {
    for (const [path, node, row, marker] of [
      ['/projects', <ProjectsPage me={me} />, project, project.name],
      ['/requests', <RequestsPage me={me} />, request, request.title],
    ] as const) {
      loaded([row]); expect(render(path, node)).toContain(marker);
      fixtures.infinite.error = new Error('current-scope-denied'); expect(render(path, node)).not.toContain(marker);
      fixtures.infinite.error = null; fixtures.infinite.isRefetching = true; expect(render(path, node)).not.toContain(marker);
      fixtures.infinite.isRefetching = false;
    }
  });
  it('actual detail links are fixed list URLs; only live remembered metadata keeps state', () => {
    for (const [kind, node] of [['projects', <ProjectDetail me={me} />], ['requests', <RequestDetail me={me} />]] as const) {
      const value: ListReturn = { kind, state: 'draft', depth: 3, scroll: 640 };
      expect(render('/' + kind + '/synthetic', node, value)).toContain('href="/' + kind + '"');
      webListReturns.remember('source', value);
      expect(render('/' + kind + '/synthetic', node, value)).toContain('href="/' + kind + '?state=draft"');
      clearListNavigation(); bindListNavigationIdentity(me);
      expect(render('/' + kind + '/synthetic', node, value)).not.toContain('?state=draft');
    }
  });
  it('mount / POP / forward use fresh scopes and fresh /me before list', async () => {
    const scopes: unknown[] = [], trace: string[] = [];
    fixtures.api.mockImplementation(async (path: string) => { trace.push(path); return path === '/me' ? me : { items: [project], next_cursor: null }; });
    for (const state of ['draft', 'active', 'draft', 'active']) {
      render('/projects?state=' + state, <ProjectsPage me={me} />);
      const options = fixtures.options.at(-1)!; scopes.push(options.queryKey[2]);
      await options.queryFn({ pageParam: '', signal: new AbortController().signal });
      expect(options.queryKey).toEqual(['projects', 'navigation174', expect.any(Number), state, '']);
    }
    expect(new Set(scopes).size).toBe(4); expect(trace.filter(path => path === '/me')).toHaveLength(4);
    for (let i = 0; i < trace.length; i += 2) { expect(trace[i]).toBe('/me'); expect(trace[i + 1].startsWith('/projects?')).toBe(true); expect(trace[i + 1]).not.toContain('cursor='); }
  });
  it('a live detail return invokes actual query with sequential fresh cursor restoration', async () => {
    const value: ListReturn = { kind: 'requests', state: 'draft', depth: 3, scroll: 640 };
    webListReturns.remember('source', value); render('/requests?state=draft', <RequestsPage me={me} />, value);
    const options = fixtures.options.at(-1)!, trace: string[] = []; let pages = 0;
    fixtures.api.mockImplementation(async (path: string) => {
      trace.push(path); if (path === '/me') return me;
      return { items: [{ ...request, id: 'fresh-' + ++pages }], next_cursor: pages < 3 ? 'fresh-cursor-' + pages : null };
    });
    const result = await options.queryFn({ pageParam: '', signal: new AbortController().signal }) as Page<Schemas['Request']>;
    expect(trace[0]).toBe('/me'); expect(trace).toHaveLength(4);
    expect(trace[1]).not.toContain('cursor='); expect(trace[2]).toContain('cursor=fresh-cursor-1'); expect(trace[3]).toContain('cursor=fresh-cursor-2');
    expect(result.items).toHaveLength(3); expect(webListReturns.backlink('requests', value).state).toEqual(value);
  });
});
