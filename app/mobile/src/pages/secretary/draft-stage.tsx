import { Text, View } from '@tarojs/components';
import { fileDraftStage, type FileDraftStageInput, type FileDraftStageProjection } from '@copypaste/contracts/file-draft-stage';
import { Fact } from '../../ui';

/** Only explains a read snapshot; it never authorizes or sends a recovery command. */
export function FileDraftStage({ projection, ...input }: FileDraftStageInput & { projection?: FileDraftStageProjection }) {
  const stage = projection ?? fileDraftStage(input);
  return <View>
    <Text className='cp-row-title'>{stage.label}</Text>
    <Text className='cp-small cp-paragraph'>{stage.detail}</Text>
    <Text className='cp-notice cp-paragraph'>{stage.selection === 'selectable' ? '现记录允许选择' : stage.selection === 'denied' ? '当前不可选' : '选择资格未知'}：{stage.selectionReason}</Text>
    <Text className='cp-small cp-paragraph'>{stage.originalAuthorization}</Text>
    {stage.references.map(ref => <Fact key={ref.label} label={ref.label}><Text className='cp-code' selectable>{ref.value}</Text></Fact>)}
  </View>;
}
