import assert from 'node:assert/strict';
import { runtimeCapabilities, runtimeReasons, runtimeReasonText, type RuntimeOptions } from '../src/runtime-capabilities';
const id = (n: number) => '00000000-0000-4000-8000-' + String(n).padStart(12, '0');
export const runtimeOptionsFixture = (): RuntimeOptions => ({ available: true, reason: null, profiles: [{ id: id(1), skill_id: 'file-update', skill_version: '1.7.0', skill_sha256: 'a'.repeat(64), runtime_version: '1.0.0', configuration_sha256: 'b'.repeat(64), max_input_tokens: 1000, max_output_tokens: 500, max_tool_calls: 10, timeout_seconds: 60 }] });
export const runtimeCapabilitiesCases: ReadonlyArray<readonly [string, () => void | Promise<void>]> = [
  ['five known reasons have fixed safe copy without installation or health inference', () => {
    assert.equal(Object.keys(runtimeReasons).length, 5);
    for (const key of Object.keys(runtimeReasons)) {
      const value = runtimeCapabilities({ available: false, reason: key, profiles: [] });
      assert.equal(value.availability, 'unavailable');
      assert.equal(value.message, runtimeReasonText(key));
      assert.deepEqual(value.profileIDs, []);
    }
    assert.doesNotMatch(runtimeReasonText('RUNTIME_UNAVAILABLE'), /暂未启用|服务离线|安装失败/);
  }],
  ['unknown reasons never echo arbitrary raw text or exception details', () => {
    for (const reason of [null, '', '__proto__', 'constructor', 'secret=https://invalid.example/?token=private', '<script>bad</script>']) {
      const text = runtimeReasonText(reason);
      assert.match(text, /尚未识别/);
      if (reason) assert.ok(!text.includes(reason));
    }
    assert.ok(!JSON.stringify(runtimeCapabilities(undefined, new Error('private-exception'))).includes('private-exception'));
  }],
  ['valid current options prove only interface selectability, all external layers stay unknown', () => {
    const result = runtimeCapabilities(runtimeOptionsFixture());
    assert.equal(result.availability, 'selectable');
    assert.deepEqual(result.profileIDs, [id(1)]);
    for (const label of ['候选与完整目录', '安装与发布启用', 'Provider与broker在线']) assert.match(result.layers.find(x => x.label === label)!.text, /未知/);
    assert.match(result.message, /当前接口/);
  }],
  ['loading and error never retain a previously selectable configuration', () => {
    const value = runtimeOptionsFixture();
    for (const result of [runtimeCapabilities(value, undefined, true), runtimeCapabilities(value, new Error('private')), runtimeCapabilities()]) {
      assert.equal(result.availability, 'unknown'); assert.deepEqual(result.profileIDs, []);
    }
  }],
  ['false availability with profiles and contradictory success reason are malformed, not available', () => {
    const value = runtimeOptionsFixture();
    for (const patch of [{ available: false }, { reason: 'RUNTIME_UNAVAILABLE' }, { profiles: [] }, { available: 'true' }, { profiles: null }, { reason: undefined }]) {
      const result = runtimeCapabilities({ ...value, ...patch } as unknown as RuntimeOptions);
      assert.equal(result.availability, 'unknown'); assert.deepEqual(result.profileIDs, []);
    }
  }],
  ['malformed profiles and duplicate identities cannot establish selectable capability', () => {
    const value = runtimeOptionsFixture(), p = value.profiles[0];
    for (const profiles of [[{ ...p, id: 'bad' }], [{ ...p, skill_sha256: 'bad' }], [{ ...p, max_tool_calls: 0 }], [{ ...p, runtime_version: '<raw>' }], [p, p], [null]]) assert.equal(runtimeCapabilities({ ...value, profiles } as unknown as RuntimeOptions).availability, 'unknown');
    for (const value of [null, [], {}, false]) assert.equal(runtimeCapabilities(value as unknown as RuntimeOptions).availability, 'unknown');
  }],
  ['projection does not mutate supplied options or select a profile', () => {
    const value = runtimeOptionsFixture(), before = JSON.stringify(value);
    Object.freeze(value.profiles[0]); Object.freeze(value.profiles); Object.freeze(value);
    const result = runtimeCapabilities(value);
    assert.equal(JSON.stringify(value), before);
    assert.ok(!('selectedProfile' in result));
  }],
];
