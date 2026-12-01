import { Text, View } from '@tarojs/components';
import { runEvidence, type Run } from '@copypaste/contracts/run-evidence';

export function RunEvidenceSummary({ run }: { run: Run }) {
  const summary = runEvidence(run);
  return <View className="cp-pad"><Text className="cp-title">当前运行证据摘要</Text><Text>{summary.state} · {summary.outcome}</Text>{summary.runID && <Text selectable>运行编号：{summary.runID}</Text>}<Text>{summary.notice}</Text>{summary.receipts.map((receipt, i) => <View key={i}><Text>{receipt.label}：{receipt.status}</Text>{receipt.facts.map((fact, j) => <Text selectable key={j}>{fact}</Text>)}<Text>{receipt.next}</Text></View>)}{summary.unknowns.map((text, i) => <Text key={i}>{text}</Text>)}{summary.resultRefs.length > 0 && <View><Text>返回的结果引用（非执行证明）</Text>{summary.resultRefs.map((ref, i) => <Text selectable key={i}>{ref.label}：{ref.id}{ref.versionID ? ' · 固定版本 ' + ref.versionID : ''}</Text>)}<Text>使用既有准确结果组件查看；不从消息正文构造链接。</Text></View>}</View>;
}
