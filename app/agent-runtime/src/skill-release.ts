import { constants } from 'node:fs';
import { chmod, lstat, mkdir, open, readdir, realpath, rm, writeFile } from 'node:fs/promises';
import { createHash, createPublicKey, verify } from 'node:crypto';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { loadSkills, RuntimeError, type Manifest } from './skills.js';
import { describeProfile } from './describe-profile.js';

export type ReleaseStage = 'tested' | 'pilot' | 'published';
type EvidenceFile = { path: string; sha256: string };
type Inspection = Parameters<typeof describeProfile>[0];
export interface PromotionInput {
  skill_id: string; stage: ReleaseStage; inspection: Inspection;
  approval: { organization_id: string; actor_id: string; key_id: string; approved_at: string; reference: string; reason: string };
  evaluation: { kind: 'controlled_code' | 'real_model'; set_version: string; set_sha256: string; results_sha256: string; reference: string; passed: number; failed: number; skipped: number };
  evidence: { dataset: EvidenceFile; results: EvidenceFile; native_isolation: EvidenceFile; model_contract: EvidenceFile; business_approval: EvidenceFile };
}
interface TrustPolicy {
  schema_version: 1; organization_id: string;
  approvers: { key_id: string; actor_id: string; public_key_spki_base64: string; stages: ReleaseStage[] }[];
}
export interface PromotionStatement {
  schema_version: 1; skill_id: string; skill_version: string; stage: ReleaseStage;
  source_skill_sha256: string; candidate_skill_sha256: string; parent_receipt_sha256: string | null;
  profile: Awaited<ReturnType<typeof describeProfile>>['profile'];
  allowed_tools: string[]; limits: { max_tool_calls: number; timeout_seconds: number };
  approval: PromotionInput['approval']; evaluation: PromotionInput['evaluation'];
  evidence: Record<keyof PromotionInput['evidence'], string>; trust_policy_sha256: string;
  authority: 'external-signed-approval'; actual_model_invoked_by_producer: false;
}
export interface SignedApproval { statement: PromotionStatement; signature_base64: string }
interface FileRow { path: string; sha256: string; bytes: number }
interface ReleaseReceipt { schema_version: 1; source_files: FileRow[]; files: FileRow[]; history: SignedApproval[] }
interface Snapshot { files: Map<string, Buffer>; manifest: Manifest; sourceSHA: string }
const stages: ReleaseStage[] = ['tested', 'pilot', 'published'];
const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const sha = (bytes: Buffer | string) => createHash('sha256').update(bytes).digest('hex');
function reject(): never { throw new RuntimeError('SKILL_RELEASE_REJECTED'); }
const record = (value: unknown): value is Record<string, unknown> => !!value && typeof value === 'object' && !Array.isArray(value);
function exact(value: unknown, keys: readonly string[]): asserts value is Record<string, unknown> {
  if (!record(value) || Object.keys(value).sort().join('\0') !== [...keys].sort().join('\0')) reject();
}
const text = (value: unknown, max = 200): value is string => typeof value === 'string' && !!value.trim() && value.length <= max && !/[\x00-\x1f\x7f]/.test(value);
const hash = (value: unknown): value is string => typeof value === 'string' && /^[0-9a-f]{64}$/.test(value);
function canonical(value: unknown): string {
  if (Array.isArray(value)) return '[' + value.map(canonical).join(',') + ']';
  if (record(value)) return '{' + Object.keys(value).sort().map(key => JSON.stringify(key) + ':' + canonical(value[key])).join(',') + '}';
  if (value === null || typeof value === 'string' || typeof value === 'boolean' || typeof value === 'number' && Number.isSafeInteger(value)) return JSON.stringify(value);
  return reject();
}
export const statementBytes = (value: PromotionStatement) => Buffer.from(canonical(value) + '\n');
const jsonBytes = (value: unknown) => Buffer.from(canonical(value) + '\n');
const inside = (base: string, target: string) => { const relative = path.relative(base, target); return !relative || relative !== '..' && !relative.startsWith('..' + path.sep) && !path.isAbsolute(relative); };
function parse(bytes: Buffer): unknown { try { return JSON.parse(bytes.toString('utf8')); } catch { return reject(); } }

