import { describe, expect, expectTypeOf, it } from 'vitest';
import { exportStates, type ReportExport } from '@copypaste/contracts/finance-reports';
import { reportExportPresentation, type ReportExportTone } from '@copypaste/contracts/report-export-presentation';

const tones = { queued: 'neutral', running: 'info', retry_wait: 'warning', succeeded: 'info', dead: 'danger', cancelled: 'muted', expired: 'muted' } satisfies Record<ReportExport['state'], ReportExportTone>;
const states = Object.keys(tones) as ReportExport['state'][];
const fallback = { label: '状态待核对', tone: 'muted', description: '请重新读取当前任务；状态说明不授予下载或取消权限。' };

describe('closed report-export display contract', () => {
  it('accepts state only and returns exactly three readonly display fields', () => {
    expectTypeOf<Parameters<typeof reportExportPresentation>>().toEqualTypeOf<[state: unknown]>();
    expectTypeOf<ReturnType<typeof reportExportPresentation>>().toEqualTypeOf<Readonly<{ label: string; tone: ReportExportTone; description: string }>>();
    expectTypeOf<ReportExportTone>().toEqualTypeOf<'neutral' | 'info' | 'warning' | 'danger' | 'muted'>();
    expect(reportExportPresentation.length).toBe(1);
    expect(Object.keys(exportStates).sort()).toEqual(states.slice().sort());
    expect(states).toHaveLength(7);
  });
  for (const state of states) it('preserves existing label and Chinese explanation for ' + state, () => {
    const view = reportExportPresentation(state);
    expect(Object.keys(view).sort()).toEqual(['description', 'label', 'tone']);
    expect(view.label).toBe(exportStates[state]);
    expect(view.tone).toBe(tones[state]);
    for (const value of Object.values(view)) expect(typeof value).toBe('string');
    expect(view.label).toMatch(/[一-鿿]/);
    expect(view.description).toMatch(/[一-鿿]/);
    expect(view.description.length).toBeGreaterThan(0);
    expect(view.description.length).toBeLessThanOrEqual(100);
    expect(view.description).not.toMatch(/[a-z]/i);
  });
  it('describes generation, background waiting and terminal semantics without business approval', () => {
    expect(reportExportPresentation('queued').description).toContain('尚未生成文件');
    expect(reportExportPresentation('running').description).toContain('正在生成');
    expect(reportExportPresentation('retry_wait').description).toMatch(/等待后台重试.*尚未生成文件/);
    expect(reportExportPresentation('succeeded').description).toContain('文件已生成');
    expect(reportExportPresentation('succeeded').description).toContain('不代表业务审核通过');
    expect(reportExportPresentation('succeeded').description).toContain('下载仍取决于当前权限与有效期');
    expect(reportExportPresentation('dead').description).toContain('生成失败');
    expect(reportExportPresentation('cancelled').description).toContain('已取消');
    expect(reportExportPresentation('cancelled').description).toContain('不代表删除业务资料');
    expect(reportExportPresentation('expired').description).toMatch(/已过有效期.*不能再下载/);
  });
  it('uses one bounded generic fallback for all non-string types and inherited names', () => {
    const unknowns: unknown[] = [undefined, null, true, false, 0, -0, 1, NaN, Infinity, -Infinity, 0n, 1n, Symbol('succeeded'), {}, [], () => 'succeeded', Object.create(null), new String('succeeded'), new Number(1), '', 'constructor', '__proto__', 'toString', 'valueOf', 'hasOwnProperty', 'prototype'];
    const generic = reportExportPresentation(undefined);
    expect(generic).toEqual(fallback);
    for (const state of unknowns) expect(reportExportPresentation(state)).toBe(generic);
    for (const state of states) for (const value of [state.toUpperCase(), ' ' + state, state + ' ', state + '\0']) expect(reportExportPresentation(value)).toBe(generic);
    expect(generic.description.length).toBeLessThanOrEqual(100);
    expect(JSON.stringify(generic)).not.toContain('succeeded');
  });
  it('never coerces objects, reads record fields/getters or inspects hostile prototypes', () => {
    let calls = 0;
    const trap = () => { calls++; throw new Error('must not execute'); };
    const hostile = Object.create({ toString: trap }, { state: { get: trap }, status: { get: trap }, toString: { get: trap }, valueOf: { get: trap }, [Symbol.toPrimitive]: { get: trap } });
    const proxy = new Proxy({}, { get: trap, ownKeys: trap, getOwnPropertyDescriptor: trap, getPrototypeOf: trap });
    const revoked = Proxy.revocable({}, {}); revoked.revoke();
    for (const value of [hostile, proxy, revoked.proxy, Object.create(hostile)]) expect(reportExportPresentation(value)).toEqual(fallback);
    expect(calls).toBe(0);
  });
  it('closes deterministic generated unknown strings without echoing any input', () => {
    const generic = reportExportPresentation('');
    for (let index = 0; index < 256; index++) {
      const state = 'unrecognized-' + index.toString(36) + String.fromCharCode(index) + '-succeeded';
      expect(reportExportPresentation(state)).toBe(generic);
      expect(JSON.stringify(generic)).not.toContain(state);
    }
  });
  it('freezes every returned object so alias mutation cannot poison later reads', () => {
    for (const state of [...states, 'unknown']) {
      const view = reportExportPresentation(state), before = { ...view };
      expect(Object.isFrozen(view)).toBe(true);
      for (const name of ['label', 'tone', 'description']) {
        expect(Reflect.set(view, name, 'poisoned')).toBe(false);
        expect(Reflect.deleteProperty(view, name)).toBe(false);
        expect(Reflect.defineProperty(view, name, { value: 'poisoned' })).toBe(false);
      }
      expect(Reflect.set(view, 'can_download', true)).toBe(false);
      expect(Reflect.setPrototypeOf(view, null)).toBe(false);
      expect(view).toEqual(before);
      expect(reportExportPresentation(state)).toBe(view);
      expect(reportExportPresentation(state)).toEqual(before);
    }
  });
  it('never computes capabilities for any of the four caller capability combinations', () => {
    for (const state of [...states, 'unknown']) for (let mask = 0; mask < 4; mask++) {
      const record = { state, can_download: Boolean(mask & 1), can_cancel: Boolean(mask & 2) }, before = { ...record };
      const view = reportExportPresentation(record.state);
      expect(view).toBe(reportExportPresentation(state));
      expect(Object.keys(view).sort()).toEqual(['description', 'label', 'tone']);
      expect(record).toEqual(before);
      expect(reportExportPresentation(record)).toEqual(fallback);
    }
  });
});
