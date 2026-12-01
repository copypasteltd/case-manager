import assert from 'node:assert/strict';
import { test, type TestContext } from 'node:test';
import { createHash, generateKeyPairSync, randomUUID, sign } from 'node:crypto';
import { chmod, cp, lstat, mkdir, mkdtemp, readFile, readdir, rm, symlink, writeFile } from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { describePromotion, promoteSkill, statementBytes, verifySkillRelease, type PromotionInput, type ReleaseStage, type SignedApproval } from './skill-release.js';
import { KNOWN_TOOLS, loadSkills } from './skills.js';

const repository = fileURLToPath(new URL('../../../', import.meta.url));
const sha = (bytes: Buffer | string) => createHash('sha256').update(bytes).digest('hex');
async function removeFixture(directory: string) {
  await chmod(directory, 0o700);
  for (const item of await readdir(directory, { withFileTypes: true })) {
    const name = path.join(directory, item.name); if (item.isDirectory()) await removeFixture(name); else if (!item.isSymbolicLink()) await chmod(name, 0o600);
  }
  await rm(directory, { recursive: true, force: true });
}
async function fixture(t: TestContext) {
  const directory = await mkdtemp(path.join(os.tmpdir(), 'copypaste-skill-release-test-')); t.after(() => removeFixture(directory));
  const source = path.join(directory, 'source'); await mkdir(source);
  await cp(path.join(repository, 'app/skills'), path.join(source, 'app/skills'), { recursive: true });
  await cp(path.join(repository, 'docs/skills'), path.join(source, 'docs/skills'), { recursive: true });
  const { publicKey, privateKey } = generateKeyPairSync('ed25519'), actor = randomUUID(), organization = randomUUID();
  // Ephemeral keys and synthetic records are local regression inputs, never
  // company approval, actual model execution or production acceptance evidence.
  const trust = path.join(directory, 'synthetic-trust.json');
  const trustBytes = Buffer.from(JSON.stringify({ schema_version: 1, organization_id: organization, approvers: [{ key_id: 'synthetic-regression-only', actor_id: actor, public_key_spki_base64: publicKey.export({ type: 'spki', format: 'der' }).toString('base64'), stages: ['tested', 'pilot', 'published'] }] }));
  await writeFile(trust, trustBytes, { mode: 0o600 }); const trustSHA = sha(trustBytes);
  const evidence = {} as PromotionInput['evidence'];
  for (const name of ['dataset', 'results', 'native_isolation', 'model_contract', 'business_approval'] as const) {
    const file = path.join(directory, name + '.fixture'), bytes = Buffer.from('SYNTHETIC REGRESSION ONLY: ' + name);
    await writeFile(file, bytes, { mode: 0o600 }); evidence[name] = { path: file, sha256: sha(bytes) };
  }
  const input: PromotionInput = { skill_id: 'project-briefing', stage: 'tested', inspection: { skill_id: 'project-briefing', profile_id: randomUUID(), model: 'synthetic-regression-not-a-provider', working_directory: path.resolve('/work'), mcp_endpoint: 'http://127.0.0.1:19991/internal/v1/agent-mcp' }, approval: { organization_id: organization, actor_id: actor, key_id: 'synthetic-regression-only', approved_at: new Date(Date.now() - 1000).toISOString().replace(/\.\d{3}Z$/, 'Z'), reference: 'synthetic-regression-only', reason: 'Exercise signature and exact-byte controls, not actual acceptance' }, evaluation: { kind: 'controlled_code', set_version: 'synthetic-regression-v1', set_sha256: evidence.dataset.sha256, results_sha256: evidence.results.sha256, reference: 'synthetic-regression-only', passed: 3, failed: 0, skipped: 0 }, evidence };
  let serial = 0;
  const signed = async (value: PromotionInput, parent?: { directory: string; sha256: string }): Promise<SignedApproval> => { const plan = await describePromotion(source, value, trust, trustSHA, parent); return { statement: plan.statement, signature_base64: sign(null, statementBytes(plan.statement), privateKey).toString('base64') }; };
  const advance = async (stage: ReleaseStage, parent?: { directory: string; sha256: string }) => {
    const value = structuredClone(input); value.stage = stage; if (stage !== 'tested') value.evaluation.kind = 'real_model';
    const approval = await signed(value, parent), output = path.join(directory, 'candidate-' + ++serial);
    const result = await promoteSkill(source, value, approval, trust, trustSHA, output, parent); return { directory: output, sha256: result.receipt_sha256, result };
  };
  return { directory, source, input, trust, trustSHA, signed, advance };
}

