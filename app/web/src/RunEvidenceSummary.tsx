import { runEvidence, type Run } from '@copypaste/contracts/run-evidence';

export function RunEvidenceSummary({ run }: { run: Run }) {
  const summary = runEvidence(run);
  return <section className="conversation-source-preview"><h3>当前运行证据摘要</h3><p>{summary.state} · {summary.outcome}</p>{summary.runID && <p>运行编号：<code>{summary.runID}</code></p>}<p className="form-note">{summary.notice}</p>{summary.receipts.map((receipt, i) => <article key={i}><h4>{receipt.label}</h4><p>{receipt.status}</p>{receipt.facts.map((fact, j) => <p key={j}>{fact}</p>)}<p className="form-note">{receipt.next}</p></article>)}{summary.unknowns.map((text, i) => <p className="form-note" key={i}>{text}</p>)}{summary.resultRefs.length > 0 && <div><h4>返回的结果引用（非执行证明）</h4>{summary.resultRefs.map((ref, i) => <p key={i}>{ref.label}：<code>{ref.id}</code>{ref.versionID && <> · 固定版本 <code>{ref.versionID}</code></>}</p>)}<p className="form-note">使用既有准确结果组件查看；不从消息正文构造链接。</p></div>}</section>;
}
