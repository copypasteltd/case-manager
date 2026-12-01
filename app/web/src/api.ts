import type { components } from '@copypaste/contracts';
import { awaitWithCancellation, withinDeadline, RequestDeadlineError, SESSION_REFRESH_TIMEOUT_MS } from './request-deadline';

export type Schemas = components['schemas'];
export type Project = Schemas['Project'];
export type Task = Schemas['Task'];
export type Me = Schemas['Me'];
type Meta = Schemas['Meta'];
export type Page<T> = { items: T[]; next_cursor: string | null };
export class ApiError extends Error {
  constructor(readonly status: number, readonly code: string, message: string, readonly requestID: string, readonly details: Schemas['Error']['error']['details'] = []) { super(message); }
}
function csrf(): string {
  const value = document.cookie.split('; ').find(item => item.startsWith('cp_csrf='));
  return value ? decodeURIComponent(value.slice('cp_csrf='.length)) : '';
}
let refreshInProgress: Promise<boolean> | null = null;
let sessionEpoch = 0;
export function getSessionEpoch(): number { return sessionEpoch; }
async function refreshSession(): Promise<boolean> {
  if (!refreshInProgress) {
    refreshInProgress = withinDeadline(async signal => {
      const result = await fetch('/v1/auth/refresh', { method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': csrf() }, body: '{}', signal });
      // Finish the body within the same lifetime; never leave an unbounded body.
      await result.arrayBuffer();
      return result.ok;
    }, { timeoutMs: SESSION_REFRESH_TIMEOUT_MS }).then(ok => {
      if (ok) { sessionEpoch++; window.dispatchEvent(new Event('cp:session-epoch')); }
      return ok;
    }).catch(error => {
      if (error instanceof RequestDeadlineError) throw new ApiError(0, 'SESSION_REFRESH_TIMEOUT', '验证会话超时，请重新核对连接；尚未重发业务操作。', '');
      return false;
    }).finally(() => { refreshInProgress = null; });
  }
  return refreshInProgress;
}
export async function api<T>(path: string, options: { method?: 'GET' | 'POST' | 'PATCH'; body?: unknown; key?: string; signal?: AbortSignal } = {}, retried = false): Promise<T> {
  const method = options.method ?? 'GET';
  const sentEpoch = sessionEpoch;
  const headers: Record<string, string> = {};
  if (method !== 'GET') {
    headers['Content-Type'] = 'application/json'; headers['X-CSRF-Token'] = csrf();
    if (!path.startsWith('/auth/')) headers['Idempotency-Key'] = options.key ?? crypto.randomUUID();
  }
  if (options.signal?.aborted) options.signal.throwIfAborted();
  let response: Response, raw: string;
  let dispatched = false;
  try {
    ({ response, raw } = await withinDeadline(async signal => {
      dispatched = true;
      const response = await fetch('/v1' + path, { method, credentials: 'same-origin', headers, body: method === 'GET' ? undefined : JSON.stringify(options.body ?? {}), signal });
      return { response, raw: await response.text() };
    }, { signal: options.signal }));
  } catch (error) {
    if (method === 'GET' && options.signal?.aborted) options.signal.throwIfAborted();
    if (method === 'GET' && error instanceof DOMException && error.name === 'AbortError') throw error;
    if (method === 'GET' && error instanceof RequestDeadlineError) throw new ApiError(0, 'REQUEST_TIMEOUT', '读取超时，请重新核对当前资料。', '');
    if (!dispatched && options.signal?.aborted) options.signal.throwIfAborted();
    throw new ApiError(0, 'RESULT_UNCONFIRMED', method === 'GET' ? '无法连接服务，请稍后重试。' : '请求中断或超时，操作结果尚未确认。请保留原来源标识并核对，勿重复登记。', '');
  }
  if (response.status === 401 && !retried && !path.startsWith('/auth/') && method === 'GET' &&
    (sessionEpoch !== sentEpoch || await awaitWithCancellation(refreshSession(), options.signal))) return api<T>(path, options, true);
  let value: { data?: T; meta?: Meta; error?: Schemas['Error']['error'] };
  try { value = JSON.parse(raw); } catch { throw new ApiError(response.status, 'INVALID_RESPONSE', '服务响应异常，请保留请求编号。', response.headers.get('X-Request-ID') ?? ''); }
  if (!response.ok || value.error) {
    if (response.status === 401 && !path.startsWith('/auth/')) window.dispatchEvent(new Event('cp:session-expired'));
    throw new ApiError(response.status, value.error?.code ?? 'REQUEST_FAILED', value.error?.message ?? '操作未能完成。', value.meta?.request_id ?? '', value.error?.details);
  }
  return value.data as T;
}

let downloadSessionInProgress: Promise<void> | null = null;
// Refresh between ranges with enough life for the proxy's maximum two-minute
// request. A shared promise avoids rotating one device under another download.
export async function ensureDownloadSession(signal?: AbortSignal): Promise<void> {
  if (!downloadSessionInProgress) {
    downloadSessionInProgress = (async () => {
      const current = await api<Me>('/me');
      const expiry = Date.parse(current.session_expires_at);
      if (!Number.isFinite(expiry)) throw new ApiError(500, 'SESSION_EXPIRY_INVALID', '暂时无法确认下载会话，请重新登录。', '');
      if (expiry <= Date.now() + 3 * 60_000) {
        if (!await refreshSession()) {
          window.dispatchEvent(new Event('cp:session-expired'));
          throw new ApiError(401, 'UNAUTHENTICATED', '会话已到期，请重新登录后下载。', '');
        }
        await api<Me>('/me');
      }
    })().finally(() => { downloadSessionInProgress = null; });
  }
  await awaitWithCancellation(downloadSessionInProgress, signal);
  signal?.throwIfAborted();
}
