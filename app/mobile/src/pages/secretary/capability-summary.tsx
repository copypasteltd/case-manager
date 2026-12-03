import { Text, View } from '@tarojs/components';
import type { RuntimeOptions } from '@copypaste/contracts/runtime-capabilities';
import { currentRuntimeOptions } from '@copypaste/contracts/runtime-readiness';
import { statusFeedback } from '../../platform/components';
import { Action } from '../../ui';

export function RuntimeCapabilitySummary({ value, error, loading, onReload }: { value?: RuntimeOptions; error?: unknown; loading?: boolean; onReload?(): void }) {
  const { summary, nextSteps } = currentRuntimeOptions(value, error, loading);
  return <View className="cp-pad" {...statusFeedback('status')}><Text className="cp-title">执行能力分层说明</Text><Text>{summary.message}</Text>{summary.layers.filter(layer => layer.label !== '当前会话').map(layer => <View key={layer.label}><Text>{layer.label}：{layer.text}</Text></View>)}{summary.profileIDs.length > 0 && <Text selectable>接口可选配置编号：{summary.profileIDs.join('、')}。请在既有选择框明确选择；此摘要不会代选或更改工具范围。</Text>}{nextSteps.map(step => <Text key={step} className="cp-paragraph">{step}</Text>)}{onReload && <Action secondary disabled={loading} onClick={() => { if (!loading) onReload(); }}>重新读取当前配置</Action>}</View>;
}
