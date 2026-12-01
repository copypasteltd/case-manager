// Functional request lifetimes, not retry or network-performance policy.
export const JSON_REQUEST_TIMEOUT_MS = 20_000;
export const SESSION_REFRESH_TIMEOUT_MS = 10_000;

export class RequestDeadlineError extends Error {
  constructor() { super("REQUEST_DEADLINE_EXCEEDED"); this.name = "RequestDeadlineError"; }
}

function cancellation(signal: AbortSignal): unknown {
  return signal.reason ?? new DOMException("Request cancelled", "AbortError");
}

// Race explicitly as well as aborting transport: a non-compliant/native wire or
// a delayed body must not retain the UI indefinitely. The operation has no retry.
export function withinDeadline<T>(operation: (signal: AbortSignal) => Promise<T>, options: { signal?: AbortSignal; timeoutMs?: number } = {}): Promise<T> {
  const timeout = options.timeoutMs ?? JSON_REQUEST_TIMEOUT_MS;
  if (!Number.isInteger(timeout) || timeout < 1 || timeout > 120_000) return Promise.reject(new Error("Invalid bounded request lifetime"));
  if (options.signal?.aborted) return Promise.reject(cancellation(options.signal));
  const controller = new AbortController();
  return new Promise<T>((resolve, reject) => {
    let done = false;
    let timer: ReturnType<typeof setTimeout> | undefined;
    const cleanup = () => { if (timer !== undefined) clearTimeout(timer); options.signal?.removeEventListener("abort", aborted); };
    const finish = (success: boolean, value: unknown) => {
      if (done) return; done = true; cleanup();
      if (success) resolve(value as T); else reject(value);
    };
    const aborted = () => {
      const error = cancellation(options.signal!);
      finish(false, error); controller.abort(error);
    };
    options.signal?.addEventListener("abort", aborted, { once: true });
    if (options.signal?.aborted) { aborted(); return; }
    timer = setTimeout(() => { const error = new RequestDeadlineError(); finish(false, error); controller.abort(error); }, timeout);
    try { void Promise.resolve(operation(controller.signal)).then(value => finish(true, value), error => finish(false, error)); }
    catch (error) { finish(false, error); }
  });
}

// A caller may stop awaiting a shared flight without cancelling its peers.
export function awaitWithCancellation<T>(flight: Promise<T>, signal?: AbortSignal): Promise<T> {
  if (!signal) return flight;
  if (signal.aborted) { void flight.catch(() => {}); return Promise.reject(cancellation(signal)); }
  return new Promise<T>((resolve, reject) => {
    let done = false;
    const finish = (success: boolean, value: unknown) => {
      if (done) return; done = true; signal.removeEventListener("abort", aborted);
      if (success) resolve(value as T); else reject(value);
    };
    const aborted = () => finish(false, cancellation(signal));
    signal.addEventListener("abort", aborted, { once: true });
    if (signal.aborted) { aborted(); return; }
    void flight.then(value => finish(true, value), error => finish(false, error));
  });
}
