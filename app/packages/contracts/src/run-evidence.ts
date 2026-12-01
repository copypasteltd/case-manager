import type { components } from './api';
import { mutationReceipt, mutationTools } from './mutation';
import { oaRequestReceipt } from './oa-request';
import { postWriteReceipt } from './post-write';
import { businessDraftReceipt } from './business-drafts';
import { businessRevisionReceipt } from './business-revisions';
import { contractBodyAccepted } from './contract-body';
import { fixedDeliveryNavigation } from './fixed-delivery-navigation';

export type Run = components['schemas']['Run'];
export type RunEvidenceRow = { label: string; status: string; evidence: 'observed' | 'unknown'; facts: readonly string[]; next: string };
export type RunEvidenceProjection = {
  runID?: string; state: string; outcome: string; receipts: readonly RunEvidenceRow[];
  resultRefs: readonly { label: string; id: string; versionID?: string }[]; unknowns: readonly string[]; notice: string;
};
const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const sha = /^[0-9a-f]{64}$/;
const id = (v: unknown): v is string => typeof v === 'string' && uuid.test(v);
const hash = (v: unknown): v is string => typeof v === 'string' && sha.test(v);
const integer = (v: unknown): v is number => typeof v === 'number' && Number.isSafeInteger(v) && v > 0;
const object = (v: unknown): Record<string, unknown> => v && typeof v === 'object' && !Array.isArray(v) ? v as Record<string, unknown> : {};
const states: Record<string, string> = { queued: '等待处理', running: '正在处理', awaiting_approval: '等待计划批准', committing: '正在核对提交', succeeded: '运行已结束（成功状态）', failed: '运行失败', cancelled: '运行已取消', interrupted: '运行中断，结果待对账' };
const outcomes: Record<string, string> = { draft: '运行报告：草稿待处理', pending: '运行报告：事项待处理', awaiting_input: '运行报告：等待补充资料', completed: '运行报告：completed（不代表整项业务完成或验收）', conflict: '运行报告：需核对冲突', denied: '运行报告：事项权限不足', failed: '运行报告：事项未完成' };
const labels: Record<string, string> = { file: '文件', folder: '目录', project: '项目', task: '任务', milestone: '里程碑', deliverable: '交付', risk: '风险', issue: '问题', post: '知识文档', request: '申请', contract: '合同', purchase: '采购', claim: '报销', subscription: '订阅', agent_plan: '项目计划', agent_organization_plan: '资料整理计划', agent_fixed_delivery: '固定执行' };
const notice = '这里只投影当前运行返回的证据，不解析消息正文。运行成功、completed、操作受理或入队均不等于整项业务完成、人工验收或实际送达。编号请在下方既有结果组件或普通业务入口查看。';
const unknownRow = (label: string): RunEvidenceRow => ({ label, status: '证据未知或关联不一致', evidence: 'unknown', facts: [], next: '重新读取当前运行，并在既有结果组件核对；不要重复提交。' });
function row(label: string, status: string, v: Record<string, unknown>, facts: string[] = [], next = '请在下方既有准确结果组件核对后续人工动作。'): RunEvidenceRow {
  return { label, status, evidence: 'observed', facts: ['意图摘要 ' + v.intent_sha256, ...(id(v.operation_id) ? ['操作编号 ' + v.operation_id] : []), ...facts], next };
}
function revisionFacts(v: unknown, revisionKey = 'current_revision_id'): string[] {
  const r = object(v); return [...(id(r.id) ? ['结果编号 ' + r.id] : []), ...(integer(r.version) ? ['结果修订 ' + r.version] : []), ...(id(r[revisionKey]) ? ['正式修订编号 ' + r[revisionKey]] : [])];
}
function fileReceipt(v: Record<string, unknown>, update: boolean): boolean {
  const r = object(v.result), f = object(r.file), version = object(r.file_version), target = object(v.target);
  if (!id(v.operation_id) || r.committed !== true || !id(f.id) || !id(version.id) || version.file_id !== f.id || f.current_version_id !== version.id
    || !integer(f.version) || !integer(version.seq) || !hash(version.sha256) || version.source !== 'agent' || version.scan_state !== 'clean'
    || !Array.isArray(v.drafts) || !v.drafts.some(x => { const d = object(x); return id(d.id) && d.result_version_id === version.id && d.content_sha256 === version.sha256 && hash(d.plan_hash); })) return false;
  return update ? f.id === v.file_id && integer(v.file_version) && f.version === v.file_version + 1 && id(v.base_version_id) && version.base_version_id === v.base_version_id
    : id(target.folder_id) && f.folder_id === target.folder_id && f.name === target.name && f.classification === target.classification && version.seq === 1 && version.base_version_id === null && version.media_type === target.media_type;
}
/** Uses only the current Run. No receipts are manufactured from state/outcome or result refs. */
export function runEvidence(run: Run): RunEvidenceProjection {
  const r = object(run), receipts: RunEvidenceRow[] = [], unknowns: string[] = [];
  const valid = id(r.id) && id(r.conversation_id) && id(r.actor_id) && integer(r.version) && r.last_event_seq === r.version;
  const state = typeof r.state === 'string' && Object.prototype.hasOwnProperty.call(states, r.state) ? states[r.state] : '运行状态未知';
  const outcome = typeof r.outcome === 'string' && Object.prototype.hasOwnProperty.call(outcomes, r.outcome) ? outcomes[r.outcome] : '运行结果分类未返回或未知';
  if (!valid) return { state: '当前运行身份或版本未核对', outcome: '运行结果未知', receipts: [], resultRefs: [], unknowns: ['运行身份或事件版本不一致，不能关联结果。'], notice };
  const keys = ['file_update', 'file_create', 'mutation', 'oa_request', 'post_write', 'business_draft', 'business_revision', 'contract_body', 'fixed_delivery'] as const;
  const present = keys.filter(k => r[k] !== undefined && r[k] !== null);
  const mixed = present.length > 1 && !(present.length === 2 && present.includes('contract_body') && present.includes('file_create'));
  for (const key of present) {
    const v = object(r[key]), label = ({ file_update: '准确文件更新', file_create: '准确文件新建', mutation: '准确项目操作', oa_request: '准确OA操作', post_write: '准确知识操作', business_draft: '准确业务草稿新建', business_revision: '准确业务草稿修订', contract_body: '准确合同正文', fixed_delivery: '固定范围或原群投递' })[key];
    if (mixed || v.run_id !== r.id || !hash(v.intent_sha256)) { receipts.push(unknownRow(label)); continue; }
    try {
      if (key === 'fixed_delivery') {
        const nav = fixedDeliveryNavigation(run);
        if (!nav) throw new Error();
        const facts = nav.kind === 'scope_transfer' ? ['计划编号 ' + nav.planID] : ['原请求编号 ' + nav.requestID, '原结果运行编号 ' + nav.sourceRunID, ...(nav.deliveryID ? ['投递编号 ' + nav.deliveryID] : [])];
        receipts.push(row(label, nav.kind === 'scope_transfer' ? (nav.executed ? '已返回普通范围执行回执；旧授权已失效' : '固定计划已授权，尚无执行回执') : nav.operationID ? '已返回原群入队回执；实际送达未知' : '固定片段已授权，尚无入队回执', v, facts, nav.kind === 'notification' ? '在既有固定执行与投递账本核对；入队不代表送达。' : '在既有固定执行组件核对；不重建旧权限链接。'));
      } else if (key === 'file_update' || key === 'file_create') {
        const update = key === 'file_update';
        if (!Array.isArray(v.drafts) || v.drafts.length > 3 || (update && (!id(v.file_id) || !id(v.base_version_id)))) throw new Error();
        if (v.status === 'authorized' && v.operation_id === null && v.result === null) receipts.push(row(label, '已记录授权；尚无正式版本提交回执', v, update ? ['文件编号 ' + v.file_id, '基础版本编号 ' + v.base_version_id] : [], '在既有文件草稿与恢复组件核对；草稿就绪不等于正式提交。'));
        else if (v.status === 'committed' && fileReceipt(v, update)) {
          const result = object(v.result), f = object(result.file), version = object(result.file_version);
          receipts.push(row(label, '已返回正式文件版本回执；不代表业务采纳', v, ['文件编号 ' + f.id, '正式版本编号 ' + version.id, '版本序号 ' + version.seq]));
        } else throw new Error();
      } else if (key === 'mutation') {
        const m = run.mutation!;
        if (!id(v.resource_id) || !mutationTools.some(([tool]) => tool === m.tool) || (v.status === 'committed' && !id(v.operation_id)) || !mutationReceipt(run, { tool: m.tool, arguments: m.arguments })) throw new Error();
        receipts.push(row(label, v.status === 'committed' ? '已返回准确普通操作回执；不代表独立验收' : '已记录准确操作授权；尚无提交回执', v, ['来源编号 ' + v.resource_id, ...revisionFacts(v.result, 'revision_id')]));
      } else if (key === 'post_write') {
        const input = object(v.input);
        if (!['draft_post', 'publish_post'].includes(String(input.tool))) throw new Error();
        if (v.status === 'authorized' && v.operation_id === null && v.result === null) receipts.push(row(label, '已记录知识操作授权；尚无提交回执', v));
        else if (id(object(v.result).id) && id(v.operation_id) && postWriteReceipt(run)) receipts.push(row(label, input.tool === 'publish_post' ? '已返回准确内部发布回执' : '已返回知识草稿回执；不代表已发布', v, revisionFacts(v.result)));
        else throw new Error();
      } else if (key === 'business_draft' || key === 'business_revision') {
        const input = object(v.input);
        if (!['contract', 'purchase', 'claim', 'subscription'].includes(String(input.kind)) || !input.arguments || (key === 'business_revision' && !id(input.resource_id))) throw new Error();
        if (v.status === 'authorized' && v.operation_id === null && v.result === null) receipts.push(row(label, '已记录草稿操作授权；尚无提交回执', v));
        else if (key === 'business_draft' ? businessDraftReceipt(run) : businessRevisionReceipt(run)) receipts.push(row(label, '已返回普通业务草稿回执；待人工核对、提交或审批', v, revisionFacts(v.result, 'revision_id')));
        else throw new Error();
      } else if (key === 'oa_request') {
        if (!['draft_request', 'submit_request', 'draft_business_text'].includes(String(v.tool)) || !id(v.business_id)) throw new Error();
        if (v.status === 'authorized' && v.operation_id === null && v.result === null) receipts.push(row(label, '已记录OA操作授权；尚无普通业务回执', v, ['业务编号 ' + v.business_id]));
        else if (v.tool === 'draft_business_text') {
          const draft = object(v.text_draft), result = object(draft.result);
          if (!hash(draft.draft_sha256)) throw new Error();
          if (v.status === 'drafted' && draft.operation_id === null && draft.result === null && v.operation_id === null && v.result === null) receipts.push(row(label, '已返回文字提案；尚未人工采纳', v));
          else if (v.status === 'adopted' && id(draft.operation_id) && v.operation_id === null && v.result === null && result.id === v.business_id && result.kind === v.kind && integer(object(object(v.before).business).version) && result.version === (object(object(v.before).business).version as number) + 1 && result.project_id === object(object(v.before).business).project_id && result.classification === object(object(v.before).business).classification && id(result.current_revision_id) && result.current_revision_id !== object(object(v.before).business).current_revision_id && hash(result.content_hash)) receipts.push(row(label, '已返回文字采纳回执；不代表审批通过或业务生效', { ...v, operation_id: draft.operation_id }, revisionFacts(result)));
          else throw new Error();
        } else if (id(v.operation_id) && id(object(v.result).id) && id(object(v.result).current_revision_id) && oaRequestReceipt(run)) receipts.push(row(label, v.tool === 'submit_request' ? '已返回送审回执；不代表审批通过' : '已返回申请草稿回执；尚未送审', v, revisionFacts(v.result)));
        else throw new Error();
      } else if (key === 'contract_body') {
        if (!contractBodyAccepted(run, run.contract_body!.input)) throw new Error();
        const file = object(object(v.file).evidence);
        receipts.push(row(label, v.status === 'adopted' ? '已返回准确正文采纳回执；不代表合同已生效' : v.status === 'file_committed' ? '正文文件已提交；尚未采纳进合同' : '已记录正文授权；尚无正文文件回执', v, [...(id(file.version_id) ? ['正文正式版本编号 ' + file.version_id] : []), ...revisionFacts(v.result)]));
      }
    } catch { receipts.push(unknownRow(label)); }
  }
  if (mixed) unknowns.push('同时返回不兼容的专用操作记录，不能把混合回执认作本次准确执行。');
  unknowns.push('通用工具receipt与完整来源链未由当前Run接口返回，未知；result_refs只是引用，不是执行或完成证明。');
  const resultRefs: { label: string; id: string; versionID?: string }[] = [];
  if (r.result_refs !== undefined) {
    if (!Array.isArray(r.result_refs)) unknowns.push('结果引用格式未核对。');
    else for (const value of r.result_refs) {
      const ref = object(value);
      if (!id(ref.id) || (ref.version_id != null && !id(ref.version_id))) { unknowns.push('有结果引用身份不完整，已隐藏该引用。'); continue; }
      resultRefs.push({ label: typeof ref.type === 'string' && Object.prototype.hasOwnProperty.call(labels, ref.type) ? labels[ref.type] : '未知类型引用', id: ref.id, ...(id(ref.version_id) ? { versionID: ref.version_id } : {}) });
    }
  }
  return { runID: r.id as string, state, outcome, receipts, resultRefs, unknowns, notice };
}
