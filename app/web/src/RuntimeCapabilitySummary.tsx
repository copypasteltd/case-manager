import { runtimeCapabilities, type RuntimeOptions } from '@copypaste/contracts/runtime-capabilities';

export function RuntimeCapabilitySummary({ value, error, loading }: { value?: RuntimeOptions; error?: unknown; loading?: boolean }) {
  const summary = runtimeCapabilities(value, error, loading);
  return <section className="conversation-source-preview"><h3>执行能力分层说明</h3><p role="status" aria-atomic="true">{summary.message}</p><dl>{summary.layers.filter(layer => layer.label !== '当前会话').map(layer => <div key={layer.label}><dt>{layer.label}</dt><dd>{layer.text}</dd></div>)}</dl>{summary.profileIDs.length > 0 && <p className="form-note">接口可选配置编号：{summary.profileIDs.join('、')}。请在既有选择框明确选择；此摘要不会代选或更改工具范围。</p>}</section>;
}
