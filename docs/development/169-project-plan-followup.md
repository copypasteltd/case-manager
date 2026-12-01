# 增量169补充：秘书建项目与模板初始化衔接（本机验证通过，部署未执行）

本记录在repair5源码封存及本机验证之后新增，保留原波次、原结果及原产物，不能倒写为初批已经覆盖。

## 已确认的调用链遗漏

- 原[秘书计划工具](<../../app/backend/internal/agent/plan_tools.go#L58-L60>)使用执行Actor并设置RunID；执行Actor从任务持久化身份恢复，不自带人类SessionID。
- [提交计划](<../../app/backend/internal/agent/plan_mutations.go#L46-L52>)将同一Actor交给普通项目创建。
- 当准确模板含新增files时，[初始化入口](<../../app/backend/internal/project/initialization.go#L167-L172>)要求真实交互会话；[会话检查](<../../app/backend/internal/identity/interactive.go#L16-L29>)会拒绝非空RunID，所以该新组合不可执行。
- 不含files时保留原提前返回，旧模板模型建项目不由此失败。当前普通人类模板初始化的已通过证据也不证明这一秘书组合已通过。

## 声明的补充任务C169-07

1. 仅在进程内的准确计划创建路径解析version2、approved、plan_hash／actor匹配的不可变批准回执，取其准确session_id和device_type；不能采用任意仍在线或后来登录的会话。
2. 外层项目命令继续使用原Agent RunID、当前AI／业务权限、原幂等和审计身份。仅模板文件初始化attempt使用经当前事务再次校验的原人类批准会话；不删除普通RequireInteractiveSession门禁。
3. 将原session失效、权限变更、错误计划／任务／模板依据拒绝；已正式提交的项目和准确回执重放不被虚构撤回。
4. 保留旧无files协议、历史迁移、当前四端接口；补真实隔离PG／工具执行的正常与撤销回归，以及普通人工创建回归。
5. 全部补充源／fixture写齐后新封存，再统一收齐本批结果、集中修复并仅复测受影响输入。

## 本批实际验证

- 全部补充源与fixture写齐后封存[repair6源码](<../quality/evidence/batch-round-169/freeze-code-repair6.json>)，共2876份；随后使用独立Windows原生PG18.6集群，运行六个顶层组、30条实际结果，全部通过、无skip。
- [repair6原始回执](<../quality/evidence/batch-round-169/native-windows-repair6.json>)绑定准确源码和补充采集器摘要；测试集群已核对身份并关闭，没有使用生产数据库、云、模型或TG。
- 顶层组为`TestAgentPlans`、`TestAgentProjectTemplateInitialization`、`TestAgentProjectTools`、`TestProjectTemplateInitialization`及两个新增来源边界单元。不能把30加到原99中直接当不重复总数，因普通初始化组有重叠。
- 新增六场景实际证明后续run跨批准device仍绑定原批准session、保留AI审计、公共输入不能注入授权、原session失效不可借新登录、worker停止与新MFA重试、人工计划提交及旧无files兼容。
- 本批未改HTTP schema、迁移或四端协议；客户端、运行器及发布工具先前未受影响的结果保持准确来源，不无差别重跑。

## 产物与外部状态

之前的r-c2f2fccde9c6468ba419fe26、旧最终回执及旧交接ZIP都保留其原来源，**不包含本补充修复**。当前修复后的服务器包为`r-e83b85516908089bd0c654a9`，137份迁移／806文件；构建与独立验包已通过。精确manifest／archive摘要、压缩大小与payload字节口径见[补充产物回执](<../quality/evidence/batch-round-169/169-followup-repair6-verification.json>)。

已重新生成[repair6无凭据交接ZIP](<../../app/.local/batch-round-169/deployment-handoff-repair6/case-manager-169-repair6-handoff.zip>)，含准确服务器包、已验证首装工具、五份发布工具、指南及离线校验器。外层及内层摘要／长度核对与四项拒绝路径共5项检查通过，准确身份见[交接回执](<../quality/evidence/batch-round-169/169-handoff-repair6.json>)；仍不连接服务器、不执行部署、不包含凭据。

服务器凭据目录恢复和Git作者姓名／邮箱仍未收到人工确认；本补充不读取受阻凭据、不连接服务器、不创建Git提交，也不更改systemd最低255或启用无配置cloud／TG／model。全部23项正式验收继续开放。
