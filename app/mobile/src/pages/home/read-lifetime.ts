import { MobileError, Scope, type MobileClient } from '../../platform/session';

export const HOME_READ_TIMEOUT_MS = 30000;
export interface ReadClock {
  now(): number;
  schedule(callback: () => void, milliseconds: number): () => void;
}
export const systemReadClock: ReadClock = {
  now: () => Date.now(),
  schedule: (callback, milliseconds) => {
    const timer = setTimeout(callback, milliseconds);
    return () => clearTimeout(timer);
  },
};
export type ReadClient = Pick<MobileClient, 'request' | 'authenticated' | 'epoch' | 'subscribe'>;
export interface ReadEnvironment {
  client: ReadClient;
  clock?: ReadClock;
  createScope?: () => Scope;
}
export const cancelledRead = () => new MobileError('REQUEST_CANCELLED', '本次读取已取消；可重新核对当前资料。');
export const changedAuthority = () => new MobileError('AUTHORIZATION_CHANGED', '会话或权限已变化；旧资料已收起，请重新核对工作台。');
export function isReadCancellation(error: unknown) {
  return error instanceof MobileError && error.code === 'REQUEST_CANCELLED';
}
export function isAuthorityError(error: unknown) {
  return error instanceof MobileError && (error.status === 401 || error.status === 403 ||
    ['LOGIN_REQUIRED', 'SESSION_CHANGED', 'AUTHORIZATION_CHANGED', 'REAUTHENTICATION_REQUIRED'].includes(error.code));
}

// Settle on cancellation/deadline even when the transport never settles or ignores
// abort. This is GET-only UI ownership, not a retry wrapper or session authority.
export function scopedRead<T>(scope: Scope, read: () => Promise<T>, clock: ReadClock, timeout = HOME_READ_TIMEOUT_MS): Promise<T> {
  if (scope.closed) return Promise.reject(cancelledRead());
  return new Promise<T>((resolve, reject) => {
    let settled = false;
    let release = () => {}, clearTimer = () => {};
    const finish = (complete: () => void) => {
      if (settled) return;
      settled = true;
      release(); clearTimer(); complete();
    };
    release = scope.own(() => finish(() => reject(cancelledRead())));
    if (settled) return;
    const deadline = clock.now() + timeout;
    const expire = () => {
      if (settled) return;
      finish(() => reject(new MobileError('READ_TIMEOUT', '读取已超时；可重新核对当前资料。')));
      scope.close();
    };
    clearTimer = clock.schedule(expire, timeout);
    try {
      void read().then(value => {
        if (clock.now() >= deadline) expire();
        else finish(() => resolve(value));
      }, error => finish(() => reject(error)));
    } catch (error) { finish(() => reject(error)); }
  });
}