// Operator-selected files are data. Never import/execute their contents; deny links
// at every path component, bound reads, and verify the opened file stayed stable.
async function regularFile(name: string, maximum: number, privateInput = false): Promise<Buffer> {
  if (!path.isAbsolute(name)) reject();
  const absolute = path.resolve(name);
  let cursor = path.parse(absolute).root;
  for (const part of absolute.slice(cursor.length).split(path.sep).filter(Boolean)) { cursor = path.join(cursor, part); if ((await lstat(cursor)).isSymbolicLink()) reject(); }
  const file = await open(absolute, constants.O_RDONLY | (process.platform === 'win32' ? 0 : constants.O_NOFOLLOW));
  try {
    const before = await file.stat();
    if (!before.isFile() || before.size < 1 || before.size > maximum || privateInput && process.platform !== 'win32' && (before.mode & 0o077)) reject();
    const bytes = Buffer.alloc(before.size); let offset = 0;
    while (offset < bytes.length) { const result = await file.read(bytes, offset, bytes.length - offset, offset); if (!result.bytesRead) reject(); offset += result.bytesRead; }
    const after = await file.stat();
    if (before.dev !== after.dev || before.ino !== after.ino || before.size !== after.size || before.mtimeMs !== after.mtimeMs || before.ctimeMs !== after.ctimeMs) reject();
    return bytes;
  } finally { await file.close(); }
}
async function policy(name: string, expected: string, repository?: string): Promise<TrustPolicy> {
  if (!hash(expected) || repository && inside(await realpath(repository), path.resolve(name))) reject();
  const bytes = await regularFile(name, 65536); if (sha(bytes) !== expected) reject();
  const value = parse(bytes); exact(value, ['schema_version', 'organization_id', 'approvers']);
  if (value.schema_version !== 1 || typeof value.organization_id !== 'string' || !uuid.test(value.organization_id) || !Array.isArray(value.approvers) || !value.approvers.length || value.approvers.length > 32) reject();
  const seen = new Set<string>();
  for (const item of value.approvers) {
    exact(item, ['key_id', 'actor_id', 'public_key_spki_base64', 'stages']);
    if (!text(item.key_id, 80) || seen.has(item.key_id) || typeof item.actor_id !== 'string' || !uuid.test(item.actor_id) || !text(item.public_key_spki_base64, 1024) || !Array.isArray(item.stages) || !item.stages.length || new Set(item.stages).size !== item.stages.length || item.stages.some(stage => !stages.includes(stage as ReleaseStage))) reject();
    const key = createPublicKey({ key: Buffer.from(item.public_key_spki_base64, 'base64'), type: 'spki', format: 'der' }); if (key.asymmetricKeyType !== 'ed25519') reject();
    seen.add(item.key_id);
  }
  return value as unknown as TrustPolicy;
}
function validateInput(value: unknown): asserts value is PromotionInput {
  exact(value, ['skill_id', 'stage', 'inspection', 'approval', 'evaluation', 'evidence']);
  if (typeof value.skill_id !== 'string' || !/^[a-z][a-z0-9-]{1,63}$/.test(value.skill_id) || !stages.includes(value.stage as ReleaseStage)) reject();
  const inspection = value.inspection; if (!record(inspection)) reject();
  const inspectionKeys = ['skill_id', 'profile_id', 'model', 'working_directory', 'mcp_endpoint'];
  exact(inspection, Object.hasOwn(inspection, 'api_base_url') ? [...inspectionKeys, 'api_base_url'] : inspectionKeys);
  if (inspection.skill_id !== value.skill_id || typeof inspection.profile_id !== 'string' || !uuid.test(inspection.profile_id) || !text(inspection.model, 101) || typeof inspection.working_directory !== 'string' || !path.isAbsolute(inspection.working_directory) || !text(inspection.mcp_endpoint, 1024) || Object.hasOwn(inspection, 'api_base_url') && !text(inspection.api_base_url, 1024)) reject();
  const approval = value.approval; exact(approval, ['organization_id', 'actor_id', 'key_id', 'approved_at', 'reference', 'reason']);
  if (typeof approval.organization_id !== 'string' || !uuid.test(approval.organization_id) || typeof approval.actor_id !== 'string' || !uuid.test(approval.actor_id) || !text(approval.key_id, 80) || !text(approval.reference) || !text(approval.reason) || typeof approval.approved_at !== 'string' || !/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/.test(approval.approved_at) || !Number.isFinite(Date.parse(approval.approved_at)) || new Date(approval.approved_at).toISOString().replace('.000Z', 'Z') !== approval.approved_at || Date.parse(approval.approved_at) > Date.now() + 300000) reject();
  const evaluation = value.evaluation; exact(evaluation, ['kind', 'set_version', 'set_sha256', 'results_sha256', 'reference', 'passed', 'failed', 'skipped']);
  if (!['controlled_code', 'real_model'].includes(evaluation.kind as string) || !text(evaluation.set_version) || !hash(evaluation.set_sha256) || !hash(evaluation.results_sha256) || !text(evaluation.reference)) reject();
  for (const number of [evaluation.passed, evaluation.failed, evaluation.skipped]) if (typeof number !== 'number' || !Number.isSafeInteger(number) || number < 0 || number > 10000) reject();
  if ((evaluation.passed as number) < 1 || evaluation.failed !== 0 || evaluation.skipped !== 0 || value.stage !== 'tested' && evaluation.kind !== 'real_model') reject();
  const evidence = value.evidence; exact(evidence, ['dataset', 'results', 'native_isolation', 'model_contract', 'business_approval']);
  for (const item of Object.values(evidence)) { exact(item, ['path', 'sha256']); if (typeof item.path !== 'string' || !path.isAbsolute(item.path) || !hash(item.sha256)) reject(); }
  if ((evidence.dataset as EvidenceFile).sha256 !== evaluation.set_sha256 || (evidence.results as EvidenceFile).sha256 !== evaluation.results_sha256) reject();
}
function authorize(statement: PromotionStatement, trust: TrustPolicy, signature?: string) {
  const approval = statement.approval, key = trust.approvers.find(item => item.key_id === approval.key_id);
  if (trust.organization_id !== approval.organization_id || !key || key.actor_id !== approval.actor_id || !key.stages.includes(statement.stage)) reject();
  if (signature !== undefined) {
    if (!/^[A-Za-z0-9+/]{86}==$/.test(signature)) reject();
    if (!verify(null, statementBytes(statement), createPublicKey({ key: Buffer.from(key.public_key_spki_base64, 'base64'), type: 'spki', format: 'der' }), Buffer.from(signature, 'base64'))) reject();
  }
}
const manifestPath = (id: string) => 'app/skills/' + id + '/manifest.json';
function packageSHA(files: ReadonlyMap<string, Buffer>, manifest: Manifest): string {
  const prefix = 'app/skills/' + manifest.skill_id + '/', digest = createHash('sha256');
  for (const [name, file] of [['manifest', prefix + 'manifest.json'], ['common.schema', 'app/skills/common.schema.json'], ['manifest.schema', 'app/skills/manifest.schema.json'], ['input.schema', prefix + manifest.input_schema_ref], ['output.schema', prefix + manifest.output_schema_ref], ['instructions', 'docs/skills/' + manifest.instructions_ref], ...[...manifest.reference_docs].sort().map(ref => [ref, 'docs/skills/' + ref])]) {
    const bytes = files.get(file); if (!bytes) reject(); digest.update(name + '\0').update(bytes).update('\0');
  }
  return digest.digest('hex');
}
const rows = (files: ReadonlyMap<string, Buffer>): FileRow[] => [...files].sort(([a], [b]) => a < b ? -1 : a > b ? 1 : 0).map(([name, bytes]) => ({ path: name, sha256: sha(bytes), bytes: bytes.length }));
function promotedFiles(source: Snapshot, stage: ReleaseStage): Map<string, Buffer> {
  const files = new Map(source.files); files.set('source-manifest.json', source.files.get(manifestPath(source.manifest.skill_id))!);
  files.set(manifestPath(source.manifest.skill_id), Buffer.from(JSON.stringify({ ...source.manifest, state: stage }, null, 2) + '\n')); return files;
}
async function sourceSnapshot(repository: string, skillID: string): Promise<Snapshot> {
  const catalog = await loadSkills(repository), skill = catalog.get(skillID); if (!skill || skill.manifest.state !== 'draft') reject();
  const manifest = skill.manifest as Manifest;
  const names = [manifestPath(skillID), 'app/skills/common.schema.json', 'app/skills/manifest.schema.json', 'app/skills/' + skillID + '/' + manifest.input_schema_ref, 'app/skills/' + skillID + '/' + manifest.output_schema_ref, 'docs/skills/' + manifest.instructions_ref, ...manifest.reference_docs.map(ref => 'docs/skills/' + ref)];
  const files = new Map<string, Buffer>(); for (const name of names) files.set(name, await regularFile(path.join(repository, name), 65536));
  const sourceSHA = packageSHA(files, manifest); if (sourceSHA !== skill.sha256) reject();
  return { files, manifest, sourceSHA };
}
function receipt(source: Snapshot, history: SignedApproval[]): ReleaseReceipt {
  return { schema_version: 1, source_files: rows(source.files), files: rows(promotedFiles(source, history[history.length - 1].statement.stage)), history };
}
async function directoryFiles(root: string, relative = '', budget = { remaining: 64 }): Promise<string[]> {
  if (relative.split('/').length > 8) reject();
  const entries = await readdir(path.join(root, relative), { withFileTypes: true }); if (entries.length > 32) reject();
  const result: string[] = []; for (const item of entries) {
    if (--budget.remaining < 0) reject();
    const name = relative ? relative + '/' + item.name : item.name; if (item.isSymbolicLink() || item.name.includes('\\')) reject();
    if (item.isDirectory()) result.push(...await directoryFiles(root, name, budget)); else if (item.isFile()) result.push(name); else reject();
    if (result.length > 32) reject();
  } return result.sort();
}
export async function verifySkillRelease(directory: string, trustPath: string, trustSHA: string, expectedReceiptSHA: string, repository?: string) {
  if (!hash(expectedReceiptSHA) || !path.isAbsolute(directory) || (await lstat(directory)).isSymbolicLink()) reject();
  const absolute = path.resolve(directory), raw = await regularFile(path.join(absolute, 'release.json'), 262144), root = await realpath(absolute);
  if (sha(raw) !== expectedReceiptSHA) reject(); const value = parse(raw); exact(value, ['schema_version', 'source_files', 'files', 'history']);
  if (value.schema_version !== 1 || !Array.isArray(value.history) || !value.history.length || value.history.length > 3) reject();
  const trust = await policy(trustPath, trustSHA, repository), history = value.history as SignedApproval[];
  const first = history[0]; if (!record(first) || !record(first.statement) || typeof first.statement.skill_id !== 'string' || !/^[a-z][a-z0-9-]{1,63}$/.test(first.statement.skill_id)) reject();
  const id = first.statement.skill_id;
  const draftBytes = await regularFile(path.join(root, 'source-manifest.json'), 65536), draft = parse(draftBytes);
  if (!record(draft) || draft.state !== 'draft' || draft.skill_id !== id) reject();
  // The normal package loader validates the candidate's manifest, schemas, paths
  // and tool policy before any signature is accepted. No candidate code runs.
  const actualFiles = await directoryFiles(root);
  const candidate = (await loadSkills(root)).get(id); if (!candidate) reject();
  const sourceFiles = new Map<string, Buffer>();
  const names = [manifestPath(id), 'app/skills/common.schema.json', 'app/skills/manifest.schema.json', 'app/skills/' + id + '/' + candidate.manifest.input_schema_ref, 'app/skills/' + id + '/' + candidate.manifest.output_schema_ref, 'docs/skills/' + candidate.manifest.instructions_ref, ...candidate.manifest.reference_docs.map(ref => 'docs/skills/' + ref)];
  for (const name of names) sourceFiles.set(name, name === manifestPath(id) ? draftBytes : await regularFile(path.join(root, name), 65536));
  const source: Snapshot = { files: sourceFiles, manifest: draft as unknown as Manifest, sourceSHA: packageSHA(sourceFiles, candidate.manifest as Manifest) };
  if (canonical(rows(sourceFiles)) !== canonical(value.source_files)) reject();
  for (let index = 0; index < history.length; index++) {
    const signed = history[index]; exact(signed, ['statement', 'signature_base64']);
    const statement = signed.statement as PromotionStatement;
    exact(statement, ['schema_version', 'skill_id', 'skill_version', 'stage', 'source_skill_sha256', 'candidate_skill_sha256', 'parent_receipt_sha256', 'profile', 'allowed_tools', 'limits', 'approval', 'evaluation', 'evidence', 'trust_policy_sha256', 'authority', 'actual_model_invoked_by_producer']);
    exact(statement.profile, ['id', 'skill_id', 'skill_version', 'skill_sha256', 'runtime_version', 'configuration_sha256', 'telegram_configuration_sha256', 'telegram_write_configuration_sha256']);
    const stage = stages[index], expectedFiles = promotedFiles(source, stage);
    if (statement.schema_version !== 1 || statement.stage !== stage || statement.skill_id !== id || statement.skill_version !== candidate.manifest.version || statement.source_skill_sha256 !== source.sourceSHA || statement.candidate_skill_sha256 !== packageSHA(expectedFiles, candidate.manifest as Manifest) || statement.trust_policy_sha256 !== trustSHA || statement.authority !== 'external-signed-approval' || statement.actual_model_invoked_by_producer !== false || statement.parent_receipt_sha256 !== (index ? sha(jsonBytes(receipt(source, history.slice(0, index)))) : null)) reject();
    if (canonical(statement.allowed_tools) !== canonical(candidate.manifest.allowed_tools) || canonical(statement.limits) !== canonical({ max_tool_calls: candidate.manifest.max_tool_calls, timeout_seconds: candidate.manifest.timeout_seconds })) reject();
    // Validate signed external assertions through the same strict input shape;
    // original evidence paths are deliberately not copied into public receipts.
    const syntheticPaths = Object.fromEntries(Object.entries(statement.evidence).map(([key, digest]) => [key, { path: path.join(root, 'attestation-only'), sha256: digest }]));
    validateInput({ skill_id: id, stage, inspection: { skill_id: id, profile_id: statement.profile.id, model: 'verification-placeholder', working_directory: root, mcp_endpoint: 'http://127.0.0.1:19991/internal/v1/agent-mcp' }, approval: statement.approval, evaluation: statement.evaluation, evidence: syntheticPaths });
    if (statement.profile.skill_id !== id || statement.profile.skill_version !== candidate.manifest.version || statement.profile.skill_sha256 !== statement.candidate_skill_sha256 || statement.profile.runtime_version !== 'codex-sdk-0.164.0' || !hash(statement.profile.configuration_sha256) || ![statement.profile.telegram_configuration_sha256, statement.profile.telegram_write_configuration_sha256].every(v => v === null || hash(v))) reject();
    if (index && (canonical({ ...statement.profile, skill_sha256: '' }) !== canonical({ ...history[0].statement.profile, skill_sha256: '' }) || statement.approval.organization_id !== history[0].statement.approval.organization_id || Date.parse(statement.approval.approved_at) < Date.parse(history[index - 1].statement.approval.approved_at))) reject();
    if (typeof signed.signature_base64 !== 'string') reject();
    authorize(statement, trust, signed.signature_base64);
  }
  const last = history[history.length - 1].statement, expected = promotedFiles(source, last.stage);
  if (candidate.manifest.state !== last.stage || candidate.sha256 !== last.candidate_skill_sha256 || canonical(rows(expected)) !== canonical(value.files) || !raw.equals(jsonBytes(receipt(source, history))) || canonical(actualFiles) !== canonical([...expected.keys(), 'release.json'].sort())) reject();
  for (const [name, bytes] of expected) if (!(await regularFile(path.join(root, name), 65536)).equals(bytes)) reject();
  if (repository) { const current = await sourceSnapshot(await realpath(repository), id); if (current.sourceSHA !== source.sourceSHA || canonical(rows(current.files)) !== canonical(rows(sourceFiles))) reject(); }
  return { root, source, receipt: receipt(source, history), summary: { skill_id: id, skill_version: candidate.manifest.version, stage: last.stage, source_skill_sha256: source.sourceSHA, skill_sha256: candidate.sha256, receipt_sha256: expectedReceiptSHA, trust_policy_sha256: trustSHA, files: rows(expected), actual_model_invoked_by_producer: false } };
}
export async function describePromotion(repository: string, input: PromotionInput, trustPath: string, trustSHA: string, parent?: { directory: string; sha256: string }) {
  validateInput(input); const root = await realpath(repository), trust = await policy(trustPath, trustSHA, root), source = await sourceSnapshot(root, input.skill_id);
  const history: SignedApproval[] = [];
  if (input.stage !== 'tested') {
    if (!parent) reject(); const previous = await verifySkillRelease(parent.directory, trustPath, trustSHA, parent.sha256, root);
    if (previous.summary.skill_id !== input.skill_id || stages.indexOf(previous.summary.stage) + 1 !== stages.indexOf(input.stage)) reject(); history.push(...previous.receipt.history);
  } else if (parent) reject();
  const evidence = {} as PromotionStatement['evidence'];
  for (const [name, file] of Object.entries(input.evidence)) { if (sha(await regularFile(file.path, 32 << 20)) !== file.sha256) reject(); evidence[name as keyof typeof evidence] = file.sha256; }
  const profile = await describeProfile(input.inspection, root), files = promotedFiles(source, input.stage), candidateSHA = packageSHA(files, source.manifest);
  if (profile.missing_tools.length || profile.profile.skill_sha256 !== source.sourceSHA || profile.profile.runtime_version !== 'codex-sdk-0.164.0') reject();
  const statement: PromotionStatement = { schema_version: 1, skill_id: input.skill_id, skill_version: source.manifest.version, stage: input.stage, source_skill_sha256: source.sourceSHA, candidate_skill_sha256: candidateSHA, parent_receipt_sha256: parent?.sha256 ?? null, profile: { ...profile.profile, skill_sha256: candidateSHA }, allowed_tools: [...source.manifest.allowed_tools], limits: { max_tool_calls: source.manifest.max_tool_calls, timeout_seconds: source.manifest.timeout_seconds }, approval: input.approval, evaluation: input.evaluation, evidence, trust_policy_sha256: trustSHA, authority: 'external-signed-approval', actual_model_invoked_by_producer: false };
  if (history.length && (canonical({ ...statement.profile, skill_sha256: '' }) !== canonical({ ...history[0].statement.profile, skill_sha256: '' }) || statement.approval.organization_id !== history[0].statement.approval.organization_id || Date.parse(statement.approval.approved_at) < Date.parse(history[history.length - 1].statement.approval.approved_at))) reject();
  authorize(statement, trust); return { statement, source, history };
}
export async function promoteSkill(repository: string, input: PromotionInput, approval: SignedApproval, trustPath: string, trustSHA: string, output: string, parent?: { directory: string; sha256: string }) {
  exact(approval, ['statement', 'signature_base64']);
  if (typeof approval.signature_base64 !== 'string') reject();
  const planned = await describePromotion(repository, input, trustPath, trustSHA, parent);
  if (!statementBytes(planned.statement).equals(statementBytes(approval.statement))) reject();
  authorize(planned.statement, await policy(trustPath, trustSHA, repository), approval.signature_base64);
  const root = await realpath(repository), destination = path.resolve(output), owner = await realpath(path.dirname(destination));
  if (!path.isAbsolute(output) || inside(root, destination) || destination !== path.join(owner, path.basename(destination))) reject();
  const current = await sourceSnapshot(root, input.skill_id); if (canonical(rows(current.files)) !== canonical(rows(planned.source.files))) reject();
  const history = [...planned.history, approval], release = receipt(planned.source, history), data = jsonBytes(release), files = promotedFiles(planned.source, input.stage);
  await mkdir(destination, { mode: 0o700 }); // Exclusive: never reuse or replace a candidate.
  try {
    for (const [name, bytes] of files) { const file = path.join(destination, name); await mkdir(path.dirname(file), { recursive: true, mode: 0o700 }); await writeFile(file, bytes, { flag: 'wx', mode: 0o400 }); }
    await writeFile(path.join(destination, 'release.json'), data, { flag: 'wx', mode: 0o400 });
    const verified = await verifySkillRelease(destination, trustPath, trustSHA, sha(data), root);
    for (const name of await directoryFiles(destination)) await chmod(path.join(destination, name), 0o444);
    const directories = new Set<string>([destination]); for (const name of files.keys()) { let directory = path.dirname(path.join(destination, name)); while (inside(destination, directory)) { directories.add(directory); if (directory === destination) break; directory = path.dirname(directory); } }
    for (const directory of [...directories].sort((a, b) => b.length - a.length)) await chmod(directory, 0o555);
    return verified.summary;
  } catch (error) {
    // Only this newly created, private directory is owned by this invocation.
    const restore = async (directory: string): Promise<void> => { await chmod(directory, 0o700); for (const item of await readdir(directory, { withFileTypes: true })) { if (item.isSymbolicLink()) reject(); if (item.isDirectory()) await restore(path.join(directory, item.name)); else await chmod(path.join(directory, item.name), 0o600); } };
    await restore(destination); await rm(destination, { recursive: true }); throw error;
  }
}
function argumentsFrom(argv: string[]) {
  const action = argv.shift(); if (!['describe', 'promote', 'inspect'].includes(action ?? '')) reject();
  const values = new Map<string, string>(); for (let i = 0; i < argv.length; i += 2) { if (!argv[i].startsWith('--') || values.has(argv[i]) || !argv[i + 1] || argv[i + 1].startsWith('--')) reject(); values.set(argv[i], argv[i + 1]); }
  const allowed = ['--repository', '--input', '--trust-policy', '--trust-sha256', '--parent', '--parent-sha256', '--approval', '--output', '--candidate', '--candidate-sha256']; if ([...values.keys()].some(key => !allowed.includes(key))) reject();
  const get = (key: string) => { const value = values.get(key); if (!value) return reject(); return value; };
  return { action, values, get };
}
async function main() {
  const { action, values, get } = argumentsFrom(process.argv.slice(2)), trustPath = get('--trust-policy'), trustSHA = get('--trust-sha256'), repository = get('--repository');
  if (action === 'inspect') { console.log(JSON.stringify((await verifySkillRelease(get('--candidate'), trustPath, trustSHA, get('--candidate-sha256'), repository)).summary)); return; }
  const raw = parse(await regularFile(get('--input'), 65536, true)); validateInput(raw);
  if (values.has('--parent') !== values.has('--parent-sha256')) reject(); const parent = values.has('--parent') ? { directory: get('--parent'), sha256: get('--parent-sha256') } : undefined;
  if (action === 'describe') { const result = await describePromotion(repository, raw, trustPath, trustSHA, parent); const output = get('--output'), absolute = path.resolve(output), owner = await realpath(path.dirname(absolute)); if (!path.isAbsolute(output) || inside(await realpath(repository), absolute) || absolute !== path.join(owner, path.basename(absolute))) reject(); await writeFile(absolute, statementBytes(result.statement), { flag: 'wx', mode: 0o600 }); console.log(JSON.stringify({ stage: raw.stage, statement_sha256: sha(statementBytes(result.statement)), candidate_skill_sha256: result.statement.candidate_skill_sha256, actual_model_invoked_by_producer: false, approved: false })); return; }
  const signed = parse(await regularFile(get('--approval'), 262144, true)); exact(signed, ['statement', 'signature_base64']); console.log(JSON.stringify(await promoteSkill(repository, raw, signed as unknown as SignedApproval, trustPath, trustSHA, get('--output'), parent)));
}
if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) main().catch(() => { process.stderr.write('Controlled Skill release rejected; inspect private approved inputs.\n'); process.exitCode = 1; });
