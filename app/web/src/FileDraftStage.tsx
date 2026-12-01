import { fileDraftStage, type FileDraftStageInput, type FileDraftStageProjection } from '@copypaste/contracts/file-draft-stage';

/** Read-only evidence; this component deliberately has no command or selection callback. */
export function FileDraftStage({ projection, ...input }: FileDraftStageInput & { projection?: FileDraftStageProjection }) {
  const stage = projection ?? fileDraftStage(input);
  return <section className="conversation-source-preview" aria-label="准确草稿阶段与恢复选择说明" data-draft-stage={stage.phase}>
    <p><strong>{stage.label}</strong></p>
    <p className="form-note">{stage.detail}</p>
    <p className="notice neutral"><strong>{stage.selection === 'selectable' ? '现记录允许选择' : stage.selection === 'denied' ? '当前不可选' : '选择资格未知'}：</strong>{stage.selectionReason}</p>
    <p className="form-note">{stage.originalAuthorization}</p>
    <dl>{stage.references.map(ref => <div key={ref.label}><dt>{ref.label}</dt><dd><code className="full-digest">{ref.value}</code></dd></div>)}</dl>
  </section>;
}
