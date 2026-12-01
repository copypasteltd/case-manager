# 当前系统全面迭代优化方案（170评估稿，待批准实施）

> **本轮交付是评估与方案，不是已经执行的优化。** 评审基线为7f948cc4734fb825ec6b4d3ef7bcd0d041cf8eec，应用仍为169／schema137，已部署release为r-f1bca0c9715d9930cd4953d6。未改应用代码、数据库参数、服务或线上配置。下文目标均为建议，不冒称已达到。

## 0. 结论与建议

**可以优化，而且应优先优化；但不建议推翻当前架构，也不建议先扩容或继续堆接口。** 现有优势是事务一致性、权限与原会话边界、准确文件／AI版本约束和原始证据保存；主要改进空间是跨模块调用一致性、用户可理解性、可观测性、可重复部署及文档真相统一。

建议顺序：**先修6项确定性问题 → 统一事实与观测 → 可重复交付 → 按实验调优 → 真实业务与外部接入收口。** 34项提案全部映射回23个有效GAP，不另造与原验收互相冲突的TODO体系。

### 明确保留的约束

- 继续用户批准的内网HTTP；不创建或配置TLS／HTTPS／CA，不修改既有路径权限。Cloudflare由用户后续自行配置。
- 不动原PG14、80／443及无关服务；不重bootstrap线上库、不擅自重启服务器。
- 不调度本地Docker、WSL、虚拟机、模拟器；Web／微信／抖音／Android四端目标都保留。
- 不把真机、实网120GB／网络性能专项、历史迁移／灾备、AI token／费用控制重新设为门槛。应用查询效率与功能超时仍可优化，但不混同被排除的网络专项。
- 不削弱权限、MFA、原会话、版本、幂等、扫描／晋级、审计或lease/fence换速度；不猜删未知对象，不承诺任意Office无损编辑。

## 1. 基线与证据可信度

| 层次 | 已取得事实 | 不能由此推断 |
| --- | --- | --- |
| 源码 | 四个独立领域只读审查＋主线复核，基线7f948cc | 不是本轮完整安全渗透审计，也未重新执行全部业务测试 |
| 已部署 | 内网HTTP、静态Web、API、notification／subscription／report-export及独立PG18.6；[实际回执](<../quality/evidence/batch-round-169/169-http-deployment.json>) | active／ready不等于Worker持续消费或完整业务验收 |
| AI／文件 | 有界Office、准确计划、scan／promotion、恢复及Skill签名候选已有；八源码draft、249不启broker、外部Cloud／TG／model未配置 | 未启用不是缺源码，源码存在也不等于立即可用 |
| 本轮HTTP | 9次串行匿名GET均200；请求gzip的3个hash资源Content-Encoding为空，HTML/API为no-store、hash资源max-age=31536000；[原始记录](<../quality/evidence/optimization-review-170/http-observation.json>) | 不是压测、业务接口p95／p99、视觉或网络性能验收 |
| 新运行统计 | 密码库锁定，未发起本轮SSH，没有新PG／CPU／内存／连接池统计 | 不据配置直接判线上负载、数据库瓶颈或最终参数 |
| 历史build | 复用已部署repair8日志：2203模块，Vite约66.9秒；entry约291.92kB／gzip估算93.70kB，Conversations237.15kB、Files132.93kB、Projects111.58kB | 不是本轮新build；gzip估算不是线上wire bytes或首屏时间 |

