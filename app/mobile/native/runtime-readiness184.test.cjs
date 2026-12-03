// Executable source-AST boundary with deferred React effects and primitive stubs.
// No DOM, device, Android bundle or provider/network acceptance is asserted.
const test = require('node:test'), assert = require('node:assert/strict');
const fs = require('node:fs'), path = require('node:path'), { createRequire } = require('node:module');
const babel = require('@babel/core'), taroPreset = createRequire(require.resolve('babel-preset-taro'));
function source(relative, names, bindings = {}, only = false) {
  const filename = path.resolve(__dirname, '..', relative), text = fs.readFileSync(filename, 'utf8');
  const ast = babel.parseSync(text, { filename, configFile: false, babelrc: false, sourceType: 'module', parserOpts: { plugins: ['typescript', 'jsx'] } });
  ast.program.body = ast.program.body.map(n => n.type === 'ExportNamedDeclaration' ? n.declaration : n).filter(n => n && n.type !== 'ImportDeclaration' && (!only || names.includes(n.id?.name)));
  const code = babel.transformFromAstSync(ast, text, { filename, configFile: false, babelrc: false, presets: [[taroPreset.resolve('@babel/preset-typescript')], [require.resolve('@babel/preset-react'), { runtime: 'classic', pragma: 'h', pragmaFrag: 'Fragment' }]] }).code;
  return Function(...Object.keys(bindings), code + '\nreturn {' + names.join(',') + '};')(...Object.values(bindings));
}
const capabilities = source('../packages/contracts/src/runtime-capabilities.ts', ['runtimeCapabilities', 'runtimeReasons']);
const shared = source('../packages/contracts/src/runtime-readiness.ts', ['currentRuntimeOptions', 'runtimeReadBasis'], capabilities);
const { Scope } = source('src/platform/session.ts', ['Scope'], {}, true);
const id = n => '00000000-0000-0000-0000-' + String(n).padStart(12, '0');
const profile = (n, skill) => ({ id: id(n), skill_id: skill, skill_version: '1.0.0', skill_sha256: 'a'.repeat(64), runtime_version: '1.0.0', configuration_sha256: 'b'.repeat(64), max_input_tokens: 100, max_output_tokens: 100, max_tool_calls: 10, timeout_seconds: 30 });
const valid = { available: true, reason: null, profiles: [profile(1, 'project-create'), profile(2, 'information-organize'), profile(3, 'project-update')] };
const h = (type, props, ...children) => ({ type, props: { ...props, children } });
function nodes(tree) { if (Array.isArray(tree)) return tree.flatMap(nodes); if (!tree || typeof tree !== 'object') return []; return [tree, ...nodes(tree.props?.children)]; }
function element(tree, type, label) { return nodes(tree).find(n => n.type === type && (!label || n.props.label === label || n.props.children.includes(label))); }
const settle = async () => { for (let n = 0; n < 5; n++) await Promise.resolve(); };
function fixture() {
  const slots = [], effects = [], flights = [], listeners = new Set(); let cursor = 0;
  const useRef = value => { const i = cursor++; return slots[i] ??= { current: value }; };
  const useState = value => { const i = cursor++; if (!(i in slots)) slots[i] = typeof value === 'function' ? value() : value; return [slots[i], next => { slots[i] = typeof next === 'function' ? next(slots[i]) : next; }]; };
  const useEffect = (run, deps) => { const i = cursor++, old = slots[i]; if (!old || deps.some((v, j) => v !== old.deps[j])) { slots[i] = { deps, cleanup: old?.cleanup }; effects.push(() => { old?.cleanup?.(); slots[i].cleanup = run(); }); } };
  const useSyncExternalStore = (subscribe, get) => { useEffect(() => subscribe(() => {}), [subscribe]); return get(); };
  const client = { epoch: 0, operationKey: () => id(20), subscribe: fn => { listeners.add(fn); return () => listeners.delete(fn); }, request(path, args) { return new Promise((resolve, reject) => flights.push({ path, ...args, resolve, reject })); }, changeEpoch() { this.epoch++; for (const fn of listeners) fn(); } };
  const hooks = { useRef, useState, useEffect, useSyncExternalStore };
  const { useRuntimeOptions } = source('src/pages/secretary/runtime-options.ts', ['useRuntimeOptions'], { ...hooks, ...shared, Scope, client }, true);
  return { ...hooks, useRuntimeOptions, client, slots, flights, listeners, render(fn = () => useRuntimeOptions('/a', 'basis')) { cursor = 0; return fn(); }, effects() { for (const run of effects.splice(0)) run(); }, cleanup() { for (const value of slots) value?.cleanup?.(); } };
}
test('actual runtime hook hides old data/errors before path, basis, revision and epoch effects, rejects late responses, and owns cleanup', async () => {
  const f = fixture(); let result = f.render(); assert.equal(result.value, undefined); f.effects(); f.flights[0].resolve(valid); await settle();
  result = f.render(); assert.equal(result.value.profiles.length, 3); const old = result.isCurrent;
  result.reload(); assert.equal(old(), false); assert.equal(f.render().value, undefined); f.effects();
  f.flights[1].reject(new Error('retry failed')); await settle(); assert.equal(f.render().error.message, 'retry failed');
  result = f.render(() => f.useRuntimeOptions('/b', 'basis')); assert.equal(result.error, undefined); assert.equal(result.value, undefined); f.effects();
  f.render(() => f.useRuntimeOptions('/b', 'new-basis')); f.flights[2].resolve(valid); await settle(); assert.equal(f.render(() => f.useRuntimeOptions('/b', 'new-basis')).value, undefined); f.effects();
  f.flights[3].resolve(valid); await settle(); result = f.render(() => f.useRuntimeOptions('/b', 'new-basis')); assert.ok(result.value); const beforeEpoch = result.isCurrent;
  f.client.changeEpoch(); assert.equal(beforeEpoch(), false); assert.equal(f.render(() => f.useRuntimeOptions('/b', 'new-basis')).value, undefined); f.effects();
  f.flights[4].resolve(valid); await settle(); assert.ok(f.render(() => f.useRuntimeOptions('/b', 'new-basis')).value);
  assert.ok(f.flights.every(v => v.method === undefined && v.body === undefined && v.key === undefined)); f.cleanup();
  assert.equal(f.listeners.size, 0); assert.ok(f.flights.every(v => v.scope.closed));
});
test('actual runtime hook projects malformed values to unknown and does not read without a valid basis', async () => {
  const f = fixture(); f.render(); f.effects(); f.flights[0].resolve({ ...valid, profiles: [{ id: id(1) }] }); await settle();
  const result = f.render(); assert.equal(result.value, undefined); assert.equal(result.summary.availability, 'unknown');
  assert.equal(f.render(() => f.useRuntimeOptions('/a', undefined)).value, undefined); f.effects(); assert.equal(f.flights.length, 1); f.cleanup();
});
function composerFixture() {
  const f = fixture(), updates = [], submits = [], forgotten = [], fields = { action: id(1), body: 'original message', owner: id(20) };
  const command = { busy: false, blocked: false, error: undefined, submit(path, body) { submits.push({ path, body }); } };
  const names = ['ConversationOrganization','ConversationPlans','Section','View','Text','Notice','RuntimeCapabilitySummary','DraftNotice','CommandNotice','Busy','TelegramHandoffPicker','SelectField','TextField','ConversationFixedDelivery','ConversationMutation','ConversationPostWrite','ConversationBusinessDraft','ConversationBusinessRevision','ConversationOARequest','ConversationFileUpdate','ConversationFileCreate','ConversationContractBody','ConversationFileRecovery','Row','Action','TelegramWriteGrant','RunProgress','ContextChoice'];
  const bindings = Object.fromEntries(names.map(n => [n, n]));
  const { Composer } = source('src/pages/secretary/index.tsx', ['Composer'], { ...bindings, ...f, ...shared, h, Fragment: 'Fragment', formID: value => value, identifier: value => value, skillNames: {}, runtimeReason: value => value, MobileError: Error,
    useFormDraft: () => ({ fields: { ...fields }, binding: 'run-create', restored: false, update(value) { updates.push(value); Object.assign(fields, value); }, forget() { forgotten.push(true); } }),
    useCommand: (done, binding, validate) => { command.validate = validate; return command; },
  }, true);
  const me = { user: { id: id(30) }, authorization_version: 1, session_expires_at: '2030-01-01T00:00:00Z' };
  const c = { id: id(40), version: 1, current_revision_id: id(41), context_security_version: 1, state: 'active', type: 'project' };
  return { ...f, updates, submits, forgotten, fields, command, me, c, compose() { return f.render(() => Composer({ conversation: c, me, onCommitted() {} })); } };
}
test('actual Composer late plan, organization, selection, Telegram handoff and send callbacks cannot mutate after reload or basis changes', async () => {
  const f = composerFixture(); f.compose(); f.effects(); f.flights[0].resolve(valid); await settle(); const tree = f.compose();
  const plan = element(tree, 'ConversationPlans').props.onReference, org = element(tree, 'ConversationOrganization').props.onReference;
  const selection = element(tree, 'SelectField', '本次秘书任务').props.onChange, handoff = element(tree, 'TelegramHandoffPicker').props.onChange;
  const send = element(tree, 'Action', '确认发送本次请求').props.onClick;
  element(tree, 'RuntimeCapabilitySummary').props.onReload(); plan({ id: id(50), project: { name: 'plan' } }); org({ id: id(51), preview: [] }); selection(id(2)); handoff({}); send();
  assert.equal(f.updates.length, 0); assert.equal(f.submits.length, 0); assert.equal(f.fields.body, 'original message');
  let unknown = f.compose(); assert.equal(element(unknown, 'ConversationPlans').props.onReference, undefined); assert.equal(element(unknown, 'TelegramHandoffPicker'), undefined); assert.equal(element(unknown, 'TelegramWriteGrant'), undefined);
  f.effects(); f.flights[1].resolve(valid); await settle(); const fresh = f.compose(); f.me = f.me; f.c.context_security_version++;
  f.compose(); element(fresh, 'Action', '确认发送本次请求').props.onClick(); assert.equal(f.submits.length, 0); f.cleanup();
});
test('actual Composer holds original command intent and read reconciliation even if options become unknown', async () => {
  const f = composerFixture(); f.compose(); f.effects(); f.flights[0].resolve(valid); await settle(); const tree = f.compose();
  element(tree, 'Action', '确认发送本次请求').props.onClick(); assert.equal(f.submits.length, 1); const original = JSON.stringify(f.submits[0]);
  f.command.blocked = true; f.command.error = new Error('uncertain'); f.compose(); element(tree, 'Action', '确认发送本次请求').props.onClick(); assert.equal(f.submits.length, 1);
  f.c.version++; const unknown = f.compose(); assert.equal(element(unknown, 'CommandNotice').props.blocked, true); assert.match(JSON.stringify(unknown), /原请求标识保留/); assert.ok(element(unknown, 'RuntimeCapabilitySummary').props.onReload);
  assert.equal(JSON.stringify(f.submits[0]), original); assert.equal(f.fields.body, 'original message'); f.cleanup();
});
test('actual TG grant held submit and receipt callbacks stop immediately when captured runtime identity is invalid', () => {
  const f = fixture(), submits = [], created = []; let committed, current = true;
  const command = { busy: false, blocked: false, submit: (...args) => submits.push(args) };
  const { TelegramWriteGrant } = source('src/pages/secretary/telegram-write-grant.tsx', ['TelegramWriteGrant'], { ...f, h, Fragment: 'Fragment', Section: 'Section', View: 'View', Text: 'Text', Notice: 'Notice', CommandNotice: 'CommandNotice', SelectField: 'SelectField', TextField: 'TextField', Fact: 'Fact', Check: 'Check', MFAConfirmation: 'MFAConfirmation', Action: 'Action', grantToolLabels: {}, grantStateLabels: {},
    useCollection: () => ({ items: [{ id: 'channel', state: 'active', project_id: 'project', allowed_skill_ids: ['project-update'] }] }), useRecord: () => ({ value: { bindings: [] } }), useCommand: done => { committed = done; return command; },
  }, true);
  const render = () => f.render(() => TelegramWriteGrant({ conversation: { id: id(40), project_id: 'project' }, run: { client_message_id: id(20) }, disabled: false, isCurrent: () => current, created: value => created.push(value) }));
  let tree = render(); element(tree, 'SelectField', '原群与主题').props.onChange('channel'); tree = render(); const send = nodes(tree).filter(n => n.type === 'Action').at(-1).props.onClick;
  current = false; send(); committed({ run_id: id(60) }); assert.equal(submits.length, 0); assert.equal(created.length, 0); assert.equal(f.slots[5], undefined); f.cleanup();
});
const grants = source('../packages/contracts/src/telegram-grants.ts', ['telegramGrantAccepted', 'grantStateLabels', 'grantToolLabels']);
function grantFixture(initial) {
  const f = fixture(), posts = [], created = [], recorded = [], validations = []; let props = initial, callbacks;
  const command = { busy: false, blocked: false, error: undefined, async submit(path, body) {
    if (this.busy || this.blocked) return; this.busy = true; const captured = callbacks;
    try { const value = await new Promise(resolve => posts.push({ path, body, resolve, binding: captured.binding })); assert.equal(captured.validate(value), true); this.blocked = true; captured.done(value); }
    finally { this.busy = false; }
  } };
  const channel = { id: id(70), version: 2, state: 'active', project_id: 'project', bot_id: id(71), allowed_skill_ids: ['project-update'] };
  const bindings = Object.fromEntries(['Section','View','Text','Notice','CommandNotice','SelectField','TextField','Fact','Check','MFAConfirmation','Action'].map(n=>[n,n]));
  const { TelegramWriteGrant } = source('src/pages/secretary/telegram-write-grant.tsx', ['TelegramWriteGrant'], { ...bindings, ...f, ...grants, h, Fragment: 'Fragment', date: v=>v,
    telegramGrantAccepted(value, conversation, input) { validations.push(input); return grants.telegramGrantAccepted(value, conversation, input); },
    useCollection: () => ({ items: [channel] }), useRecord: () => ({ value: { bindings: [{ id: id(72), version: 3, state: 'active', bot_id: channel.bot_id }] } }),
    useCommand(done, binding, validate) { callbacks = { done, binding, validate }; return command; },
  }, true);
  const render = next => { if (next) props = next; const current = props; return f.render(() => TelegramWriteGrant({ ...current, created(value) { created.push(value); current.created?.(value); }, onRecorded(value, messageID) { recorded.push([value,messageID]); current.onRecorded?.(value,messageID); } })); };
  function prepare() { let tree = render(); element(tree,'SelectField','原群与主题').props.onChange(channel.id); tree=render(); element(tree,'SelectField','本人当前TG绑定').props.onChange(id(72)); tree=render(); element(tree,'TextField','预授权原因').props.onChange('reviewed original reason'); tree=render(); element(tree,'Check').props.onChange(true); element(tree,'MFAConfirmation').props.onFresh(true); return render(); }
  const receipt = () => ({ id: id(73), run_id: id(74), conversation_id: initial.conversation.id, channel_id: channel.id, channel_version: channel.version, binding_id: id(72), binding_version: 3, client_message_id: posts[0].body.run.client_message_id, tool: posts[0].body.run.mutation.tool, state: 'pending_trigger', run_state: 'queued', run_version: 1, input_sha256: 'a'.repeat(64), created_at: '2030-01-01T00:00:00Z', expires_at: '2030-01-01T00:05:00Z', trigger: '/task project-update authorize:'+id(73) });
  return { ...f, command, posts, created, recorded, validations, render, prepare, receipt };
}
test('actual child deferred A completion records original metadata but never associates edited same-profile B or sends a second POST', async () => {
  const parent=composerFixture(); parent.fields.action=id(3); parent.compose(); parent.effects(); parent.flights[0].resolve(valid); await settle(); let tree=parent.compose();
  const mutation={tool:'update_task',task_id:id(80),expected_version:1,name:'A'}; element(tree,'ConversationMutation').props.onChange(mutation); tree=parent.compose();
  const a=element(tree,'TelegramWriteGrant').props, child=grantFixture(a); let childTree=child.prepare(); const clickA=element(childTree,'Action','建立一次性固定预授权').props.onClick;
  clickA(); assert.equal(child.posts.length,1); const original=JSON.stringify(child.posts[0].body), capturedGuard=a.isCurrent; assert.equal(capturedGuard(),true);
  element(tree,'TextField','本次消息内容').props.onChange('message B'); element(tree,'ConversationMutation').props.onChange({...mutation,name:'B'}); tree=parent.compose();
  assert.equal(capturedGuard(),false); const b=element(tree,'TelegramWriteGrant').props; assert.equal(b.run.profile_id,a.run.profile_id); childTree=child.render(b);
  assert.equal(element(childTree,'Action','建立一次性固定预授权').props.disabled,true); element(childTree,'Action','建立一次性固定预授权').props.onClick(); clickA(); assert.equal(child.posts.length,1);
  child.posts[0].resolve(child.receipt()); await settle(); assert.deepEqual(child.recorded,[[id(74),a.run.client_message_id]]); assert.equal(child.created.length,0);
  assert.ok(child.validations.length>=2); assert.ok(child.validations.every(input=>JSON.stringify(input)===original)); assert.equal(JSON.stringify(child.posts[0].body),original);
  childTree=child.render(); assert.match(JSON.stringify(childTree),/仅保留原请求回执/); assert.equal(nodes(childTree).some(n=>n.props?.className==='cp-grant-trigger'),false);
  tree=parent.compose(); assert.equal(element(tree,'RunProgress'),undefined); assert.equal(parent.fields.body,'message B'); assert.equal(parent.forgotten.length,0); assert.equal(parent.submits.length,0);
  element(tree,'RuntimeCapabilitySummary').props.onReload(); parent.command.blocked=true; tree=parent.compose(); assert.ok(element(tree,'Action','查阅原TG请求结果')); assert.match(JSON.stringify(tree),/client_message_id/);
  element(tree,'Action','查阅原TG请求结果').props.onClick(); tree=parent.compose(); assert.equal(element(tree,'RunProgress').props.id,id(74)); assert.equal(parent.fields.body,'message B'); assert.equal(child.posts.length,1); child.cleanup(); parent.cleanup();
});
test('actual parent guard invalidates A to B to A, exact owner/ref changes and receipt callbacks across read basis or unmount', async () => {
  const f=composerFixture(); f.fields.action=id(3); f.compose(); f.effects(); f.flights[0].resolve(valid); await settle(); let tree=f.compose();
  const mutation={tool:'update_task',task_id:id(80),expected_version:1,name:'A'}; element(tree,'ConversationMutation').props.onChange(mutation); tree=f.compose();
  const a=element(tree,'TelegramWriteGrant').props; assert.equal(a.isCurrent(),true); f.fields.body='B'; f.compose(); f.fields.body='original message'; tree=f.compose(); assert.equal(a.isCurrent(),false);
  const ownerGuard=element(tree,'TelegramWriteGrant').props.isCurrent; f.fields.owner=id(21); tree=f.compose(); assert.equal(ownerGuard(),false);
  const refsGuard=element(tree,'TelegramWriteGrant').props.isCurrent; element(tree,'Action','核对并选择上下文资料').props.onClick(); const picker=f.compose(); assert.equal(refsGuard(),false); element(picker,'ContextChoice').props.onSelect({type:'file',id:id(81),version_id:id(82),resource_version:1,title:'original ref'}); tree=f.compose();
  const refA=element(tree,'TelegramWriteGrant').props;
  nodes(tree).find(n=>n.type==='Row'&&n.props.title==='original ref').props.onClick(); tree=f.compose(); assert.equal(refA.isCurrent(),false);
  const recorded=element(tree,'TelegramWriteGrant').props.onRecorded; recorded(id(74),id(20)); tree=f.compose(); assert.ok(element(tree,'Action','查阅原TG请求结果'));
  f.c.context_security_version++; tree=f.compose(); recorded(id(75),id(20)); tree=f.compose(); assert.equal(element(tree,'Action','查阅原TG请求结果'),undefined);
  f.effects(); f.flights.at(-1).resolve(valid); await settle(); tree=f.compose(); const afterBasis=element(tree,'TelegramWriteGrant').props.onRecorded; f.cleanup(); afterBasis(id(76),id(20)); assert.equal(element(f.compose(),'Action','查阅原TG请求结果'),undefined);
});
test('actual child accepted matching intent keeps normal completion while uncertain original flight cannot become new B', async () => {
  const a={conversation:{id:id(40),project_id:'project'},run:{expected_version:1,context_security_version:1,profile_id:id(3),client_message_id:id(20),message:'A',context_refs:[],mutation:{tool:'update_task'}},disabled:false,isCurrent:()=>true};
  const child=grantFixture(a); let tree=child.prepare(); element(tree,'Action','建立一次性固定预授权').props.onClick(); child.posts[0].resolve(child.receipt()); await settle(); assert.deepEqual(child.created,[id(74)]); child.cleanup();
  const unknown=grantFixture(a); tree=unknown.prepare(); const oldClick=element(tree,'Action','建立一次性固定预授权').props.onClick; oldClick(); unknown.command.busy=false; unknown.command.blocked=true; unknown.command.error=new Error('uncertain');
  tree=unknown.render({...a,run:{...a.run,message:'B'}}); element(tree,'Action','建立一次性固定预授权').props.onClick(); oldClick(); assert.equal(unknown.posts.length,1); assert.match(JSON.stringify(tree),/原TG请求结果尚待核对/); assert.equal(unknown.posts[0].body.run.message,'A');
  unknown.posts[0].resolve(unknown.receipt()); await settle(); assert.equal(unknown.created.length,0); assert.deepEqual(unknown.recorded,[[id(74),id(20)]]); unknown.cleanup();
});
test('actual summary keeps shared next steps and exact H5/mini/RN status feedback with safe manual reads only', () => {
  const { statusSemantics } = source('src/platform/status-semantics.ts', ['statusSemantics']);
  for (const [env, target] of [['h5','h5'],['weapp','mini'],['tt','mini'],['rn','rn']]) {
    const { statusFeedback } = source('src/platform/components.tsx', ['statusFeedback'], { process: { env: { TARO_ENV: env } }, statusSemantics }, true);
    let reloads = 0; const { RuntimeCapabilitySummary } = source('src/pages/secretary/capability-summary.tsx', ['RuntimeCapabilitySummary'], { ...shared, h, Text: 'Text', View: 'View', Action: 'Action', statusFeedback }, true);
    const tree = RuntimeCapabilitySummary({ value: valid, loading: true, onReload: () => reloads++ }); assert.deepEqual(Object.fromEntries(Object.entries(tree.props).filter(([k]) => k !== 'className' && k !== 'children')), statusSemantics(target, 'status'));
    element(tree, 'Action').props.onClick(); assert.equal(reloads, 0); assert.equal(element(tree, 'Action').props.disabled, true); assert.match(JSON.stringify(tree), /未知/);
  }
});
