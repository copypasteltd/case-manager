import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
const ok = (data: unknown) => new Response(JSON.stringify({ data, meta: { request_id: 'controlled' } }), { status: 200 });
const denied = () => new Response(JSON.stringify({ error: { code: 'UNAUTHENTICATED', message: 'login' } }), { status: 401 });
beforeEach(() => { vi.resetModules(); vi.stubGlobal('document', { cookie: 'cp_csrf=controlled' }); vi.stubGlobal('window', new EventTarget()); });
afterEach(() => { vi.useRealTimers(); vi.unstubAllGlobals(); });

describe('JSON/refresh functional deadline and exact unknown-write handling', () => {
  it('releases a read which never settles at the bounded deadline', async () => {
    vi.useFakeTimers(); const fetcher = vi.fn().mockImplementation(() => new Promise<Response>(() => {})); vi.stubGlobal('fetch', fetcher);
    const { api } = await import('./api'); const result = api('/projects');
    const checked = expect(result).rejects.toMatchObject({ code: 'REQUEST_TIMEOUT', status: 0 });
    await vi.advanceTimersByTimeAsync(20_000); await checked; expect(fetcher).toHaveBeenCalledTimes(1);
  });
  it('retains the sent command key and never replays a timed-out write', async () => {
    vi.useFakeTimers(); const fetcher = vi.fn().mockImplementation(() => new Promise<Response>(() => {})); vi.stubGlobal('fetch', fetcher);
    const { api } = await import('./api'); const result = api('/payments/from-cost', { method: 'POST', key: 'exact-original-key', body: { source_key: 'controlled-source' } });
    const checked = expect(result).rejects.toMatchObject({ code: 'RESULT_UNCONFIRMED', status: 0 });
    await vi.advanceTimersByTimeAsync(20_000); await checked;
    expect(fetcher).toHaveBeenCalledTimes(1); expect(fetcher.mock.calls[0][1].headers['Idempotency-Key']).toBe('exact-original-key');
  });
  it('includes a stuck response body in the same read deadline', async () => {
    vi.useFakeTimers(); vi.stubGlobal('fetch', vi.fn(async () => ({ status: 200, ok: true, headers: new Headers(), text: () => new Promise<string>(() => {}) })));
    const { api } = await import('./api'); const checked = expect(api('/me')).rejects.toMatchObject({ code: 'REQUEST_TIMEOUT' });
    await vi.advanceTimersByTimeAsync(20_000); await checked;
  });
  it('reports an aborted in-flight write as unknown, not safe to repeat', async () => {
    const caller = new AbortController(); const fetcher = vi.fn().mockImplementation(() => new Promise<Response>(() => {})); vi.stubGlobal('fetch', fetcher);
    const { api } = await import('./api'); const result = api('/costs', { method: 'POST', key: 'kept', body: {}, signal: caller.signal });
    const checked = expect(result).rejects.toMatchObject({ code: 'RESULT_UNCONFIRMED' }); caller.abort(); await checked;
    expect(fetcher).toHaveBeenCalledTimes(1);
  });
  it('distinguishes pre-send cancellation and does not send anything', async () => {
    const caller = new AbortController(); caller.abort(); const fetcher = vi.fn(); vi.stubGlobal('fetch', fetcher);
    const { api } = await import('./api'); await expect(api('/costs', { method: 'POST', key: 'kept', signal: caller.signal })).rejects.toHaveProperty('name', 'AbortError');
    expect(fetcher).not.toHaveBeenCalled();
  });
  it('releases timed-out refresh singleflight and allows a later explicit read', async () => {
    vi.useFakeTimers(); const fetcher = vi.fn().mockResolvedValueOnce(denied()).mockImplementationOnce(() => new Promise<Response>(() => {}))
      .mockResolvedValueOnce(denied()).mockResolvedValueOnce(ok({ step: 'authenticated' })).mockResolvedValueOnce(ok({ name: 'current' }));
    vi.stubGlobal('fetch', fetcher); const { api, getSessionEpoch } = await import('./api');
    const checked = expect(api('/projects')).rejects.toMatchObject({ code: 'SESSION_REFRESH_TIMEOUT' });
    await vi.advanceTimersByTimeAsync(10_000); await checked; expect(getSessionEpoch()).toBe(0);
    const changed = vi.fn(); window.addEventListener('cp:session-epoch', changed);
    await expect(api('/projects')).resolves.toEqual({ name: 'current' }); expect(changed).toHaveBeenCalledOnce(); expect(getSessionEpoch()).toBe(1);
    expect(fetcher.mock.calls.filter(c => c[0] === '/v1/auth/refresh')).toHaveLength(2);
  });
  it('lets one cancelled read leave a shared refresh without cancelling peers', async () => {
    let refresh!: (response: Response) => void;
    let started!: () => void; const refreshStarted = new Promise<void>(resolve => { started = resolve; });
    const fetcher = vi.fn().mockResolvedValueOnce(denied()).mockImplementationOnce(() => new Promise<Response>(resolve => { refresh = resolve; started(); }))
      .mockResolvedValueOnce(denied()).mockResolvedValueOnce(ok({ name: 'peer-current' }));
    vi.stubGlobal('fetch', fetcher); const { api } = await import('./api'); const caller = new AbortController();
    const first = api('/first', { signal: caller.signal });
    await refreshStarted;
    const second = api('/second'); const cancelled = expect(first).rejects.toHaveProperty('name', 'AbortError'); caller.abort(); await cancelled;
    refresh(ok({ step: 'authenticated' })); await expect(second).resolves.toEqual({ name: 'peer-current' });
    expect(fetcher.mock.calls.filter(c => c[0] === '/v1/auth/refresh')).toHaveLength(1);
  });
});
