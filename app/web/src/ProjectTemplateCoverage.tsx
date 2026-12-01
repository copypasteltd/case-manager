import { projectTemplateCoverage, type ProjectTemplateCoverageInput } from '@copypaste/contracts/project-template-coverage';

/** Metadata-only consumer of an already-read template. No fetch, mutation, body viewer or initialization flow. */
export function ProjectTemplateCoverage(props: ProjectTemplateCoverageInput) {
  const value = projectTemplateCoverage(props), identity = value.identity;
  return <section className="template-facts" aria-label="本修订覆盖与不覆盖">
    <h4>本修订覆盖／不覆盖</h4><p><strong>{value.label}</strong></p><p className="form-note">{value.detail}</p>
    {identity && <dl><dt>模板 ID／系列</dt><dd><code className="full-digest">{identity.id}</code>{identity.key}</dd><dt>准确修订／记录版本／发布状态</dt><dd>修订 {identity.revision} · 记录版本 {identity.version} · {({ draft: '草稿（未发布）', published: '已发布', archived: '已停用' })[identity.state]}</dd><dt>发布时点（接口记录）</dt><dd>{identity.publishedAt ?? '未知：未记录或无法核对，不补造发布时间。'}</dd><dt>content_hash（模板完整内容，非每文件摘要）</dt><dd><code className="full-digest">{identity.contentHash}</code></dd></dl>}
    {value.basis && <p className="form-note">计划保存的固定依据：<code>{value.basis.id}</code> · 发布修订 {value.basis.publishedRevision}<code className="full-digest">{value.basis.schemaSHA256}</code>仅比较保存的身份，不自动读取或替换当前模板。</p>}
    <dl>{value.facts.map(fact => <div key={fact.key}><dt>{fact.label}</dt><dd>{fact.value}</dd></div>)}</dl>
    {value.files.length > 0 && <div className="table-scroll" tabIndex={0} aria-label="固定文本文件元数据"><table><caption>每文件 UTF-8 bytes 与校验和来源（不重复正文）</caption><thead><tr><th scope="col">固定文件／目标</th><th scope="col">格式／bytes</th><th scope="col">校验和来源</th></tr></thead><tbody>{value.files.map(file => <tr key={file.index}><th scope="row">{file.folder || '项目资料根目录'} / {file.name}<small>{file.key}</small></th><td>{file.mediaType}<br />{file.bytes ?? '未知'} bytes{file.issues.length > 0 && <p className="form-note">声明校验未通过</p>}</td><td>unknown（未知）<small>此模板未提供每文件 checksum，不能使用 content_hash 代替。</small></td></tr>)}</tbody></table></div>}
    {value.issues.length > 0 && <div className="notice neutral"><div><strong>声明校验问题（不承诺生成）</strong><ul>{value.issues.map((issue, index) => <li key={index}>{issue.path}：{issue.message}</li>)}</ul></div></div>}
    <h4>不覆盖／不代表</h4><ul>{value.exclusions.map(item => <li key={item}>{item}</li>)}</ul>
  </section>;
}
