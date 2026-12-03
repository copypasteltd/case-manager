import { useEffect, useRef, useState, useSyncExternalStore } from 'react';
import { currentRuntimeOptions } from '@copypaste/contracts/runtime-readiness';
import type { RuntimeOptions } from '@copypaste/contracts/runtime-capabilities';
import { Scope } from '../../platform/session';
import { client } from '../../platform/taro';

type ReadIdentity = { path: string; basis: string | undefined; epoch: number; revision: number; scope?: Scope };
type Snapshot = { identity: ReadIdentity; value?: RuntimeOptions; error?: unknown; loading: boolean };

/** Only this runtime-options read owns this lifetime; no polling or command replay. */
export function useRuntimeOptions(path: string, basis: string | undefined) {
  const epoch = useSyncExternalStore(client.subscribe, () => client.epoch, () => client.epoch);
  const [revision, setRevision] = useState(0), [snapshot, setSnapshot] = useState<Snapshot>();
  const current = useRef<ReadIdentity>();
  if (!current.current || current.current.path !== path || current.current.basis !== basis || current.current.epoch !== epoch || current.current.revision !== revision) {
    current.current = { path, basis, epoch, revision };
  }
  const identity = current.current;
  // Captured callbacks must not become current again on a same-basis manual retry.
  const isCurrent = () => current.current === identity && client.epoch === identity.epoch && !!identity.basis && !!identity.scope && !identity.scope.closed;
  useEffect(() => {
    const scope = new Scope(); identity.scope = scope;
    const active = () => current.current === identity && client.epoch === identity.epoch && !scope.closed;
    if (path && basis && active()) {
      setSnapshot({ identity, loading: true });
      void client.request<RuntimeOptions>(path, { scope }).then(value => {
        if (active()) setSnapshot({ identity, value, loading: false });
      }).catch(error => { if (active()) setSnapshot({ identity, error, loading: false }); });
    }
    return () => { scope.close(); };
  }, [identity]);
  const active = isCurrent() && snapshot?.identity === identity ? snapshot : undefined;
  const loading = !!path && !!basis && (!active || active.loading);
  const error = active?.error;
  const projection = currentRuntimeOptions(active?.value, error, loading);
  const reload = () => {
    if (current.current !== identity || client.epoch !== identity.epoch) return;
    current.current = undefined; identity.scope?.close(); setRevision(value => value + 1);
  };
  return { value: projection.options, summary: projection.summary, nextSteps: projection.nextSteps, error, loading, reload, isCurrent };
}
