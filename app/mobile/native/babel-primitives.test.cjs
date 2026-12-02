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
