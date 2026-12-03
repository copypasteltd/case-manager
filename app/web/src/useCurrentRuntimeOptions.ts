import { useEffect, useRef } from 'react';
import { useQuery } from '@tanstack/react-query';
import { currentRuntimeOptions, runtimeReadBasis } from '@copypaste/contracts/runtime-readiness';
import { api, getSessionEpoch, type Me, type Schemas } from './api';

/** Current read eligibility only; it neither selects a task nor authorizes a write. */
export function useCurrentRuntimeOptions(me: Me, conversation: Schemas['Conversation']) {
  const epoch = getSessionEpoch(), basis = runtimeReadBasis(me, conversation, epoch);
  const runtimeQuery = useQuery({
    queryKey: ['conversation-runtime', basis],
    queryFn: ({ signal }) => api<Schemas['RuntimeOptions']>('/conversations/' + conversation.id + '/runtime-options', { signal }),
    enabled: Boolean(basis), gcTime: 0, retry: false, refetchInterval: 5000, staleTime: 0,
  });
  const loading = runtimeQuery.isFetching || runtimeQuery.isPending || !basis;
  const readiness = currentRuntimeOptions(runtimeQuery.data, runtimeQuery.error, loading);
  const latest = useRef({ basis, epoch, loading, error: runtimeQuery.error, options: readiness.options, token: {}, updated: runtimeQuery.dataUpdatedAt });
  const previous = latest.current;
  const token = previous.basis !== basis || previous.loading !== loading || previous.error !== runtimeQuery.error || previous.updated !== runtimeQuery.dataUpdatedAt ? {} : previous.token;
  latest.current = { basis, epoch, loading, error: runtimeQuery.error, options: readiness.options, token, updated: runtimeQuery.dataUpdatedAt };
  useEffect(() => () => { latest.current = { ...latest.current, basis: undefined, options: undefined }; }, []);
  function sameBasis() {
    return !!basis && latest.current.basis === basis && latest.current.token === token && latest.current.epoch === epoch
      && getSessionEpoch() === epoch && runtimeReadBasis(me, conversation, getSessionEpoch()) === basis;
  }
  function currentRead(profileID?: string) {
    const current = latest.current;
    if (!sameBasis() || current.loading || current.error != null || !current.options
      || profileID !== undefined && !current.options.profiles.some(profile => profile.id === profileID)) return undefined;
    return current.options;
  }
  return { ...runtimeQuery, data: readiness.options, readiness, loading, currentRead,
    retryCurrent: () => { if (sameBasis()) { latest.current = { ...latest.current, token: {}, loading: true, options: undefined }; void runtimeQuery.refetch(); } },
  };
}
