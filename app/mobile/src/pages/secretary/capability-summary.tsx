import { Text, View } from '@tarojs/components';
import { runtimeCapabilities, type RuntimeOptions } from '@copypaste/contracts/runtime-capabilities';

export function RuntimeCapabilitySummary({ value, error, loading }: { value?: RuntimeOptions; error?: unknown; loading?: boolean }) {
  const summary = runtimeCapabilities(value, error, loading);
  return <View className="cp-pad"><Text className="cp-title">执行能力分层说明</Text><Text>{summary.message}</Text>{summary.layers.filter(layer => layer.label !== '当前会话').map(layer => <View key={layer.label}><Text>{layer.label}：{layer.text}</Text></View>)}{summary.profileIDs.length > 0 && <Text selectable>接口可选配置编号：{summary.profileIDs.join('、')}。请在既有选择框明确选择；此摘要不会代选或更改工具范围。</Text>}</View>;
}
