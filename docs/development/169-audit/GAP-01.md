# GAP-01 — 项目完整管理（169盘点）

- **acceptance_state:** open
- **verification_state:** partial（所列本机验证已执行，正式／外部验收开放）
- **本轮代码归属：** C169-01／02（确认源码已补齐）

## 依据与覆盖

本记录将[168对应只读审查](<../168-audit/GAP-01.md>)、[168批次交付及修复结论](<../168-batch-functional-closure.md>)和本轮负责人确认的代码／部署变化分开。既有路径为明确复用的源码证据，不宣称169再次逐分支审计、重跑历史用例或完成正式验收。

确认项目模板已有目录、任务与里程碑生产者，但模板文字文件尚无同等初始化闭环。本轮接入最多20份、每份1至48KiB的字面UTF-8 TXT／Markdown；不替换任意Office、模型或外部URL生成。

## implementation_locations

- [project](<../../../app/backend/internal/project>)
- [task_participants.go](<../../../app/backend/internal/project/task_participants.go>)
- [task_inventory.go](<../../../app/backend/internal/workbench/task_inventory.go>)
- [0124_task_collaboration.sql](<../../../app/backend/migrations/0124_task_collaboration.sql>)
- [task-inventory.tsx](<../../../app/mobile/src/pages/home/task-inventory.tsx>)
- [project](<../../../app/mobile/src/pages/project>)
- [ProjectReferenceSelect.tsx](<../../../app/web/src/ProjectReferenceSelect.tsx>)
- [Projects.tsx](<../../../app/web/src/Projects.tsx>)
- [TaskWorkbench.tsx](<../../../app/web/src/TaskWorkbench.tsx>)
- [ProjectCloseout.tsx](<../../../app/web/src/ProjectCloseout.tsx>)
- [0131_closeout_subscription_calendar.sql](<../../../app/backend/migrations/0131_closeout_subscription_calendar.sql>)

### 169具体消费者／本轮重读位置

- [template_files_schema.go](<../../../app/backend/internal/project/template_files_schema.go>)
- [initialization_models.go](<../../../app/backend/internal/project/initialization_models.go>)
- [initialization.go](<../../../app/backend/internal/project/initialization.go>)
- [initialization_worker.go](<../../../app/backend/internal/project/initialization_worker.go>)
- [project_templates.go](<../../../app/backend/internal/files/project_templates.go>)
- [project_initialization.go](<../../../app/backend/internal/httpapi/project_initialization.go>)
- [0137_project_template_files.sql](<../../../app/backend/migrations/0137_project_template_files.sql>)
- [project-initialization.ts](<../../../app/packages/contracts/src/project-initialization.ts>)
- [ProjectTemplatesFiles.tsx](<../../../app/web/src/ProjectTemplatesFiles.tsx>)
- [ProjectInitialization.tsx](<../../../app/web/src/ProjectInitialization.tsx>)
- [initialization.tsx](<../../../app/mobile/src/pages/project/initialization.tsx>)

## 本轮处置与消费边界

- 新增正常迁移137；旧模板省略files，保留旧快照／摘要兼容，不回填既有项目。
- HTTP冻结为GET /projects/{id}/initialization、GET /projects/{id}/initialization/history、POST /projects/{id}/initialization/retry；重试固定expected_version、basis_hash、reason。
- 必须经过普通upload／verify／scan／promotion／Commit，初始化已排队不代表正式版本已创建；worker与普通服务接线及全部消费者完成后才可开始检查。

## current_remaining

有界TXT／Markdown初始化和当前权限／logout／MFA retry／不可变历史的本机单元及HTTP／PG已通过；公司真实模板／角色／结项制度、真实cloud与完整项目旅程仍开放。

## 本轮实际验证与仍未验证

新增模板字面bytes→scan／promotion→firstVersion、disabled扫描拒绝、logout／MFA新attempt retry及不可变history已有真实本机HTTP／PG通过。 统一数字及准确输入以[最终回执](<../../quality/evidence/batch-round-169/169-final-verification.json>)和[验证说明](<../../quality/169-batch-functional-verification.md>)为准。

原生Linux／真实cloud／model／TG／平台／正式Android仍未执行；目标仅工具安装，DB／CA／应用未初始化，部署受本机凭据ACL阻断，不绕过。浏览器daemon失败、无媒体；SSR不是交互证据。所有23正式包保持open，未把源码审查当业务测试。

## repair5之后的补充复核

C169-07已补准确approved event／原session仅供初始化attempt，外层Agent业务权限／审计保持，后续run、人工提交及旧无files兼容。repair6封存2876源后六顶层／30结果通过，隔离PG关闭；修复后包`r-e83b85516908089bd0c654a9`构建验包与新交接5项检查通过。原repair5结果／包保留历史，不重复相加覆盖；[补充处置](<../169-project-plan-followup.md>)与[精确回执](<../../quality/evidence/batch-round-169/169-followup-repair6-verification.json>)为准。没有真实模型／云／TG或目标部署验收，本编号仍open。
