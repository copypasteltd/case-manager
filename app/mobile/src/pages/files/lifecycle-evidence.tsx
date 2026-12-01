import { Text, View } from '@tarojs/components';
import { fileLifecycleEvidence, fileLifecycleReceiptEvidence, lifecycleCoverageLabel, lifecycleLimits, type LifecycleBoundReceiptPage, type LifecycleCoverage, type LifecycleItem, type LifecyclePlan, type LifecycleScope } from '@copypaste/contracts/file-lifecycle-evidence';
import { Fact, Section, date } from '../../ui';

type SummaryProps = { plan: LifecyclePlan; scope: LifecycleScope; inventory?: LifecycleCoverage };
export function FileLifecycleEvidence({ plan, scope, inventory = 'not_loaded' }: SummaryProps) {
  let summary: ReturnType<typeof fileLifecycleEvidence>;
  try { summary = fileLifecycleEvidence(plan, scope); }
  catch { return <Text className='cp-notice'>当前生命周期清单与读取范围不一致；证据未知，请刷新核对。</Text>; }
  const counts = summary.counts;
  return <Section title='已知对象生命周期证据（只读）'>
    <Text className='cp-paragraph'>{summary.kind_label} · {summary.plan_state_label}</Text>
    <Fact label='读取范围'><Text selectable>{summary.scope.kind === 'folder' ? '目录' : '文件'} {summary.scope.id}</Text></Fact>
    <Fact label='清单 ID / 当前读取修订'><Text className='cp-code' selectable>{summary.plan_id} / {summary.plan_version}</Text></Fact>
    <Fact label='精确目标 ID'><Text className='cp-code' selectable>{summary.target_id}</Text></Fact>
    <Fact label='来源 SHA-256'><Text className='cp-code' selectable>{summary.source_sha256}</Text></Fact>
    <Fact label='固定清单 SHA-256'><Text className='cp-code' selectable>{summary.snapshot_sha256}</Text></Fact>
    {summary.file_id && <Fact label='固定文件 ID / 修订 / 内容序号'><Text className='cp-code' selectable>{summary.file_id} / {summary.file_version} / {summary.seq}</Text></Fact>}
    {summary.folder_id && <Fact label='固定目录 ID / 修订 / 上传修订'><Text className='cp-code' selectable>{summary.folder_id} / {summary.folder_version} / {summary.upload_version}</Text></Fact>}
    <Fact label='观察期结束'><Text>{date(summary.ready_after)}</Text></Fact><Fact label='初次批准'><Text>{summary.approved_at ? date(summary.approved_at) : '未记录批准时间'}</Text></Fact><Fact label='初次批准有效期至'><Text>{date(summary.expires_at)}</Text></Fact><Fact label='最近重新授权序号'><Text>{summary.authorization_sequence ?? '无重新授权记录'}</Text></Fact>
    <Text className='cp-paragraph'>本清单 {counts.total} 项：观察中 {counts.observing} · 已排队 {counts.queued} · 执行中 {counts.executing} · 等待重试 {counts.retry_wait} · 失败 {counts.failed} · 受保护或已停止 {counts.blocked}。</Text>
    <Text className='cp-paragraph'>已确认已知对象不存在 {counts.known_absence} 项；其余 {counts.unknown_absence} 项尚未确认不存在。</Text>
    <Text className='cp-muted cp-paragraph'>清单记录中的 succeeded 与 confirmed_at 共同支持上述确认计数；逐项回执仍须读取当前 generation，不以相近时间借用其他项或旧轮次。</Text>
    <Text className='cp-notice'>{lifecycleLimits.absence}</Text>{summary.plan_state === 'cancelled' && <Text className='cp-notice'>{lifecycleLimits.cancellation}</Text>}
    <Text className='cp-muted cp-paragraph'>清单记录分页：{lifecycleCoverageLabel(inventory)}</Text><Text className='cp-muted cp-paragraph'>{lifecycleLimits.unknown}</Text><Text className='cp-muted cp-paragraph'>{lifecycleLimits.read_only}</Text>
  </Section>;
}

type ReceiptProps = { plan: LifecyclePlan; scope: LifecycleScope; item: LifecycleItem; receipts?: readonly LifecycleBoundReceiptPage[]; coverage: LifecycleCoverage };
export function FileLifecycleReceiptEvidence({ plan, scope, item, receipts, coverage }: ReceiptProps) {
  const evidence = fileLifecycleReceiptEvidence(plan, scope, item, receipts, coverage);
  return <Section title='当前原件精确回执证据（只读）'>
    <Text className='cp-notice'>{evidence.message}</Text>
    {evidence.status !== 'unknown' && <View>
      <Fact label='清单 / 执行项 ID'><Text className='cp-code' selectable>{plan.id} / {item.id}</Text></Fact><Fact label='ordinal / provider / role'><Text>{item.ordinal} / {item.provider} / {item.role ?? '未单列'}</Text></Fact><Fact label='执行项修订 / generation'><Text>{item.version} / {item.generation}</Text></Fact>
      <Text className='cp-muted cp-paragraph'>成员关系来自该执行项的 GET 回执查询绑定；回执自身不含 item ID，不跨项合并。</Text>
      {evidence.rows.map(row => <Fact key={row.id} label={'generation ' + row.generation + ' / attempt ' + row.attempt}><Text className='cp-code' selectable>{row.id}</Text><Text className='cp-paragraph'>{row.generation_relation === 'current' ? '当前轮次' : '历史轮次，不确认当前轮次'} · {row.outcome_label} · {date(row.created_at)}</Text>{row.safe_reason && <Text className='cp-muted cp-paragraph'>{row.safe_reason}</Text>}</Fact>)}
      {evidence.coverage === 'complete' && evidence.rows.length === 0 && <Text className='cp-muted cp-paragraph'>该查询当前没有回执；这不确认对象不存在。</Text>}
    </View>}
    <Text className='cp-muted cp-paragraph'>回执分页：{lifecycleCoverageLabel(evidence.coverage)}</Text><Text className='cp-muted cp-paragraph'>{lifecycleLimits.absence}</Text>
  </Section>;
}