配置预算：每个Go进程pool max10/min1，四普通进程理论上限合计40；PG配置80连接／128MB shared_buffers。**这是配置，不是利用率。** 不因宿主内存大直接提高连接数／buffer；该主机有其他业务。来源：[连接池](<../../app/backend/internal/platform/database.go#L20-L39>)、[PG模板](<../../app/deploy/bootstrap/local_server.py#L320-L339>)。

本轮来源分级：①源码可证的不一致；②调用形态已证、收益待测；③现有能力体验提升；④公司制度／用户配置／外部验收依赖。清单逐项标注。候选已去重：不把既有审批／费用／核销、完整待办、懒加载、恢复及MCP筛选重报为未开发。

### 值得保留的架构

- 模块化Go单体与PG继续沿用，目前没有证据要求微服务、Redis、Elastic或Kubernetes。
- 授权先于幂等重放；业务、audit、outbox同事务；签名keyset、report RR与准确快照、lease/fence、append-only迁移均保留。
- Web已有lazy／Suspense／RouteBoundary和React Query；不做基于“没有缓存／没有懒加载”的重构。
- 文件扫描、晋级、正式提交、新run恢复、恢复放弃屏障、保留／引用阻止删除均复用。

## 2. 第一批先做的6项

以下是源码链路可确认的问题，本轮未修复也未执行回归。优先级只表示本次优化顺序，不替换正式GAP等级。OPT-06的P0是**原生CI前置缺陷**，不是线上整体不可用。

| ID | 问题与证据 | 第一轮处理 | 建议验收 |
| --- | --- | --- | --- |
| OPT-01 · P1 | **统一任务清单深链接与Web路由**；[work-inventory.ts:48–51](<../../app/packages/contracts/src/work-inventory.ts#L48-L51>)、[WorkInventory.tsx:6–11](<../../app/web/src/WorkInventory.tsx#L6-L11>) | 统一canonical任务URL，复用现有项目task入口或明确新增解析路由；共享URL与客户端路由契约同批更新。 | 遍历任务四分组：链接打开准确project/task，不落404；移动详情与撤权拒绝保持。 |
| OPT-02 · P1 | **财务提交中的关闭保护与未知结果续接**；[components.tsx:14–30](<../../app/web/src/components.tsx#L14-L30>)、[CostPayment.tsx:25–50](<../../app/web/src/CostPayment.tsx#L25-L50>) | 将pending传入Dialog.busy；统一提交中/结果未知/已确认状态及会话内来源标识与幂等键，不自动重放写入。 | 延迟/丢响应/X/Esc/返回重开不生成新经济意图；原来源和operation可对账；不能声称当前后端已经重复入账。 |
| OPT-03 · P1 | **移动完整待办到期状态机**；[inventory.tsx:9–18](<../../app/mobile/src/pages/home/inventory.tsx#L9-L18>) | 区分initial_loading/paging/expired/error；30秒到期结束busy并允许重核对，旧权限数据继续隐藏。 | fake clock覆盖29–31秒初载/分页交错；到期重试可用、晚到响应不回填、Scope关闭不留永久Busy。 |
| OPT-04 · P1 | **移动首页只读分区故障隔离**；[index.tsx:14–30](<../../app/mobile/src/pages/home/index.tsx#L14-L30>)、[page.ts:6–36](<../../app/mobile/src/platform/page.ts#L6-L36>) | 保留/me共同权限门；将dashboard/notification/business/followup区独立成功、失败、取消和重试。 | 通知摘要单独失败时其他授权区域及导航可用；/me失效或授权epoch变化时整体清空。 |
| OPT-05 · P1 | **财务导出类型创建与列表一致**；[report_query.go:64–78](<../../app/backend/internal/finance/report_query.go#L64-L78>)、[report_export.go:50–80](<../../app/backend/internal/finance/report_export.go#L50-L80>) | 将amortization导出创建/筛选/列表/下载类型集中定义，并同步OpenAPI与四端消费者。 | 每种合法kind创建→列表→状态→下载可达，非法kind仍拒绝；本次未调用真实账户接口验证422。 |
| OPT-06 · P0 | **修复原生CI数据库连接参数遗留**；[native_ci_release.py:69–93](<../../app/scripts/native_ci_release.py#L69-L93>)、[controller.py:96–190](<../../app/deploy/release/controller.py#L96-L190>) | nativeCI不再把完整URI只放PGDATABASE，复用经过验证的显式libpq目标参数适配；合并重复解析实现的发布依赖闭包。 | 纯契约验证argv无密码/URI、host/port/user/db准确；授权隔离原生Linux中实际随机端口和错误默认5432不误连，失败也清理。 |

### 首批风险措辞

- 财务pending可以关闭是已证前端生命周期问题，**不等于已证后端重复入账**；原幂等与永久来源标识不能删除。
- amortization创建／筛选白名单不一致是静态契约缺陷，本轮没有用真实账号实测422。
- CI URI仅放PGDATABASE的问题有同类真实部署失败支持；本轮没有启动nativeCI，后续须隔离原生PG随机端口实证。
- 移动首页故障隔离不包括绕过共同/me权限门；授权变化仍须清空旧资料。

## 3. 完整34项优化清单

[机器可读清单](<170-optimization-backlog.json>)保留证据分类、所有引用、GAP、依赖与责任。S约0.5–2工程人日、M约2–5、L约5–10，仅粗复杂度：共享实现有重叠，不可逐项机械求和；外部配置等待不计开发工期，没有承诺上线日期。

| ID | 优先／波次／量级 | 优化项及处理方向 | 验收／依赖／责任 |
| --- | --- | --- | --- |
| OPT-01 | P1／A／S | **统一任务清单深链接与Web路由**：统一canonical任务URL，复用现有项目task入口或明确新增解析路由；共享URL与客户端路由契约同批更新。<br>证据：[work-inventory.ts:48–51](<../../app/packages/contracts/src/work-inventory.ts#L48-L51>)、[WorkInventory.tsx:6–11](<../../app/web/src/WorkInventory.tsx#L6-L11>)、[App.tsx:158–171](<../../app/web/src/App.tsx#L158-L171>) | 遍历任务四分组：链接打开准确project/task，不落404；移动详情与撤权拒绝保持。<br>依赖：无代码前置；责任：前端＋共享契约 |
| OPT-02 | P1／A／M | **财务提交中的关闭保护与未知结果续接**：将pending传入Dialog.busy；统一提交中/结果未知/已确认状态及会话内来源标识与幂等键，不自动重放写入。<br>证据：[components.tsx:14–30](<../../app/web/src/components.tsx#L14-L30>)、[CostPayment.tsx:25–50](<../../app/web/src/CostPayment.tsx#L25-L50>)、[CostEditor.tsx:18–32](<../../app/web/src/CostEditor.tsx#L18-L32>) | 延迟/丢响应/X/Esc/返回重开不生成新经济意图；原来源和operation可对账；不能声称当前后端已经重复入账。<br>依赖：无代码前置；责任：前端＋财务 |
| OPT-03 | P1／A／S | **移动完整待办到期状态机**：区分initial_loading/paging/expired/error；30秒到期结束busy并允许重核对，旧权限数据继续隐藏。<br>证据：[inventory.tsx:9–18](<../../app/mobile/src/pages/home/inventory.tsx#L9-L18>) | fake clock覆盖29–31秒初载/分页交错；到期重试可用、晚到响应不回填、Scope关闭不留永久Busy。<br>依赖：无代码前置；责任：移动共享端 |
| OPT-04 | P1／A／M | **移动首页只读分区故障隔离**：保留/me共同权限门；将dashboard/notification/business/followup区独立成功、失败、取消和重试。<br>证据：[index.tsx:14–30](<../../app/mobile/src/pages/home/index.tsx#L14-L30>)、[page.ts:6–36](<../../app/mobile/src/platform/page.ts#L6-L36>) | 通知摘要单独失败时其他授权区域及导航可用；/me失效或授权epoch变化时整体清空。<br>依赖：无代码前置；责任：移动共享端 |
| OPT-05 | P1／A／S | **财务导出类型创建与列表一致**：将amortization导出创建/筛选/列表/下载类型集中定义，并同步OpenAPI与四端消费者。<br>证据：[report_query.go:64–78](<../../app/backend/internal/finance/report_query.go#L64-L78>)、[report_export.go:50–80](<../../app/backend/internal/finance/report_export.go#L50-L80>)、[report_export_list.go:13–16](<../../app/backend/internal/finance/report_export_list.go#L13-L16>) | 每种合法kind创建→列表→状态→下载可达，非法kind仍拒绝；本次未调用真实账户接口验证422。<br>依赖：无代码前置；责任：后端＋契约 |
| OPT-06 | P0／A／S | **修复原生CI数据库连接参数遗留**：nativeCI不再把完整URI只放PGDATABASE，复用经过验证的显式libpq目标参数适配；合并重复解析实现的发布依赖闭包。<br>证据：[native_ci_release.py:69–93](<../../app/scripts/native_ci_release.py#L69-L93>)、[controller.py:96–190](<../../app/deploy/release/controller.py#L96-L190>)、[169-target-deployment-followup.md:18–23](<../../docs/development/169-target-deployment-followup.md#L18-L23>) | 纯契约验证argv无密码/URI、host/port/user/db准确；授权隔离原生Linux中实际随机端口和错误默认5432不误连，失败也清理。<br>依赖：无代码前置；责任：发布工程＋后端 |
| OPT-07 | P1／B／M | **请求、池等待、事务和业务结果分层观测**：添加route模板/status/error_code/request_id/release/config维度，采集pool acquire/SQL/事务时间和等待分布，标签禁userID/原SQL/凭据高基数。<br>证据：[server.go:94–106](<../../app/backend/internal/httpapi/server.go#L94-L106>)、[server.go:150–164](<../../app/backend/internal/httpapi/server.go#L150-L164>)、[database.go:20–39](<../../app/backend/internal/platform/database.go#L20-L39>) | 同一请求可定位HTTP/池/SQL/锁瓶颈；错误率分母与统计窗口清楚；无秘密、无权限泄漏。<br>依赖：OPT-06；责任：后端＋运维 |
| OPT-08 | P1／C／M | **按服务的数据库连接预算及有界参数化**：API/通知/订阅/报表分别配置有上下界的pool和deadline，先保持10/1基线再按等待曲线选择；预算含迁移、管理及未来Worker。<br>证据：[database.go:25–30](<../../app/backend/internal/platform/database.go#L25-L30>)、[local_server.py:337–339](<../../app/deploy/bootstrap/local_server.py#L337-L339>) | 在合成受控业务负载记录吞吐/p95/池等待/PGwait；总池上限加预留不超DB可用连接；没有证据不抬80上限。<br>依赖：OPT-07、OPT-12；责任：后端＋运维 |
| OPT-09 | P1／C／M | **文件页内能力和保留信息集合投影**：测20/100条页的DB往返后，将当前页能力/项目可写/hold状态集合计算；不跨请求缓存授权真值。<br>证据：[files.go:53–64](<../../app/backend/internal/files/files.go#L53-L64>)、[files.go:107–146](<../../app/backend/internal/files/files.go#L107-L146>)、[policy.go:18–28](<../../app/backend/internal/authz/policy.go#L18-L28>) | 减少随页长线性增长的往返；公司/项目/trashed/hold/撤权矩阵结果等价；索引只经EXPLAIN确认后追加。<br>依赖：OPT-07；责任：后端＋文件 |
| OPT-10 | P1／C／L | **财务导出与分页的重复重建优化**：分离导出不可变字节与每段当前权限校验；评估导出列表一次projection、避免每段重render/hash完整CSV。<br>证据：[report_export_list.go:36–69](<../../app/backend/internal/finance/report_export_list.go#L36-L69>)、[report_csv.go:135–158](<../../app/backend/internal/finance/report_csv.go#L135-L158>)、[finance_reports.go:108–165](<../../app/backend/internal/httpapi/finance_reports.go#L108-L165>) | 1/8/16MiB合成快照不同chunk数CPU/alloc/SQL曲线改善；相同CSVhash、过期/撤权/来源失效中途仍中断。<br>依赖：OPT-05、OPT-07；责任：后端＋财务 |
| OPT-11 | P1／C／L | **订阅调度公平性与Worker租约契约**：先观测scheduler/claim/执行分段时间，必要时一次projection+有界小批；定义deadline/lease/renew/退出与错误分类，保持fence及去重。<br>证据：[subscription_jobs.go:73–154](<../../app/backend/internal/finance/subscription_jobs.go#L73-L154>)、[subscription_worker.go:33–59](<../../app/backend/cmd/platform/subscription_worker.go#L33-L59>)、[report_export_worker.go:43–60](<../../app/backend/cmd/platform/report_export_worker.go#L43-L60>) | 多组织/时区/1000上下规模不饥饿；重启/锁等待/lease到期旧fence不能提交，不重复账期或副作用。<br>依赖：OPT-07、OPT-12；责任：后端＋作业 |
| OPT-12 | P1／B／M | **按启用consumer监测outbox与作业进展**：监测consumer+EventTypes的未processed数/最老年龄、claim延迟、最后成功、dead/retry；区分未启用/degraded/unknown，不能拿published_at为空当积压。<br>证据：[outbox.go:30–51](<../../app/backend/internal/jobqueue/outbox.go#L30-L51>)、[outbox.go:96–102](<../../app/backend/internal/jobqueue/outbox.go#L96-L102>)、[controller.py:291–304](<../../app/deploy/release/controller.py#L291-L304>) | active但不消费显示degraded；未启用consumer不假告警；每consumer去重及事务语义不变；独立告警通道仍待真实配置。<br>依赖：OPT-07；责任：后端＋运维 |
| OPT-13 | P1／C／M | **PG参数与正常持久性的证据化调优**：只读确认有效设置、shared cache/I/O/temp/locks；在独立原生PG评估buffer/work_mem/checkpoint等单因子曲线，保留fsync/full_page_writes/synchronous_commit。<br>证据：[local_server.py:320–339](<../../app/deploy/bootstrap/local_server.py#L320-L339>)、[local_server.py:612–627](<../../app/deploy/bootstrap/local_server.py#L612-L627>)、[migrate.go:24–68](<../../app/backend/migrations/migrate.go#L24-L68>) | 无业务统计时不改128MB/80基线；有收益且资源预算明确才生成配置新版本；正常提交/重启验证不扩成灾备或历史迁移。<br>依赖：OPT-07、OPT-08；责任：数据库＋运维 |
| OPT-14 | P1／B／M | **普通JSON/refresh功能超时与取消**：合并调用方取消与有界deadline；区分取消/读取超时/写结果未知；refresh singleflight超时释放，不对POST自动重试。<br>证据：[api.ts:18–46](<../../app/web/src/api.ts#L18-L46>)、[taro.ts:4–14](<../../app/mobile/src/platform/taro.ts#L4-L14>) | 永不settle传输替身在讨论时限内结束Busy；写请求原键保留，下载/上传使用独立契约。<br>依赖：OPT-02、OPT-03；责任：Web＋共享契约 |
| OPT-15 | P2／C／M | **统一导航错误、筛选和返回位置**：统一Promise-aware导航及失败反馈；非敏感筛选同步URL，返回恢复分页/滚动，不保存失权资料。<br>证据：[page.ts:38–75](<../../app/mobile/src/platform/page.ts#L38-L75>)、[Projects.tsx:22–33](<../../app/web/src/Projects.tsx#L22-L33>)、[Requests.tsx:24–45](<../../app/web/src/Requests.tsx#L24-L45>) | 拒绝跳转/重复点击/详情返回/前进后退保持输入和上下文，四端canonical目标一致。<br>依赖：OPT-01、OPT-14；责任：四端前端 |
| OPT-16 | P2／C／M | **读状态与领域词汇一致性**：区分初载/后台核对/下一页并保留稳定布局焦点；按领域共享label/tone/description及安全错误details，不继续展示未重核对的敏感旧内容。<br>证据：[WorkInventory.tsx:7–11](<../../app/web/src/WorkInventory.tsx#L7-L11>)、[components.tsx:5–12](<../../app/web/src/components.tsx#L5-L12>)、[ui.tsx:21–31](<../../app/mobile/src/ui.tsx#L21-L31>) | 读屏status/alert可识别；字段错误/到期/无权/未知结果不同；state枚举四端无裸英文，焦点和撤权测试通过。<br>依赖：OPT-03、OPT-04、OPT-14；责任：前端＋设计 |
| OPT-17 | P2／C／M | **静态资源压缩与构建体积预算**：保留已有lazy拆包；先对hash静态JS/CSS生成并核验压缩副本，改本应用renderer而非全局Nginx；按profile设置体积预算。<br>证据：[http-observation.json:1](<../../docs/quality/evidence/optimization-review-170/http-observation.json#L1>)、[App.tsx:11–76](<../../app/web/src/App.tsx#L11-L76>)、[vite.config.ts:9–13](<../../app/web/vite.config.ts#L9-L13>) | 当前主包291916B，构建估算gzip93.70kB，不混同wire/首屏；静态压缩hash/Content-Encoding/Vary正确、HTML/API no-store不变，真实UI指标后测。<br>依赖：OPT-07、OPT-27；责任：Web＋发布 |
| OPT-18 | P1／B／M | **面向管理员的人用能力与启用向导**：从现有描述器/配置/receipt投影源码支持、发布候选、安装启用、当前会话可用；MFA/角色/禁用原因给下一步，不让用户把配置缺失当代码未实现。<br>证据：[runs.go:145–195](<../../app/backend/internal/agent/runs.go#L145-L195>)、[mcp.go:330–349](<../../app/backend/internal/agentworker/mcp.go#L330-L349>)、[08-http-local-server.md:23–33](<../../docs/operations/08-http-local-server.md#L23-L33>) | draft/249/缺provider/无权/未绑定MFA分别准确解释；不显示秘密，不绕过门禁或自动启用。<br>依赖：OPT-31；责任：后端＋四端 |
| OPT-19 | P1／D／M | **AI可信结果与未完成动作证据链**：统一意图→准确来源→工具回执→operation/正式版本→尚需人动作的只读摘要，复用当前强校验，不重造执行器。<br>证据：[execution_results.go:94–141](<../../app/backend/internal/agent/execution_results.go#L94-L141>)、[execution_tools.go:20–34](<../../app/backend/internal/agent/execution_tools.go#L20-L34>)、[ConversationMessages.tsx:137–143](<../../app/web/src/ConversationMessages.tsx#L137-L143>) | succeeded+pending不能显示业务已完成；队列接受不等于送达；失权来源隐藏；不展示CoT/凭据。<br>依赖：OPT-18、OPT-21；责任：AI后端＋四端 |
| OPT-20 | P1／D／M | **草稿恢复资格与文件流水线阶段解释**：投影每草稿可恢复/不可恢复依据及scan/verify/promotion/commit阶段；interrupted先准确对账，恢复仍新run、新会话授权、新scan。<br>证据：[file_recovery.go:172–197](<../../app/backend/internal/agent/file_recovery.go#L172-L197>)、[execution_reconcile.go:99–128](<../../app/backend/internal/agent/execution_reconcile.go#L99-L128>)、[file_update_tools.go:277–340](<../../app/backend/internal/agent/file_update_tools.go#L277-L340>) | 已提交/blocked/放弃不可恢复；原session失效新登录不能接管；无云配置不能伪报clean/已生成，读取不触发重试。<br>依赖：OPT-18、OPT-19；责任：AI＋文件＋四端 |
| OPT-21 | P1／D／L | **脱密外部接入与Skill安装一致性清单**：汇总已有签名/候选/SDK/配置摘要/broker pins/安装回执；公司批准、真实模型/存储/Bot/平台资料分项登记，不自动发布draft。<br>证据：[describe-profile.ts:7–19](<../../app/agent-runtime/src/describe-profile.ts#L7-L19>)、[provision.go:238–305](<../../app/backend/internal/deployment/provision.go#L238-L305>)、[build_native_runtime_release.py:134–169](<../../app/scripts/build_native_runtime_release.py#L134-L169>) | 漂移定位责任层；249仍拒broker；实际成功必须有真实配置和受控调用回执；文档不带secret。<br>依赖：OPT-18、OPT-25、OPT-30；仅未来外部CF origin接入时条件依赖OPT-28，当前内网集成不等待CF；责任：集成＋运维 |
| OPT-22 | P2／D／M | **Office按操作能力与真实样本矩阵**：分别记录读取/提取/创建/精确unit编辑/恢复的支持和限制，关联Q-14样本、OCR误差与引擎版本，不扩成任意Office无损编辑。<br>证据：[file_updates.go:60–92](<../../app/backend/internal/agent/file_updates.go#L60-L92>)、[ConversationFileUpdate.tsx:19–28](<../../app/web/src/ConversationFileUpdate.tsx#L19-L28>) | 不支持特征明确只读/拒绝，摘录不冒充完整diff/版式；公司样本未提供保持待验收。<br>依赖：OPT-20、OPT-21；责任：文件＋业务代表 |
| OPT-23 | P2／D／M | **公司字面模板与业务政策采纳**：意图→目录/任务/里程碑/字面文件覆盖表及公司审批/财务口径决定；每样本固定revision/hash，缺制度不代码猜填。<br>证据：[ProjectTemplatesFiles.tsx:4–19](<../../app/web/src/ProjectTemplatesFiles.tsx#L4-L19>)、[initialization.go:241–270](<../../app/backend/internal/project/initialization.go#L241-L270>) | 旧无files兼容、旧项目不换新模板，不加URL/插值/Office执行；决策人和采纳记录明确。<br>依赖：OPT-18、OPT-31；责任：业务负责人＋产品 |
| OPT-24 | P2／D／M | **已知生命周期屏障与释放证据导航**：串联准确draft/version/plan的恢复→放弃→观察批准→实际清理证明；unknown只说明缺身份/生成者/制度，不给猜删入口。<br>证据：[retention_assessment.go:124–150](<../../app/backend/internal/files/retention_assessment.go#L124-L150>)、[retention_assessment.go:193–211](<../../app/backend/internal/files/retention_assessment.go#L193-L211>)、[file_abandonment.go:58–84](<../../app/backend/internal/agent/file_abandonment.go#L58-L84>) | 放弃不显示空间已释放；unknown不能删除，真实absence必须精确证明，hold/引用/恢复屏障保持。<br>依赖：OPT-20、OPT-21、OPT-23；责任：文件＋运维 |
| OPT-25 | P1／B／M | **统一原生PG工具与动态库闭包**：toolchain manifest绑定工具路径/binary/libpq/扩展/loader环境和身份；root可达及service-user可执行分阶段验证，CI/bootstrap/controller使用同契约。<br>证据：[local_server.py:418–438](<../../app/deploy/bootstrap/local_server.py#L418-L438>)、[local_server.py:469–473](<../../app/deploy/bootstrap/local_server.py#L469-L473>)、[169-http-deployment.json:115–127](<../../docs/quality/evidence/batch-round-169/169-http-deployment.json#L115-L127>) | 系统PG14＋旧0700安装＋独立PG18复制情景不误载；不改已有权限/系统库，不继承任意LD变量，所有失败不留模糊身份。<br>依赖：OPT-06；责任：原生发布工程 |
| OPT-26 | P1／B／L | **可审阅的owned阶段续接代替一次性脚本**：增加inspect-failure→resume-plan→exact-phase resume，不放宽fresh apply；事件绑定源/工具/UID/路径/摘要，只接管可证明本次归属。<br>证据：[local_server.py:485–505](<../../app/deploy/bootstrap/local_server.py#L485-L505>)、[local_server.py:665–747](<../../app/deploy/bootstrap/local_server.py#L665-L747>)、[target-owned-bootstrap-continuation.py:11–23](<../../docs/quality/evidence/batch-round-169/target-owned-bootstrap-continuation.py#L11-L23>) | 每阶段中断重入无重复initDB/secret/role，未知状态继续拒绝，旧失败保留；已部署目标不重新bootstrap。<br>依赖：OPT-25；责任：发布工程 |
| OPT-27 | P1／C／L | **组件DAG、build once与可解释复用**：源码＋lockfile＋工具版本＋flags/profile形成内容键，验证产物后只组装；分清测试输入和运行包输入闭包。<br>证据：[build_production_release.py:21–27](<../../app/scripts/build_production_release.py#L21-L27>)、[build_production_release.py:74–125](<../../app/scripts/build_production_release.py#L74-L125>)、[development_wave.py:68–86](<../../app/scripts/development_wave.py#L68-L86>) | 同键二次组装零编译且digest一致；源码/工具/profile任一变化必须失效；不重标cached为fresh。<br>依赖：OPT-25、OPT-30；责任：构建工程 |
| OPT-28 | P1／D／M | **版本化配置与用户未来CF origin迁移**：分清监听IP/loopback API/外部origin/allowed origins/cookie；用户确定CF域名后生成新不可变configuration版本与脱密diff，原profile保持。<br>证据：[catalog.py:11–38](<../../app/deploy/release/catalog.py#L11-L38>)、[controller.py:391–410](<../../app/deploy/release/controller.py#L391-L410>)、[config.go:60–76](<../../app/backend/internal/platform/config.go#L60-L76>) | 未知域名不猜填；旧/新origin、CSRF、刷新/退出契约完整；本轮不配置CF、TLS、HTTPS或改既有权限。<br>依赖：OPT-18、OPT-31；责任：发布＋Web＋用户配置 |
| OPT-29 | P1／B／M | **普通服务依赖、停止和诊断闭环**：profile级owned DB依赖和就绪策略，结构化诊断unit/restarts/heartbeat/release/config，优雅退出与租约可解释。<br>证据：[catalog.py:149–182](<../../app/deploy/release/catalog.py#L149-L182>)、[local_server.py:355–386](<../../app/deploy/bootstrap/local_server.py#L355-L386>)、[controller.py:291–304](<../../app/deploy/release/controller.py#L291-L304>) | 隔离native情景DB晚启动/短断/worker重启可恢复，无重复事实；目标不擅自reboot或重启无关服务。<br>依赖：OPT-12、OPT-25、OPT-26；责任：后端＋运维 |
| OPT-30 | P1／B／M | **原生CI完整发现、影响集和证据分层**：统一portable/LinuxFS/systemd/业务/客户端套件清单，changed paths→consumer→testIDs→fresh/reused/deferred解释，Linux必测不能隐式skip。<br>证据：[native_ci_release.py:107–115](<../../app/scripts/native_ci_release.py#L107-L115>)、[development_wave.py:68–86](<../../app/scripts/development_wave.py#L68-L86>)、[development_wave.py:136–150](<../../app/scripts/development_wave.py#L136-L150>) | 已知四Linux-only用例真实被发现和执行才给native proof；shared contract变化覆盖四端；每日影响集与周期全量区分。<br>依赖：OPT-06；责任：QA＋发布工程 |
| OPT-31 | P1／B／M | **单一当前状态与23GAP分层台账**：结构化current-state生成双语入口/启用矩阵/余项投影；每GAP拆源码、本机验证、目标启用、公司决策、真实验收；历史明确as-of/superseded。<br>证据：[05-functional-closure-169.md:3–18](<../../docs/delivery/05-functional-closure-169.md#L3-L18>)、[05-functional-closure-169.md:24–44](<../../docs/delivery/05-functional-closure-169.md#L24-L44>)、[README.md:3–25](<../../README.md#L3-L25>) | 当前投影不同时声称已部署与ACL暂停；普通Worker/PG已启子项准确，23ID/5exclude保持，旧receipt不改。<br>依赖：OPT-30；责任：产品＋QA＋文档 |
| OPT-32 | P2／E／M | **未来证据内容寻址与历史可发现性**：只对未来波次采用不可变attempt manifest＋内容对象/增量引用，生成已有freeze/APK/business/schema索引，不重写已存ZIP/失败/九freeze。<br>证据：[development_wave.py:99–115](<../../app/scripts/development_wave.py#L99-L115>)、[build_production_release.py:74–79](<../../app/scripts/build_production_release.py#L74-L79>) | 未来任意attempt离线可还原并同full digest；first fail/fresh/reused语义保留；本地缺远端tag对象不推断远端不存在。<br>依赖：OPT-27、OPT-30、OPT-31；责任：QA＋构建工程 |
| OPT-33 | P2／E／M | **四端依赖、SDK与产物兼容矩阵**：锁定Node22/Taro/RN/Codex及本地compat包的owner/测试/维护路径；分小批评估升级，不仅看npm audit=0，Android源码/JS/APK对应关系明确。<br>证据：[package.json:6–13](<../../app/package.json#L6-L13>)、[package.json:28–86](<../../app/package.json#L28-L86>)、[08-http-local-server.md:31–33](<../../docs/operations/08-http-local-server.md#L31-L33>) | 依赖升级实际consumer编译/业务契约无漂移，正式签名与平台配置单独验收；不强迫本轮重建延期Android或做真机专项。<br>依赖：OPT-27、OPT-30、OPT-34；责任：四端构建负责人 |
| OPT-34 | P1／D／L | **公司决策、真实旅程及正式验收计划**：按项目→申请审批→费用→付款→结项和文件/AI/TG独立旅程选小范围试点；指定业务签字人、样本、准确版本、负向场景、外部输入owner。<br>证据：[04-current-scope.json:7–38](<../../docs/delivery/04-current-scope.json#L7-L38>)、[05-functional-closure-169.md:22–44](<../../docs/delivery/05-functional-closure-169.md#L22-L44>)、[00-batch-development-policy.md:5–24](<../../docs/development/00-batch-development-policy.md#L5-L24>) | 本机通过/target启用/真实业务签署分层；缺公司阈值、Bot、Bucket、平台主体保待决定，不能用继续写代码代替批准。<br>依赖：OPT-01、OPT-02、OPT-03、OPT-04、OPT-05、OPT-18、OPT-21、OPT-23、OPT-30、OPT-31；责任：产品＋业务负责人＋QA |

## 4. 五个实施波次

### A：正确性与原生CI可靠入口

完整包含OPT-01～06，并带上OPT-30中的测试套件发现契约。共享URL、四端调用、表单、API、工具与所有fixtures一次写齐再封存，统一检查→收齐失败→集中修复。不是逐模块边写边发。

退出：六条有正反例；任务目标不404、pending不丢原意图、移动expired可核对、通知失败不拖垮首页、四类导出一致、CI连接准确。portable与原生Linux实证分开，无真实runner执行就不写nativeCI全通过。

### B：可观测、事实统一与可重复交付

以OPT-07/12/14/18/25/26/29/30/31为主。先建立current-state、能力矩阵及脱密metrics；再统一原生工具闭包与owned阶段resume。

退出：运行中／就绪／消费中／禁用／未知分别可解释；下一次已知部署失败可生成准确resume-plan，不从聊天复制主流程；当前文档不再同时称已启与待部署。

### C：数据驱动调优与体验整合

以OPT-08～11/13/15～17/27为主。先SQL往返、CSV chunk重复重建、scheduler公平性，再按曲线决定池／lease／PG和资源压缩。功能超时与错误反馈可以先行，不因性能数据不足拖延确定性可用性修复。

退出：同数据／同资源／同语义下有可复现改善，无权限／金额／版本／hash／审计回退；无收益则不进生产。

### D：真实业务与外部接入收口

以OPT-19～24/28/34为主。公司角色、审批、财务、模板和保留制度由明确负责人采纳；真实模型、存储、Bot、平台与签名资料各自有owner，按依赖并行。

当前249与root0777是用户保留现状；不降低broker>=255、不升级系统、不改权限、不启未配置执行器。合格AI环境须后续独立决定。CF外部origin由用户明确后再设计配置版本迁移，不执行TLS／HTTPS操作。

退出：每正式GAP按子项记录代码、本机验证、实际配置、正式业务签署，不能因本地通过自动关闭23包。

### E：长期工程效率

OPT-32/33：未来attempt内容寻址、组件／四端兼容矩阵、freeze/APK/business/schema索引。只改未来组织，不删／重写旧ZIP、首次失败、九freeze或媒体。

## 5. 调优实验：先判据，后参数

以下实验均未执行；在隔离合成数据环境进行，不对生产压测。线上只有获准的只读观测。它们属于应用／SQL效率优化，不增设被排除的实网120GB或网络性能专项。

| 实验 | 变量／样本 | 指标 | 采纳／回退 |
| --- | --- | --- | --- |
| 池预算 | API／三个Worker分组；并发1/5/10/20作起点，固定数据与PG资源后比较pool5/10/15等有界值 | acquire、取消、吞吐、事务p95/p99、PGwait/CPU/I/O | pool排队且PG有余量才增加；吞吐无益或尾延迟／锁上升退回10基线 |
| 文件列表 | 页20/100，深度1/5/10，公司／项目、不同角色、hold/trashed/撤权 | DB次数、SQL总时、能力结果等价 | 集合化必须减往返且不跨请求缓存权限；索引先EXPLAIN |
| 导出下载 | 合成1/8/16MiB快照、chunk1/8/32、中途撤权／到期 | render/hash次数、CPU/alloc/SQL、CSVhash | 不可变字节避免重复重建；每段仍当前校权，中途撤权必须停 |
| 调度／outbox | 多组织／时区、100/1000以上分组，大量已消费历史与少pending | consumer最老年龄、dispatch/claim/执行等待、公平性 | 不用published_at判全局积压；不重复账期／副作用 |
| PG参数 | 先读有效设置及I/O/temp/locks；每次单变量、固定连接并行度 | 实际内存、spill、I/O、SQL尾延迟 | 不套宿主RAM比例；不关闭fsync等耐久；无证据不改128MB/80 |
| 静态资产 | 同hash control／预压缩副本；现有lazy保持 | 原始／压缩字节、Content-Encoding/Vary，后续浏览器加载／渲染 | gzip估算不是LCP或wire；只本应用renderer，不改全局Nginx |
| 功能时序 | fake clock、never-settle替身、29–31秒过期、写响应丢失 | Busy终结、意图／键、晚到响应、焦点 | 写结果未知不自动重放；取消与读取超时分开 |

### 建议讨论的目标（不是当前承诺／实测值）

- 固定合成业务集下，普通列表API p95≤500ms、pool acquire p95≤50ms可作初始讨论值；必须记录样本量、并发、主机资源、数据规模，9次匿名HTTP不能验证。
- 启用consumer正常lag p95≤5秒可作讨论起点；按lane／工作类型设目标，不能把未启用的集成算故障。
- 正确性硬门槛：权限、金额、operation、版本、CSVhash等价；已知race有可复现正反例；未知写不重复提交。
- 先解释错误与延迟再设告警；低流量只展示原始样本／计数，不给虚假p99。
- 不预报“提升30%／50%”。采纳报告必须有control/candidate、环境、原始结果和副作用。

## 6. 业务内容与正式验收

“方案与内容”不是继续补字段，而是让经办人理解草稿、批准、实际费用、现金、核销和结项的差别；公司制度与模板内容必须有采纳记录。

| 旅程 | 需要决定／核对 | 负责人 | 通过证据 |
| --- | --- | --- | --- |
| 项目→任务→交付→结项 | 模板revision、角色、验收人、阻断和归档条件 | 项目负责人 | 正常／退回／冲突／撤权／初始化未完均可解释 |
| 合同／采购／报销→费用→付款 | 审批人／阈值／本人审批／撤回、余额、原币／现金／核销区分 | OA＋财务负责人 | 算例与真实脱密样本签认；批准不冒充实际资金 |
| 文件→scan→promotion→version→保留 | 操作矩阵、OCR样本、原生身份、hold／恢复屏障 | 文件制度负责人＋存储经办 | 真实provider与准确版本证明；unknown不显示释放 |
| AI→计划→本人批准→普通receipt | Skill可用条件、L1/L2采纳、原session和下一步 | 业务批准人＋AI运维 | draft/test/pilot/published、安装、执行各自有回执，不代签 |
| 通知／TG／监控 | 收件人、未知送达对账、独立告警目标和职责 | 业务收件人＋运维 | queued/delivered/reconciled分别出证；read不等于resolved |

## 7. 全23有效GAP对应

逐项JSON中的gaps为唯一映射来源，以下表从该字段生成，正反向必须一致。优化只完成子项；本计划不改变任何正式包状态。原5项exclude（14/17/21/22/27）保持。

| GAP | 工作包 | 优化依托 |
| --- | --- | --- |
| GAP-01 | 项目完整管理 | OPT-01、OPT-15、OPT-16、OPT-23、OPT-31、OPT-34 |
| GAP-02 | 合同采购报销 | OPT-02、OPT-15、OPT-16、OPT-23、OPT-31、OPT-34 |
| GAP-03 | 费用订阅报表 | OPT-02、OPT-05、OPT-10、OPT-11、OPT-23、OPT-31、OPT-34 |
| GAP-04 | 文件正文预览检索 | OPT-09、OPT-19、OPT-20、OPT-22 |
| GAP-05 | 文件生命周期 | OPT-20、OPT-24 |
| GAP-06 | 账号生命周期 | OPT-18、OPT-31、OPT-34 |
| GAP-07 | 统一后台管理 | OPT-07、OPT-18、OPT-28、OPT-31、OPT-34 |
| GAP-08 | 工作台通知 | OPT-01、OPT-03、OPT-04、OPT-11、OPT-12、OPT-16、OPT-31、OPT-34 |
| GAP-09 | 真实Codex | OPT-18、OPT-19、OPT-20、OPT-21、OPT-34 |
| GAP-10 | 原生隔离 | OPT-18、OPT-21、OPT-34 |
| GAP-11 | AI授权计划 | OPT-18、OPT-19、OPT-20、OPT-23、OPT-34 |
| GAP-12 | 秘书工具 | OPT-18、OPT-19、OPT-20、OPT-22、OPT-23、OPT-34 |
| GAP-13 | Skill正式发布 | OPT-18、OPT-21、OPT-34 |
| GAP-15 | TG入口 | OPT-18、OPT-19、OPT-21、OPT-34 |
| GAP-16 | Android构建发布 | OPT-30、OPT-33、OPT-34 |
| GAP-18 | 四端业务覆盖 | OPT-01、OPT-02、OPT-03、OPT-04、OPT-05、OPT-09、OPT-10、OPT-11、OPT-14、OPT-15、OPT-16、OPT-17、OPT-30、OPT-31、OPT-33、OPT-34 |
| GAP-19 | 小程序平台 | OPT-21、OPT-28、OPT-33、OPT-34 |
| GAP-20 | OSS＋R2 | OPT-18、OPT-20、OPT-21、OPT-24、OPT-34 |
| GAP-23 | 监控告警 | OPT-07、OPT-08、OPT-12、OPT-29、OPT-31、OPT-34 |
| GAP-24 | 部署发布 | OPT-06、OPT-07、OPT-08、OPT-13、OPT-17、OPT-25、OPT-26、OPT-27、OPT-28、OPT-29、OPT-30、OPT-31、OPT-34 |
| GAP-25 | 持久化 | OPT-06、OPT-07、OPT-08、OPT-09、OPT-10、OPT-11、OPT-12、OPT-13、OPT-25、OPT-26、OPT-29、OPT-31、OPT-34 |
| GAP-26 | 依赖产物 | OPT-06、OPT-17、OPT-21、OPT-25、OPT-27、OPT-28、OPT-30、OPT-31、OPT-32、OPT-33、OPT-34 |
| GAP-28 | 完整验收 | OPT-06、OPT-13、OPT-26、OPT-27、OPT-30、OPT-31、OPT-32、OPT-34 |

## 8. 执行和上线管理

1. 用户确认A波范围后才开发；依赖图用于拆完整波次，不把34项做成一次巨型发版。
2. 仍按整批声明→全部应用/消费者/fixture/工具齐→封存→统一测试→收齐失败→集中修复→受影响复验。
3. 新DB改动仅追加迁移；1–137、历史证据、冻结不可覆写；权限/金额/共享contract带四端负向用例。
4. build一次、准确闭包核验再组装；每次明确fresh/reused/skipped/deferred，不以测试总数替代覆盖。
5. 生产变更另需批准；本轮不改线上参数、索引、外部账号、服务、权限或TLS。
6. 应用回退不能降数据库schema；owned失败不得自动reset或adopt。改进resume是正规化准确恢复，不是放开所有检查。
7. 对CF先确认外部URL、origin与cookie/CSRF契约，不盲信X-Forwarded-*，不自动开放任意origin。

## 9. 交付及下一步建议

- [本总方案](<170-comprehensive-optimization-plan.md>)：结论、首批、34项、五波次、调优实验与验收。
- [结构化待办](<170-optimization-backlog.json>)：每项证据、依赖、责任、量级、GAP，全部proposed_not_implemented。
- [匿名HTTP观察](<../quality/evidence/optimization-review-170/http-observation.json>)：9次串行读取，不代表业务延迟／负载。
- 下一步建议批准**A波6项＋必要CI发现契约**；B波观测与单一状态可同步设计，C波性能参数待基线，D波外部事实先列负责人和材料，避免反复伪开发。

**总评：保留现有架构和权限基础，将重点从“功能数量”转为“准确路径、可恢复、可解释、可重复交付、可测的性能”。**
