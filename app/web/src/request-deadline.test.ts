import { afterEach, describe, expect, it, vi } from 'vitest';
import { awaitWithCancellation, withinDeadline, RequestDeadlineError } from './request-deadline';
afterEach(() => { vi.useRealTimers(); });

describe('bounded functional lifetime without implicit retry', () => {
  it('ends a non-compliant never-settling transport and aborts it once', async () => {
    vi.useFakeTimers(); let signal!: AbortSignal; let calls = 0;
    const work = withinDeadline(s => { signal = s; calls++; return new Promise<never>(() => {}); }, { timeoutMs: 30 });
    const observed = expect(work).rejects.toBeInstanceOf(RequestDeadlineError);
    await vi.advanceTimersByTimeAsync(30); await observed;
    expect(signal.aborted).toBe(true); expect(calls).toBe(1); expect(vi.getTimerCount()).toBe(0);
  });
  it('does not start transport for an already cancelled caller', async () => {
    const caller = new AbortController(); caller.abort(); const operation = vi.fn();
    await expect(withinDeadline(operation, { signal: caller.signal })).rejects.toHaveProperty('name', 'AbortError');
    expect(operation).not.toHaveBeenCalled();
  });
  it('cleans its timeout on success and on synchronous failure', async () => {
    vi.useFakeTimers();
    await expect(withinDeadline(async () => 42, { timeoutMs: 50 })).resolves.toBe(42);
    await expect(withinDeadline(() => { throw new Error('controlled'); }, { timeoutMs: 50 })).rejects.toThrow('controlled');
    expect(vi.getTimerCount()).toBe(0);
  });
  it('does not cancel another caller of a shared flight', async () => {
    const caller = new AbortController(); let settle!: (value: number) => void;
    const flight = new Promise<number>(resolve => { settle = resolve; });
    const a = awaitWithCancellation(flight, caller.signal), b = awaitWithCancellation(flight);
    const observed = expect(a).rejects.toHaveProperty('name', 'AbortError'); caller.abort(); await observed;
    settle(8); await expect(b).resolves.toBe(8);
  });
  it('ignores late completion after expiration', async () => {
    vi.useFakeTimers(); let settle!: (value: string) => void;
    const work = withinDeadline(() => new Promise<string>(resolve => { settle = resolve; }), { timeoutMs: 20 });
    const seen: unknown[] = []; void work.then(v => seen.push(v), e => seen.push(e));
    await vi.advanceTimersByTimeAsync(20); settle('stale'); await Promise.resolve();
    expect(seen).toHaveLength(1); expect(seen[0]).toBeInstanceOf(RequestDeadlineError);
  });
});
