import test from 'node:test';
import assert from 'node:assert/strict';
import { nativeStatusSemantics, statusSemantics, type StatusKind, type StatusTarget } from './status-semantics';

for (const kind of ['status', 'alert'] as const) {
  const live = kind === 'alert' ? 'assertive' : 'polite';
  test('exact feedback properties for ' + kind + ' across H5, mini and RN', () => {
    assert.deepEqual(statusSemantics('h5', kind), { role: kind, 'aria-live': live, 'aria-atomic': true });
    assert.deepEqual(statusSemantics('mini', kind), { ariaRole: kind });
    assert.deepEqual(statusSemantics('rn', kind), kind === 'alert' ? { accessibilityRole: 'alert', accessibilityLiveRegion: live } : { accessibilityLiveRegion: live });
  });
}
test('unknown runtime targets and kinds invent no semantics', () => {
  for (const target of ['', 'android', 'web', undefined, null]) assert.deepEqual(statusSemantics(target as StatusTarget, 'status'), {});
  for (const kind of ['', 'button', 'region', undefined]) assert.deepEqual(statusSemantics('rn', kind as StatusKind), {});
});
test('RN bridges only reviewed mini feedback roles and preserves explicit role/live values', () => {
  assert.deepEqual(nativeStatusSemantics({ ariaRole: 'status' }), { accessibilityLiveRegion: 'polite' });
  assert.deepEqual(nativeStatusSemantics({ accessibilityRole: 'status' }), { accessibilityLiveRegion: 'polite' });
  assert.deepEqual(nativeStatusSemantics({ ariaRole: 'status', accessibilityRole: 'alert' }), { accessibilityRole: 'alert', accessibilityLiveRegion: 'assertive' });
  assert.deepEqual(nativeStatusSemantics({ ariaRole: 'alert' }), { accessibilityRole: 'alert', accessibilityLiveRegion: 'assertive' });
  for (const ariaRole of ['button', 'region', 'heading', 'unknown']) assert.deepEqual(nativeStatusSemantics({ ariaRole }), {});
  assert.deepEqual(nativeStatusSemantics({ ariaRole: 'status', accessibilityRole: 'button', accessibilityLiveRegion: 'none' }), { accessibilityRole: 'button', accessibilityLiveRegion: 'none' });
  assert.deepEqual(nativeStatusSemantics({ ariaRole: 'alert', accessibilityRole: 'header', accessibilityLiveRegion: 'polite' }), { accessibilityRole: 'header', accessibilityLiveRegion: 'polite' });
  assert.deepEqual(nativeStatusSemantics({ accessibilityRole: 'alert', accessibilityLiveRegion: 'assertive' }), { accessibilityRole: 'alert', accessibilityLiveRegion: 'assertive' });
});
