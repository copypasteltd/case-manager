import assert from 'node:assert/strict';
import { ListReturnMemory, LIST_RETURN_MAX_DEPTH, listStates, listState, listQuery, listReturnMetadata, readListState, type ListKind } from '../src/list-navigation';
export const listNavigationCases: [string, () => void][] = [
  ['all admitted state values roundtrip; normalization is idempotent', () => {
    for (const kind of ['projects', 'requests'] as ListKind[]) for (const state of listStates[kind]) {
      assert.equal(readListState(kind, listQuery(kind, state)), state); assert.equal(listState(kind, listState(kind, state)), state);
    }
  }],
  ['unknown repeated oversized state and prose never become URL metadata', () => {
    for (const kind of ['projects', 'requests'] as ListKind[]) {
      for (const value of [null, undefined, 2, {}, 'secret prose', 'active&title=private', 'x'.repeat(513)]) assert.equal(listState(kind, value), '');
      assert.equal(readListState(kind, 'state=draft&state=draft'), ''); assert.equal(readListState(kind, 'state=draft&x=' + 'x'.repeat(513)), '');
      assert.equal(readListState(kind, 'q=private'), ''); assert.equal(readListState(kind, 'state=draft&q=private'), ''); assert.equal(readListState(kind, 'state=draft&unknown=x'), ''); assert.equal(listQuery(kind, 'private'), '');
    }
    assert.equal(listState('projects', 'approved'), ''); assert.equal(listState('requests', 'active'), '');
    assert.equal(listState('unknown' as ListKind, 'draft'), ''); assert.equal(readListState('__proto__' as ListKind, 'state=draft'), '');
    assert.equal(listReturnMetadata('unknown' as ListKind, { kind: 'unknown', state: '', depth: 1, scroll: 0 }), undefined);
  }],
  ['bounded numeric return metadata roundtrip across the admitted domain', () => {
    for (const kind of ['projects', 'requests'] as ListKind[]) for (const state of listStates[kind]) for (let depth = 1; depth <= LIST_RETURN_MAX_DEPTH; depth++) for (const scroll of [0, 1, 320, 100000]) {
      const value = { kind, state, depth, scroll }; assert.deepEqual(listReturnMetadata(kind, JSON.parse(JSON.stringify(value))), value);
    }
  }],
  ['metadata refuses unknown fields nonintegers negative depth and record cursor caches', () => {
    const value = { kind: 'projects', state: '', depth: 1, scroll: 0 };
    for (const bad of [null, [], { ...value, depth: 0 }, { ...value, depth: 6 }, { ...value, depth: 1.5 }, { ...value, scroll: -1 }, { ...value, scroll: Infinity }, { ...value, scroll: 100001 }, { ...value, cursor: 'opaque' }, { ...value, records: [] }, { ...value, state: 'secret' }, { ...value, kind: 'requests' }]) assert.equal(listReturnMetadata('projects', bad), undefined);
  }],
  ['live owner invalidation clears metadata and defensive copies cannot store business data', () => {
    const memory = new ListReturnMemory(); const value = { kind: 'projects' as const, state: 'active', depth: 2, scroll: 500 };
    memory.save(value); assert.equal(memory.read('projects'), undefined); memory.bind('synthetic-session-user-authA'); memory.save(value);
    const read = memory.read('projects')!; read.scroll = 0; assert.equal(memory.read('projects')?.scroll, 500);
    memory.bind('synthetic-session-user-authA'); assert.ok(memory.read('projects')); memory.bind('synthetic-session-user-authB'); assert.equal(memory.read('projects'), undefined);
    memory.save(value); memory.bind(undefined); assert.equal(memory.read('projects'), undefined); memory.bind('synthetic-session-user-authA'); assert.equal(memory.read('projects'), undefined);
    memory.save(value); memory.forget('projects'); assert.equal(memory.read('projects'), undefined); memory.save(value); memory.clear(); assert.equal(memory.read('projects'), undefined);
  }],
];