test('signed staged candidates preserve exact draft source and do not open tested/pilot execution', async t => {
  const f = await fixture(t), sourceBytes = await readFile(path.join(f.source, 'app/skills/project-briefing/manifest.json'));
  const tested = await f.advance('tested'), pilot = await f.advance('pilot', tested), published = await f.advance('published', pilot);
  for (const item of [tested, pilot]) { const skill = (await loadSkills(item.directory)).get('project-briefing')!; assert.throws(() => skill.assertRunnable(skill.sha256, KNOWN_TOOLS), /SKILL_NOT_PUBLISHED/); }
  const skill = (await loadSkills(published.directory)).get('project-briefing')!; skill.assertRunnable(skill.sha256, KNOWN_TOOLS);
  assert.deepEqual(await readFile(path.join(f.source, 'app/skills/project-briefing/manifest.json')), sourceBytes);
  const inspected = await verifySkillRelease(published.directory, f.trust, f.trustSHA, published.sha256, f.source);
  assert.equal(inspected.receipt.history.length, 3); assert.equal(inspected.summary.actual_model_invoked_by_producer, false);
  assert.notEqual(tested.result.skill_sha256, pilot.result.skill_sha256); assert.notEqual(pilot.result.skill_sha256, published.result.skill_sha256);
});

test('cannot skip the signed tested/pilot chain or apply a candidate for another skill', async t => {
  const f = await fixture(t), value = structuredClone(f.input); value.stage = 'published'; value.evaluation.kind = 'real_model';
  await assert.rejects(describePromotion(f.source, value, f.trust, f.trustSHA), /SKILL_RELEASE_REJECTED/);
  const tested = await f.advance('tested'); await assert.rejects(describePromotion(f.source, value, f.trust, f.trustSHA, tested), /SKILL_RELEASE_REJECTED/);
  value.stage = 'pilot'; value.skill_id = 'incident-summary'; value.inspection.skill_id = value.skill_id;
  await assert.rejects(describePromotion(f.source, value, f.trust, f.trustSHA, tested), /SKILL_RELEASE_REJECTED/);
});

test('requires external evidence bytes, all pass counts and real-model attestation after tested', async t => {
  const f = await fixture(t);
  for (const mutate of [(v: PromotionInput) => { v.evaluation.failed = 1; }, (v: PromotionInput) => { v.evaluation.skipped = 1; }, (v: PromotionInput) => { v.evaluation.passed = 0; }, (v: PromotionInput) => { v.evaluation.set_sha256 = 'a'.repeat(64); }, (v: PromotionInput) => { v.evidence.model_contract.sha256 = 'b'.repeat(64); }]) { const value = structuredClone(f.input); mutate(value); await assert.rejects(describePromotion(f.source, value, f.trust, f.trustSHA), /SKILL_RELEASE_REJECTED/); }
  const tested = await f.advance('tested'), pilot = structuredClone(f.input); pilot.stage = 'pilot';
  await assert.rejects(describePromotion(f.source, pilot, f.trust, f.trustSHA, tested), /SKILL_RELEASE_REJECTED/);
});

test('signature cannot come from an untrusted key or cover changed evidence/configuration', async t => {
  const f = await fixture(t), approval = await f.signed(f.input), output = path.join(f.directory, 'forged');
  const missing = { statement: approval.statement } as SignedApproval;
  await assert.rejects(promoteSkill(f.source, f.input, missing, f.trust, f.trustSHA, output), /SKILL_RELEASE_REJECTED/);
  const other = generateKeyPairSync('ed25519'); const forged = { ...approval, signature_base64: sign(null, statementBytes(approval.statement), other.privateKey).toString('base64') };
  await assert.rejects(promoteSkill(f.source, f.input, forged, f.trust, f.trustSHA, output), /SKILL_RELEASE_REJECTED/);
  const changed = structuredClone(f.input); changed.inspection.model = 'a-different-model';
  await assert.rejects(promoteSkill(f.source, changed, approval, f.trust, f.trustSHA, output), /SKILL_RELEASE_REJECTED/);
  changed.inspection = f.input.inspection; changed.approval.actor_id = randomUUID();
  await assert.rejects(describePromotion(f.source, changed, f.trust, f.trustSHA), /SKILL_RELEASE_REJECTED/);
});

