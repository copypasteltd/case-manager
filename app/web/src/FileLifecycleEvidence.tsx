import { fileLifecycleEvidence, fileLifecycleReceiptEvidence, lifecycleCoverageLabel, lifecycleLimits, type LifecycleBoundReceiptPage, type LifecycleCoverage, type LifecycleItem, type LifecyclePlan, type LifecycleScope } from '@copypaste/contracts/file-lifecycle-evidence';
import { date } from './components';

type SummaryProps = { plan: LifecyclePlan; scope: LifecycleScope; inventory?: LifecycleCoverage };
export function FileLifecycleEvidence({ plan, scope, inventory = 'not_loaded' }: SummaryProps) {
  let summary: ReturnType<typeof fileLifecycleEvidence>;
  try { summary = fileLifecycleEvidence(plan, scope); }
  catch { return <p className="notice warning" role="status">当前生命周期清单与读取范围不一致；证据未知，请刷新核对。</p>; }
  const counts = summary.counts;
  return <section className="panel workflow-card" aria-label="已知对象生命周期证据">
    <h4>已知对象生命周期证据（只读）</h4>
    <p>{summary.kind_label} · {summary.plan_state_label}</p>
    <dl className="file-facts">
      <div className="wide"><dt>读取范围</dt><dd>{summary.scope.kind === 'folder' ? '目录' : '文件'} <code>{summary.scope.id}</code></dd></div>
      <div className="wide"><dt>清单 ID / 当前读取修订</dt><dd><code>{summary.plan_id}</code> / {summary.plan_version}</dd></div>
      <div className="wide"><dt>精确目标 ID</dt><dd><code>{summary.target_id}</code></dd></div>
      <div className="wide"><dt>来源 SHA-256</dt><dd><code>{summary.source_sha256}</code></dd></div>
      <div className="wide"><dt>固定清单 SHA-256</dt><dd><code>{summary.snapshot_sha256}</code></dd></div>
      {summary.file_id && <div className="wide"><dt>固定文件 ID / 修订 / 内容序号</dt><dd><code>{summary.file_id}</code> / {summary.file_version} / {summary.seq}</dd></div>}
      {summary.folder_id && <div className="wide"><dt>固定目录 ID / 修订 / 上传修订</dt><dd><code>{summary.folder_id}</code> / {summary.folder_version} / {summary.upload_version}</dd></div>}
      <div><dt>观察期结束</dt><dd>{date(summary.ready_after)}</dd></div>
      <div><dt>初次批准</dt><dd>{summary.approved_at ? date(summary.approved_at) : '未记录批准时间'}</dd></div>
      <div><dt>初次批准有效期至</dt><dd>{date(summary.expires_at)}</dd></div>
      <div><dt>最近重新授权序号</dt><dd>{summary.authorization_sequence ?? '无重新授权记录'}</dd></div>
    </dl>
    <p>本清单 {counts.total} 项：观察中 {counts.observing} · 已排队 {counts.queued} · 执行中 {counts.executing} · 等待重试 {counts.retry_wait} · 失败 {counts.failed} · 受保护或已停止 {counts.blocked}。</p>
    <p><strong>已确认已知对象不存在 {counts.known_absence} 项；其余 {counts.unknown_absence} 项尚未确认不存在。</strong></p>
    <p className="muted">清单记录中的 succeeded 与 confirmed_at 共同支持上述确认计数；逐项回执仍须单独读取当前 generation，不能以相近时间借用其他项或旧轮次。</p>
    <p className="notice neutral">{lifecycleLimits.absence}</p>
    {summary.plan_state === 'cancelled' && <p className="notice neutral">{lifecycleLimits.cancellation}</p>}
    <p className="muted">清单记录分页：{lifecycleCoverageLabel(inventory)}</p>
    <p className="muted">{lifecycleLimits.unknown}</p><p className="muted">{lifecycleLimits.read_only}</p>
  </section>;
}

type ReceiptProps = { plan: LifecyclePlan; scope: LifecycleScope; item: LifecycleItem; receipts?: readonly LifecycleBoundReceiptPage[]; coverage: LifecycleCoverage };
export function FileLifecycleReceiptEvidence({ plan, scope, item, receipts, coverage }: ReceiptProps) {
  const evidence = fileLifecycleReceiptEvidence(plan, scope, item, receipts, coverage);
  return <section aria-label="当前原件精确回执证据">
    <h4>当前原件精确回执证据（只读）</h4>
    <p className={evidence.status === 'unknown' ? 'notice warning' : 'notice neutral'} role="status">{evidence.message}</p>
    {evidence.status !== 'unknown' && <>
      <dl className="file-facts"><div className="wide"><dt>清单 / 执行项 ID</dt><dd><code>{plan.id}</code> / <code>{item.id}</code></dd></div><div><dt>ordinal / provider / role</dt><dd>{item.ordinal} / {item.provider} / {item.role ?? '未单列'}</dd></div><div><dt>执行项修订 / generation</dt><dd>{item.version} / {item.generation}</dd></div></dl>
      <p className="muted">成员关系来自该执行项的 GET 回执查询绑定；回执自身不含 item ID，不跨项合并。</p>
      {evidence.rows.map(row => <article key={row.id} className="panel workflow-card"><p><code>{row.id}</code></p><p>generation {row.generation} · attempt {row.attempt} · {row.generation_relation === 'current' ? '当前轮次' : '历史轮次，不确认当前轮次'}</p><p>{row.outcome_label} · {date(row.created_at)}</p>{row.safe_reason && <p className="muted">{row.safe_reason}</p>}</article>)}
      {evidence.coverage === 'complete' && evidence.rows.length === 0 && <p className="muted">该查询当前没有回执；这不确认对象不存在。</p>}
    </>}
    <p className="muted">回执分页：{lifecycleCoverageLabel(evidence.coverage)}</p><p className="muted">{lifecycleLimits.absence}</p>
  </section>;
}
