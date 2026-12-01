# GAP-04 — 文件正文、预览与检索（169盘点）

- **acceptance_state:** open
- **verification_state:** partial（所列本机验证已执行，正式／外部验收开放）
- **本轮代码归属：** 没有新增必修代码项；维持明确Office边界

## 依据与覆盖

本记录将[168对应只读审查](<../168-audit/GAP-04.md>)、[168批次交付及修复结论](<../168-batch-functional-closure.md>)和本轮负责人确认的代码／部署变化分开。既有路径为明确复用的源码证据，不宣称169再次逐分支审计、重跑历史用例或完成正式验收。

本轮重读文件需求、普通Office创建／准确原件有界编辑、秘书Office编辑、移动原件查看与Web片段预览，未确认承诺内新的代码背离。任意高级Office／无损版式编辑不是当前任务。

## implementation_locations

- [files](<../../../app/backend/internal/files>)
- [documenttext](<../../../app/backend/internal/documenttext>)
- [file_session.go](<../../../app/backend/internal/agent/file_session.go>)

### 169具体消费者／本轮重读位置

- [office_author_models.go](<../../../app/backend/internal/files/office_author_models.go>)
- [office_author_service.go](<../../../app/backend/internal/files/office_author_service.go>)
- [office_author_edit.go](<../../../app/backend/internal/files/office_author_edit.go>)
- [agent_office_edit.go](<../../../app/backend/internal/files/agent_office_edit.go>)
- [office_author.go](<../../../app/backend/internal/httpapi/office_author.go>)
- [OfficeAuthor.tsx](<../../../app/web/src/OfficeAuthor.tsx>)
- [office.tsx](<../../../app/mobile/src/pages/files/office.tsx>)
- [view.tsx](<../../../app/mobile/src/pages/content/view.tsx>)
- [view.h5.tsx](<../../../app/mobile/src/pages/content/view.h5.tsx>)

## 本轮处置与消费边界

- 依据：[文件需求矩阵:42–50](<../../requirements/06-files-and-search.md#L42-L50>)明确Office安全预览为候选，不承诺无损原排版修改；[Q-14:28](<../../governance/02-decisions-and-open-questions.md#L28>)要求样本和逐格式冻结。
- [普通编辑限额:13–18](<../../../app/backend/internal/files/office_author_models.go#L13-L18>)为来源≤8MiB、完整工作区≤2000unit／512KiB；[Word只读规则:160–167](<../../../app/backend/internal/files/office_author_edit.go#L160-L167>)保持字段／修订／控件，[包拒绝:119–143](<../../../app/backend/internal/files/office_author_xml.go#L119-L143>)保护危险外链／签名／嵌入对象。[秘书相同适配器:36–55](<../../../app/backend/internal/files/agent_office_edit.go#L36-L55>)另有1MiB、64项／48KiB界限。
- Web候选只展示前10片段；共享移动可把完整校验原件交本机查看器，H5明确不渲染文档。安全页图转换可另立明确需求，但不自动列为本轮必修。

## current_remaining

Q-14格式／真实业务样本逐项验收、PDF／OCR准确性及目标原生引擎安装仍开放；复杂原件版式渲染和更广高级编辑未支持，未获得明确需求前不发明实现任务。

## 本轮实际验证与仍未验证

本轮已按确认任务执行所列本机检查；本编号既有证据按原出处复用，没有重新签署全部业务／正式验收。 统一数字及准确输入以[最终回执](<../../quality/evidence/batch-round-169/169-final-verification.json>)和[验证说明](<../../quality/169-batch-functional-verification.md>)为准。

原生Linux／真实cloud／model／TG／平台／正式Android仍未执行；目标仅工具安装，DB／CA／应用未初始化，部署受本机凭据ACL阻断，不绕过。浏览器daemon失败、无媒体；SSR不是交互证据。所有23正式包保持open，未把源码审查当业务测试。
