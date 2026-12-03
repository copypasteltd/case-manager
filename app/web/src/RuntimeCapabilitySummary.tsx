import { currentRuntimeOptions } from '@copypaste/contracts/runtime-readiness';
import type { RuntimeOptions } from '@copypaste/contracts/runtime-capabilities';

export function RuntimeCapabilitySummary({ value, error, loading, readiness, onRetry }: { value?: RuntimeOptions; error?: unknown; loading?: boolean; readiness?: ReturnType<typeof currentRuntimeOptions>; onRetry?(): void }) {
  const { summary, nextSteps } = readiness ?? currentRuntimeOptions(value, error, loading);
  return <section className="conversation-source-preview"><h3>执行能力分层说明</h3><p role="status" aria-atomic="true">{summary.message}</p><dl>{summary.layers.filter(layer => layer.label !== '当前会话').map(layer => <div key={layer.label}><dt>{layer.label}</dt><dd>{layer.text}</dd></div>)}</dl>{summary.profileIDs.length > 0 && <p className="form-note">接口可选配置编号：{summary.profileIDs.join('、')}。请在既有选择框明确选择；此摘要不会代选或更改工具范围。</p>}<ul>{nextSteps.map(step => <li key={step}>{step}</li>)}</ul>{onRetry && <button type="button" className="button secondary" disabled={loading} onClick={onRetry}>重新核对当前配置</button>}</section>;
}
