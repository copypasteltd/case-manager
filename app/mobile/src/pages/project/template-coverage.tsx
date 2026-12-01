import { Text, View } from '@tarojs/components';
import { projectTemplateCoverage, type ProjectTemplateCoverageInput } from '@copypaste/contracts/project-template-coverage';
import { Fact } from '../../ui';

/** Read-only facts from the selected template view, never a current-template lookup for an old project. */
export function ProjectTemplateCoverage(props: ProjectTemplateCoverageInput) {
  const value = projectTemplateCoverage(props), identity = value.identity;
  return <View className='cp-pad'><Text className='cp-label'>本修订覆盖／不覆盖</Text><Text className='cp-paragraph'>{value.label}</Text><Text className='cp-small cp-paragraph'>{value.detail}</Text>
    {identity && <><Fact label='模板 ID／系列'><Text className='cp-code'>{identity.id}</Text><Text>{identity.key}</Text></Fact><Fact label='准确修订／记录版本／发布状态'><Text>修订 {identity.revision} · 记录版本 {identity.version} · {({ draft: '草稿（未发布）', published: '已发布', archived: '已停用' })[identity.state]}</Text></Fact><Fact label='发布时点（接口记录）'><Text>{identity.publishedAt ?? '未知：未记录或无法核对，不补造发布时间。'}</Text></Fact><Fact label='content_hash（模板完整内容，非每文件摘要）'><Text className='cp-code'>{identity.contentHash}</Text></Fact></>}
    {value.basis && <Fact label='计划保存的固定依据（不自动替换）'><Text className='cp-code'>{value.basis.id}</Text><Text>发布修订 {value.basis.publishedRevision}</Text><Text className='cp-code'>{value.basis.schemaSHA256}</Text></Fact>}
    {value.facts.map(fact => <Fact key={fact.key} label={fact.label}><Text>{fact.value}</Text></Fact>)}
    {value.files.map(file => <Fact key={file.index} label={(file.folder || '项目资料根目录') + ' / ' + file.name}><Text>{file.key} · {file.mediaType} · {file.bytes ?? '未知'} bytes</Text><Text className='cp-small cp-paragraph'>checksum 来源 unknown（未知）：未提供每文件校验和，不使用模板 content_hash 代替。</Text>{file.issues.length > 0 && <Text className='cp-small cp-paragraph'>声明校验未通过，不承诺生成。</Text>}</Fact>)}
    {value.issues.length > 0 && <View className='cp-notice'><Text>声明校验问题（不承诺生成）</Text>{value.issues.map((issue, index) => <Text className='cp-small cp-paragraph' key={index}>{issue.path}：{issue.message}</Text>)}</View>}
    <Fact label='不覆盖／不代表'>{value.exclusions.map(item => <Text className='cp-small cp-paragraph' key={item}>{item}</Text>)}</Fact>
  </View>;
}
