/** Pure navigation/action controllers. No Taro/React dependency; failures never retain platform prose. */
export const NAVIGATION_ERROR = '暂时无法打开页面，请稍后重试。';
export type NavigationMode = 'navigateTo' | 'redirectTo' | 'reLaunch';
export type NavigationResult = { ok: true } | { ok: false; error: string };
export type NavigationAdapter = (url: string, mode: NavigationMode) => unknown;

export class NavigationController {
  private pending = new Map<string, Promise<NavigationResult>>();
  constructor(private readonly adapter: NavigationAdapter) {}
  run(target: string | (() => string), mode: NavigationMode = 'navigateTo'): Promise<NavigationResult> {
    let url: string;
    try {
      url = typeof target === 'function' ? target() : target;
      if (typeof url !== 'string' || !/^\/pages\/[a-z][a-z0-9/-]*(?:\?[^#\r\n]*)?$/.test(url) || url.length > 2048) throw new Error();
    } catch { return Promise.resolve({ ok: false, error: NAVIGATION_ERROR }); }
    const key = mode + ':' + url, existing = this.pending.get(key);
    if (existing) return existing;
    // Defer the platform call until after admission so synchronous platform throws
    // and two clicks in the same turn share precisely the same pending promise.
    const flight = Promise.resolve().then(() => this.adapter(url, mode)).then<NavigationResult, NavigationResult>(
      () => ({ ok: true }), () => ({ ok: false, error: NAVIGATION_ERROR }),
    ).finally(() => { if (this.pending.get(key) === flight) this.pending.delete(key); });
    this.pending.set(key, flight);
    return flight;
  }
}

export type LocalActionState = { busy: boolean; error?: string };
export class LocalActionController {
  private visible = true;
  private revision = 0;
  private flight: Promise<void> | undefined;
  private state: LocalActionState = { busy: false };
  private listeners = new Set<() => void>();
  read = () => this.state;
  subscribe = (listener: () => void) => { this.listeners.add(listener); return () => { this.listeners.delete(listener); }; };
  private publish(state: LocalActionState) { this.state = state; for (const listener of this.listeners) listener(); }
  show() { this.visible = true; this.revision++; this.publish({ busy: !!this.flight }); }
  hide() { this.visible = false; this.revision++; this.publish({ busy: false }); }
  run(action: () => unknown): Promise<void> {
    if (!this.visible) return Promise.resolve();
    if (this.flight) return this.flight;
    const revision = this.revision;
    this.publish({ busy: true });
    const failed = () => { if (this.visible && revision === this.revision) this.publish({ busy: true, error: NAVIGATION_ERROR }); };
    const flight = Promise.resolve().then(action).then(value => {
      if (value && typeof value === 'object' && 'ok' in value && value.ok === false) failed();
    }, failed).finally(() => {
      if (this.flight === flight) this.flight = undefined;
      if (this.visible) this.publish({ busy: false, ...(revision === this.revision && this.state.error ? { error: NAVIGATION_ERROR } : {}) });
    });
    this.flight = flight;
    return flight;
  }
}