test('requires separately pinned trust policy outside source and immutable new destination', async t => {
  const f = await fixture(t);
  await assert.rejects(describePromotion(f.source, f.input, f.trust, '0'.repeat(64)), /SKILL_RELEASE_REJECTED/);
  const internal = path.join(f.source, 'untrusted-policy.json'); await cp(f.trust, internal);
  await assert.rejects(describePromotion(f.source, f.input, internal, f.trustSHA), /SKILL_RELEASE_REJECTED/);
  const approval = await f.signed(f.input), existing = path.join(f.directory, 'already-owned'); await mkdir(existing); await writeFile(path.join(existing, 'keep'), 'original');
  await assert.rejects(promoteSkill(f.source, f.input, approval, f.trust, f.trustSHA, existing));
  assert.equal(await readFile(path.join(existing, 'keep'), 'utf8'), 'original');
  await assert.rejects(promoteSkill(f.source, f.input, approval, f.trust, f.trustSHA, path.join(f.source, 'candidate')), /SKILL_RELEASE_REJECTED/);
});

test('source/schema/reference changes invalidate previous candidate and signed promotion', async t => {
  const f = await fixture(t), tested = await f.advance('tested');
  const value = structuredClone(f.input); value.stage = 'pilot'; value.evaluation.kind = 'real_model'; const approval = await f.signed(value, tested);
  const boundary = path.join(f.source, 'docs/skills/execution-boundaries.md'); await writeFile(boundary, (await readFile(boundary, 'utf8')) + '\nChanged governed source.\n');
  await assert.rejects(verifySkillRelease(tested.directory, f.trust, f.trustSHA, tested.sha256, f.source), /SKILL_RELEASE_REJECTED/);
  await assert.rejects(promoteSkill(f.source, value, approval, f.trust, f.trustSHA, path.join(f.directory, 'changed'), tested), /SKILL_RELEASE_REJECTED/);
});

test('candidate file/receipt tampering and extra files fail even if the caller knows a new receipt hash', async t => {
  const f = await fixture(t), tested = await f.advance('tested'), receiptFile = path.join(tested.directory, 'release.json');
  await chmod(tested.directory, 0o700); await writeFile(path.join(tested.directory, 'unexpected.js'), 'throw new Error("never run");');
  await assert.rejects(verifySkillRelease(tested.directory, f.trust, f.trustSHA, tested.sha256, f.source), /SKILL_RELEASE_REJECTED/);
  await rm(path.join(tested.directory, 'unexpected.js'));
  const receipt = JSON.parse(await readFile(receiptFile, 'utf8')); receipt.history[0].statement.approval.reason = 'Changed without approval';
  await chmod(receiptFile, 0o600); const bytes = Buffer.from(JSON.stringify(receipt)); await writeFile(receiptFile, bytes);
  await assert.rejects(verifySkillRelease(tested.directory, f.trust, f.trustSHA, sha(bytes), f.source), /SKILL_RELEASE_REJECTED/);
});

test('ordinary mutable package state cannot replace the signed staged producer', async t => {
  const f = await fixture(t), manifest = path.join(f.source, 'app/skills/project-briefing/manifest.json'), value = JSON.parse(await readFile(manifest, 'utf8'));
  value.state = 'published'; await writeFile(manifest, JSON.stringify(value));
  await assert.rejects(describePromotion(f.source, f.input, f.trust, f.trustSHA), /SKILL_RELEASE_REJECTED/);
});

test('pilot cannot drift exact installed configuration or governance chronology', async t => {
  const f = await fixture(t), tested = await f.advance('tested'), input = structuredClone(f.input); input.stage = 'pilot'; input.evaluation.kind = 'real_model'; input.inspection.profile_id = randomUUID();
  await assert.rejects(describePromotion(f.source, input, f.trust, f.trustSHA, tested), /SKILL_RELEASE_REJECTED/);
  input.inspection = structuredClone(f.input.inspection); input.approval.approved_at = '2000-01-01T00:00:00Z';
  await assert.rejects(describePromotion(f.source, input, f.trust, f.trustSHA, tested), /SKILL_RELEASE_REJECTED/);
  input.approval.approved_at = '2999-01-01T00:00:00Z';
  await assert.rejects(describePromotion(f.source, input, f.trust, f.trustSHA, tested), /SKILL_RELEASE_REJECTED/);
});

test('rejects linked evidence where the operating system supports link creation', async t => {
  const f = await fixture(t), target = path.join(f.directory, 'linked.fixture');
  try { await symlink(f.input.evidence.dataset.path, target); } catch (error) { if (process.platform === 'win32' && ['EPERM', 'EACCES'].includes((error as NodeJS.ErrnoException).code ?? '')) { t.skip('Windows account cannot create this symlink; no passing link check claimed'); return; } throw error; }
  assert.equal((await lstat(target)).isSymbolicLink(), true); const value = structuredClone(f.input); value.evidence.dataset.path = target;
  await assert.rejects(describePromotion(f.source, value, f.trust, f.trustSHA), /SKILL_RELEASE_REJECTED/);
});
