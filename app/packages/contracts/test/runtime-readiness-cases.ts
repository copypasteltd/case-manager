import assert from 'node:assert/strict';
import type { components } from '../src/api';
import { runtimeCapabilities, runtimeReasons, type RuntimeOptions } from '../src/runtime-capabilities';
import { currentRuntimeOptions, runtimeReadBasis } from '../src/runtime-readiness';
import { runtimeOptionsFixture } from './runtime-capabilities-cases';
const id = (n: number) => '00000000-0000-4000-8000-' + String(n).padStart(12, '0');
type MeBasis = Parameters<typeof runtimeReadBasis>[0];
type ConversationBasis = Parameters<typeof runtimeReadBasis>[1];
const me = (): MeBasis => ({ user: { id: id(11), version: 1, display_name: 'Fixture', status: 'active' }, authorization_version: 1, session_expires_at: '2026-12-03T08:00:00Z' });
const conversation = (): ConversationBasis => ({ id: id(12), version: 1, current_revision_id: id(13), context_security_version: 1, state: 'active', type: 'private' });
const asOptions = (v: unknown) => v as RuntimeOptions;
export const runtimeReadinessCases: ReadonlyArray<readonly [string, () => void | Promise<void>]> = [
  ['current options reuse the complete existing summary and preserve all five layers', () => {
    const value = runtimeOptionsFixture(), result = currentRuntimeOptions(value);
    assert.deepEqual(result.summary, runtimeCapabilities(value)); assert.deepEqual(result.options, value);
    assert.equal(result.summary.layers.length, 5);
    for (const label of ['候选与完整目录', '安装与发布启用', 'Provider与broker在线']) assert.match(result.summary.layers.find(x => x.label === label)!.text, /未知/);
  }],
  ['closed options contain every actual profile field but no unrecognized input', () => {
    const value = runtimeOptionsFixture();
    Object.assign(value, { extra: 'private-root' }); Object.assign(value.profiles[0], { extra: 'private-profile', telegram_write_authorized: false });
    const before = JSON.stringify(value), result = currentRuntimeOptions(value).options!;
    assert.notEqual(result, value); assert.notEqual(result.profiles, value.profiles); assert.notEqual(result.profiles[0], value.profiles[0]);
    assert.deepEqual(Object.keys(result).sort(), ['available', 'profiles', 'reason']);
    assert.deepEqual(Object.keys(result.profiles[0]).sort(), ['id', 'skill_id', 'skill_version', 'skill_sha256', 'runtime_version', 'configuration_sha256', 'max_input_tokens', 'max_output_tokens', 'max_tool_calls', 'timeout_seconds', 'telegram_write_authorized'].sort());
    assert.equal(result.profiles[0].telegram_write_authorized, false); result.profiles[0].skill_version = 'changed'; result.profiles.push({ ...result.profiles[0], id: id(2) });
    assert.equal(JSON.stringify(value), before); assert.ok(!('selectedProfile' in result));
  }],
  ['validation accepts existing token and safe integer boundaries without new profile restrictions', () => {
    const value = runtimeOptionsFixture(); Object.assign(value.profiles[0], { skill_id: 'x'.repeat(100), max_tool_calls: Number.MAX_SAFE_INTEGER, telegram_write_authorized: true });
    Object.freeze(value.profiles[0]); Object.freeze(value.profiles); Object.freeze(value);
    assert.deepEqual(currentRuntimeOptions(value).options, value);
    assert.ok(!Object.hasOwn(currentRuntimeOptions(runtimeOptionsFixture()).options!.profiles[0], 'telegram_write_authorized'));
  }],
  ['five known reasons get fixed guidance, never selectable options', () => {
    const guidance = new Set<string>();
    for (const reason of Object.keys(runtimeReasons)) { const value = { available: false, reason, profiles: [] }; const result = currentRuntimeOptions(value);
      assert.equal(result.options, undefined); assert.deepEqual(result.summary, runtimeCapabilities(value)); assert.ok(result.nextSteps.length); guidance.add(result.nextSteps.join('')); assert.ok(Object.isFrozen(result.nextSteps)); }
    assert.equal(guidance.size, 5);
  }],
  ['unknown reasons and errors never become guidance or old configuration', () => {
    const fallback = currentRuntimeOptions({ available: false, reason: null, profiles: [] }).nextSteps;
    for (const reason of ['', '__proto__', 'constructor', 'unknown', 'selectable', 'https://invalid.example/private?token=secret', '<script>raw-private</script>']) {
      const result = currentRuntimeOptions({ available: false, reason, profiles: [] }); assert.equal(result.options, undefined); assert.deepEqual(result.nextSteps, fallback); assert.ok(!result.nextSteps.join('').includes(reason || 'raw-private'));
    }
    const result = currentRuntimeOptions(runtimeOptionsFixture(), new Error('private-exception'));
    assert.ok(!JSON.stringify(result).includes('private-exception')); assert.equal(result.options, undefined);
  }],
  ['finite loading and present-error matrix never exposes stale options', () => {
    const states: Array<RuntimeOptions | undefined> = [runtimeOptionsFixture(), { available: false, reason: 'RUN_NOT_ALLOWED', profiles: [] }, asOptions({ available: true, reason: null, profiles: [] }), undefined];
    for (const value of states) for (const loading of [false, true]) for (const error of [undefined, null, false, 0, '', 'private', {}, new Error('private')]) {
      const result = currentRuntimeOptions(value, error, loading); assert.deepEqual(result.summary, runtimeCapabilities(value, error, loading));
      if (loading || error != null || result.summary.availability !== 'selectable') assert.equal(result.options, undefined); else assert.deepEqual(result.options, value);
    }
  }],
  ['malformed options and duplicate identities cannot pass the composer projection', () => {
    const value = runtimeOptionsFixture(), p = value.profiles[0];
    for (const raw of [null, [], {}, false, { ...value, available: false }, { ...value, reason: 'RUNTIME_UNAVAILABLE' }, { ...value, profiles: [p, p] }, { ...value, profiles: [null] }, { ...value, profiles: [{ ...p, telegram_write_authorized: 'true' }] }]) assert.equal(currentRuntimeOptions(asOptions(raw)).options, undefined);
    for (const key of Object.keys(p)) { const broken = { ...p, [key]: null }; assert.equal(currentRuntimeOptions({ ...value, profiles: [broken] } as unknown as RuntimeOptions).options, undefined); }
  }],
  ['JSON-hostile getters fail closed without exposing exception text', () => {
    const value = Object.defineProperty({}, 'available', { get() { throw new Error('private-getter'); } });
    const result = currentRuntimeOptions(asOptions(value)); assert.equal(result.options, undefined); assert.equal(result.summary.availability, 'unknown'); assert.ok(!JSON.stringify(result).includes('private-getter'));
  }],
  ['all fixed guidance avoids links, paths, configuration writes and unsupported claims', () => {
    const values = [currentRuntimeOptions(), currentRuntimeOptions(undefined, true), currentRuntimeOptions(undefined, undefined, true), currentRuntimeOptions(runtimeOptionsFixture()), ...Object.keys(runtimeReasons).map(reason => currentRuntimeOptions({ available: false, reason, profiles: [] }))];
    for (const result of values) { const text = result.nextSteps.join(''); assert.doesNotMatch(text, /https?:|href|[/\\]|安装成功|Provider离线|MFA已验证|自动|启用配置/); assert.ok(!text.includes(id(1))); }
  }],
  ['public basis is the exact stable ten-fact JSON array, not MFA or a clock gate', () => {
    const m = me(), c = conversation(), expected = [m.user.id, 1, m.session_expires_at, c.id, 1, c.current_revision_id, 1, 'active', 'private', 0];
    assert.equal(runtimeReadBasis(m, c, 0), JSON.stringify(expected)); assert.equal(runtimeReadBasis({ ...m }, { ...c }, 0), JSON.stringify(expected));
    const older = { ...m, session_expires_at: '2001-01-01T00:00:00Z' }; assert.ok(runtimeReadBasis(older, c, 0));
    const full = { ...m, actions: [], mfa_verified_at: null } satisfies components['schemas']['Me']; assert.equal(runtimeReadBasis(full, c, 0), runtimeReadBasis(m, c, 0));
  }],
  ['each of 24 valid single-fact changes invalidates the original basis', () => {
    const m = me(), c = conversation(), original = runtimeReadBasis(m, c, 0);
    const variants: Array<readonly [MeBasis, ConversationBasis, number]> = [];
    for (const n of [21, 22, 23]) { variants.push([{ ...m, user: { ...m.user, id: id(n) } }, c, 0], [m, { ...c, id: id(n) }, 0], [m, { ...c, current_revision_id: id(n) }, 0]); }
    for (const n of [2, 3, 4]) { variants.push([{ ...m, authorization_version: n }, c, 0], [m, { ...c, version: n }, 0], [m, { ...c, context_security_version: n }, 0]); }
    variants.push([{ ...m, session_expires_at: '2026-12-03T08:00:01Z' }, c, 0], [{ ...m, session_expires_at: '2026-12-03T08:00:00+08:00' }, c, 0], [m, { ...c, state: 'archived' }, 0], [m, { ...c, type: 'project' }, 0], [m, { ...c, type: 'telegram' }, 0], [m, c, 1]);
    assert.equal(variants.length, 24); for (const args of variants) { const result = runtimeReadBasis(...args); assert.ok(result); assert.notEqual(result, original); }
  }],
  ['invalid public basis facts are rejected rather than coerced', () => {
    const m = me(), c = conversation();
    for (const raw of [null, [], false, 1, 'https://invalid.example']) { assert.equal(runtimeReadBasis(raw as unknown as MeBasis, c, 0), undefined); assert.equal(runtimeReadBasis(m, raw as unknown as ConversationBasis, 0), undefined); }
    for (const raw of [null, [], {}, 0, 'bad', 'https://invalid.example']) { assert.equal(runtimeReadBasis({ ...m, user: { ...m.user, id: raw } } as unknown as MeBasis, c, 0), undefined); for (const key of ['id', 'current_revision_id']) assert.equal(runtimeReadBasis(m, { ...c, [key]: raw } as ConversationBasis, 0), undefined); }
    for (const raw of [0, -1, 1.5, NaN, Infinity, Number.MAX_SAFE_INTEGER + 1, '1', null]) { assert.equal(runtimeReadBasis({ ...m, authorization_version: raw } as unknown as MeBasis, c, 0), undefined); for (const key of ['version', 'context_security_version']) assert.equal(runtimeReadBasis(m, { ...c, [key]: raw } as ConversationBasis, 0), undefined); }
    for (const raw of [-1, 0.5, NaN, Infinity, Number.MAX_SAFE_INTEGER + 1, '0', null]) assert.equal(runtimeReadBasis(m, c, raw as number), undefined);
    for (const raw of [null, 1, [], '', '2026', 'not-a-date', 'https://invalid.example', '2026-13-32T25:61:61Z', 'x'.repeat(100)]) assert.equal(runtimeReadBasis({ ...m, session_expires_at: raw } as unknown as MeBasis, c, 0), undefined);
    for (const key of ['state', 'type']) for (const raw of [null, 0, [], 'other', 'https://invalid.example']) assert.equal(runtimeReadBasis(m, { ...c, [key]: raw } as ConversationBasis, 0), undefined);
  }],
];
