const test = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const { createRequire } = require('node:module');
const babel = require('@babel/core');
process.env.TARO_ENV = 'rn';
const support = createRequire(require.resolve('@tarojs/rn-supporter'));
function transform(source, filename) {
  return babel.transformSync(source, {
    filename, configFile: false, babelrc: false,
    presets: [['taro', { framework: 'react', ts: true }]],
    plugins: [require.resolve('./babel-primitives.cjs'), support.resolve('babel-plugin-transform-react-jsx-to-rn-stylesheet')],
  }).code;
}
test('native platform conversion preserves dynamic classes and changes the actual primitives before the generic RN style plugin', () => {
  const code = transform("import { Text, View } from '@tarojs/components'; export const A = ({tone}) => <View className='cp-panel'><Text className={'cp-state '+tone}>资料</Text></View>", path.resolve(__dirname, '../src/pages/home/example.tsx'));
  assert.match(code, /primitives\.rn/); assert.match(code, /cpClass:\s*['"]cp-panel/);
  assert.match(code, /cpClass:\s*['"]cp-state /); assert.doesNotMatch(code, /components-rn\/dist\/components\/(Text|View)/);
});
test('custom controls retain their classes and external packages keep their own primitives', () => {
  const own = transform("import { Button } from './components'; export const A=()=> <Button className='cp-button cp-primary'>保存</Button>", path.resolve(__dirname, '../src/platform/example.tsx'));
  assert.match(own, /cpClass:\s*['"]cp-button cp-primary/);
  const external = transform("import { Text } from '@tarojs/components'; export const A=()=> <Text>外部组件</Text>", path.resolve(__dirname, '../../node_modules/example/index.tsx'));
  assert.doesNotMatch(external, /primitives\.rn/);
});

// Source consumer contract only; this neither builds Android JS nor runs an APK.
test('native page ScrollView captures and gates exact numeric restoration through the shared Page provider', () => {
  const fs = require('node:fs');
  const primitives = fs.readFileSync(path.resolve(__dirname, '../src/platform/primitives.rn.tsx'), 'utf8');
  const ui = fs.readFileSync(path.resolve(__dirname, '../src/ui.tsx'), 'utf8');
  const parse = source => babel.parseSync(source, { configFile: false, babelrc: false, sourceType: 'module', parserOpts: { plugins: ['typescript', 'jsx'] } });
  const nodes = [];
  function visit(value) { if (!value || typeof value !== 'object') return; if (Array.isArray(value)) { for (const child of value) visit(child); return; } if (value.type) nodes.push(value); for (const [key, child] of Object.entries(value)) if (!['loc','start','end','extra','tokens','comments'].includes(key)) visit(child); }
  visit(parse(primitives));
  const scroll = nodes.find(node => node.type === 'JSXOpeningElement' && node.name.type === 'JSXIdentifier' && node.name.name === 'ScrollView');
  assert.ok(scroll);
  const attrs = scroll.attributes.filter(node => node.type === 'JSXAttribute').map(node => node.name.name);
  for (const name of ['ref','onScroll','onLayout','onContentSizeChange']) assert.ok(attrs.includes(name), name);
  const calls = nodes.filter(node => ['CallExpression','OptionalCallExpression'].includes(node.type) && ['MemberExpression','OptionalMemberExpression'].includes(node.callee.type)).map(node => node.callee.property.name);
  for (const name of ['scrollTo','canRestore','onRestored','onScroll']) assert.ok(calls.includes(name), name);
  assert.match(primitives, /y:\s*boundedScroll\(request\.top\)/);
  nodes.length = 0; visit(parse(ui));
  const provider = nodes.find(node => node.type === 'JSXOpeningElement' && node.name.type === 'JSXMemberExpression' && node.name.object.name === 'NativeScrollContext' && node.name.property.name === 'Provider');
  assert.ok(provider);
  const value = provider.attributes.find(node => node.type === 'JSXAttribute' && node.name.name === 'value');
  assert.equal(value.value.expression.name, 'scroll');
});

test('native Babel transform retains reviewed feedback props on the actual replacement Text and View', () => {
  const code = transform("import { Text, View } from '@tarojs/components'; export const A=()=> <View accessibilityRole='alert' accessibilityLiveRegion='assertive'><Text ariaRole='status' accessibilityLiveRegion='polite'>读取</Text></View>", path.resolve(__dirname, '../src/pages/reports/feedback.tsx'));
  const ast = babel.parseSync(code, { configFile: false, babelrc: false }), names = [], imports = [];
  function visit(node) { if (!node || typeof node !== 'object') return; if (Array.isArray(node)) return node.forEach(visit); if (node.type === 'ObjectProperty') names.push(node.key.name ?? node.key.value); if (node.type === 'StringLiteral') imports.push(node.value); for (const [key, value] of Object.entries(node)) if (!['loc', 'start', 'end'].includes(key)) visit(value); }
  visit(ast);
  assert.ok(imports.some(value => value.includes('primitives.rn')));
  for (const name of ['accessibilityRole', 'accessibilityLiveRegion', 'ariaRole']) assert.ok(names.includes(name), name);
});

// Executable source-AST fixtures with primitive stubs; not a device/APK test.
const fs = require('node:fs');
const taroPreset = createRequire(require.resolve('babel-preset-taro'));
function declarations(file, names, bindings = {}) {
  const filename = path.resolve(__dirname, '../src', file), source = fs.readFileSync(filename, 'utf8');
  const ast = babel.parseSync(source, { filename, configFile: false, babelrc: false, sourceType: 'module', parserOpts: { plugins: ['typescript', 'jsx'] } });
  ast.program.body = ast.program.body.map(node => node.type === 'ExportNamedDeclaration' ? node.declaration : node).filter(node => node && names.includes(node.id?.name));
  const code = babel.transformFromAstSync(ast, source, { filename, configFile: false, babelrc: false, presets: [[taroPreset.resolve('@babel/preset-typescript')], [require.resolve('@babel/preset-react'), { runtime: 'classic', pragma: 'h', pragmaFrag: 'Fragment' }]] }).code;
  return Function(...Object.keys(bindings), code + '\nreturn {' + names.join(',') + '};')(...Object.values(bindings));
}
const h = (type, props, ...children) => ({ type, props: { ...props, children } });
const feedback = () => declarations('platform/status-semantics.ts', ['statusSemantics', 'nativeStatusSemantics']);
function feedbackProps(props) { return Object.fromEntries(Object.entries(props).filter(([key]) => ['role', 'ariaRole', 'aria-live', 'aria-atomic', 'accessibilityRole', 'accessibilityLiveRegion'].includes(key))); }
test('Busy and Notice render exact H5, mini and RN feedback while generic structural roles remain unchanged', () => {
  const { statusSemantics } = feedback();
  for (const [env, target] of [['h5', 'h5'], ['weapp', 'mini'], ['tt', 'mini'], ['rn', 'rn'], ['unexpected', null]]) {
    const { semantic, statusFeedback } = declarations('platform/components.tsx', ['semantic', 'statusFeedback'], { process: { env: { TARO_ENV: env } }, statusSemantics });
    for (const role of ['button', 'region', 'heading', 'status']) assert.deepEqual(semantic(role), env === 'h5' ? { role } : { ariaRole: role });
    class MobileError extends Error { constructor(message, requestID = '') { super(message); this.requestID = requestID; } }
    const { Busy, Notice } = declarations('ui.tsx', ['Busy', 'Notice'], { h, View: 'View', Text: 'Text', statusFeedback, MobileError });
    const busy = Busy({}), labelled = Busy({ label: '正在核对我的报表导出任务…' }), error = Notice({ error: new MobileError('读取失败', 'request-182') });
    assert.deepEqual(feedbackProps(busy.props), target ? statusSemantics(target, 'status') : {});
    assert.equal(busy.props.children[0].props.children[0], '正在读取资料…');
    assert.equal(labelled.props.children[0].props.children[0], '正在核对我的报表导出任务…');
    assert.deepEqual(feedbackProps(error.props), target ? statusSemantics(target, 'alert') : {});
    assert.equal(error.props.children[0].props.children[0], '读取失败');
    assert.equal(Notice({ error: undefined }), null);
  }
});
test('actual RN Text, View and clickable View bridge status without an invalid RN role and keep explicit priorities', () => {
  const { nativeStatusSemantics } = feedback();
  const { Text, View } = declarations('platform/primitives.rn.tsx', ['Text', 'View'], { h, useStyle: () => ({ text: {}, own: {} }), nativeStatusSemantics, RNText: 'RNText', RNView: 'RNView', Pressable: 'Pressable', NativeTextContext: { Provider: 'Provider' }, Children: { map: (items, map) => [].concat(items ?? []).map(map) } });
  for (const render of [Text, View, props => View({ ...props, onClick() {} })]) {
    assert.deepEqual(feedbackProps(render({ ariaRole: 'status' }).props), { accessibilityLiveRegion: 'polite' });
    assert.deepEqual(feedbackProps(render({ ariaRole: 'alert' }).props), { accessibilityRole: 'alert', accessibilityLiveRegion: 'assertive' });
    assert.deepEqual(feedbackProps(render({ ariaRole: 'not-a-native-role' }).props), {});
    assert.deepEqual(feedbackProps(render({ ariaRole: 'status', accessibilityRole: 'button', accessibilityLiveRegion: 'none' }).props), { accessibilityRole: 'button', accessibilityLiveRegion: 'none' });
  }
});
// Tiny deterministic React hook boundary: deferred effects expose the pre-effect render.
function resourceFixture() {
  const slots = [], effects = [], flights = []; let cursor = 0;
  const useRef = value => { const i = cursor++; return slots[i] ??= { current: value }; };
  const useState = value => { const i = cursor++; if (!(i in slots)) slots[i] = value; return [slots[i], next => { slots[i] = typeof next === 'function' ? next(slots[i]) : next; }]; };
  const useEffect = (run, deps) => { const i = cursor++, old = slots[i]; if (!old || deps.some((value, index) => value !== old.deps[index])) { slots[i] = { deps, cleanup: old?.cleanup }; effects.push(() => { old?.cleanup?.(); slots[i].cleanup = run(); }); } };
  class Scope { closed = false; calls = new Set(); own(close) { if (this.closed) { close(); return () => {}; } this.calls.add(close); return () => this.calls.delete(close); } close() { this.closed = true; for (const close of this.calls) close(); this.calls.clear(); } }
  const client = { request(path, { scope }) { return new Promise((resolve, reject) => flights.push({ path, scope, resolve, reject })); } };
  const { useReportResource } = declarations('pages/reports/index.tsx', ['useReportResource'], { useRef, useState, useEffect, Scope, client, safeError: error => error });
  return { Scope, flights, render(path, parent, check = value => value) { cursor = 0; return useReportResource(path, parent, check); }, effects() { for (const run of effects.splice(0)) run(); }, cleanup() { for (const value of slots) value?.cleanup?.(); } };
}
const settle = async () => { await Promise.resolve(); await Promise.resolve(); };
test('actual report hook hides stale values/errors before effects on path, reload and parent changes; old flights cannot publish', async () => {
  const f = resourceFixture(), parent = new f.Scope();
  assert.equal(f.render('/first', parent).loading, true); f.effects(); f.flights[0].resolve('first'); await settle();
  assert.equal(f.render('/first', parent).value, 'first');
  let result = f.render('/second', parent); assert.equal(result.value, undefined); assert.equal(result.error, undefined); assert.equal(result.loading, true);
  f.effects(); f.flights[1].resolve('second'); await settle(); result = f.render('/second', parent); assert.equal(result.value, 'second'); result.reload();
  result = f.render('/second', parent); assert.equal(result.value, undefined); assert.equal(result.loading, true); f.effects();
  const next = new f.Scope(); result = f.render('/second', next); assert.equal(result.value, undefined); assert.equal(result.loading, true);
  f.flights[2].resolve('old parent'); await settle(); assert.equal(f.render('/second', next).value, undefined);
  f.effects(); f.flights[3].reject(new Error('current read failed')); await settle(); assert.equal(f.render('/second', next).error.message, 'current read failed');
  result = f.render('/third', next); assert.equal(result.error, undefined); assert.equal(result.loading, true); f.effects();
  next.close(); f.flights[4].resolve('closed'); await settle(); result = f.render('/third', next); assert.equal(result.value, undefined); assert.equal(result.error, undefined); assert.equal(result.loading, true);
  f.cleanup(); assert.ok(f.flights.every(flight => flight.scope.closed));
});
test('actual report hook refuses a superseded validator and requires a fresh success after returning to the same path', async () => {
  const f = resourceFixture(), parent = new f.Scope(); let wrongValidator = false;
  f.render('/a', parent); f.effects();
  f.render('/b', parent, () => { wrongValidator = true; throw new Error('wrong basis'); });
  f.flights[0].resolve('late a'); await settle(); assert.equal(wrongValidator, false); f.effects();
  f.flights[1].reject(new Error('b failed')); await settle(); assert.ok(f.render('/b', parent).error);
  assert.equal(f.render('/a', parent).value, undefined); f.effects(); f.flights[2].resolve('fresh a'); await settle(); assert.equal(f.render('/a', parent).value, 'fresh a'); f.cleanup();
});
