<!-- current-state-projection:v1 source=docs/delivery/current-state.json -->
# 185优化进度与当前状态 / Optimization progress and current state

> **状态：verified_partial。计划不是实现，本机通过不是目标启用，目标启用不是正式验收。**
> Source-only/current projection: no automatic promotion from declared plans or a passing aggregate receipt.

单一结构化来源：[current-state.json](<current-state.json>)。23个正式包保持open；5项excluded原样保留，34项171初始status均为pending。

## 1. 分层事实与历史基线 / Layered facts and retained baseline

下表各层按自身精确回执标注fresh/reused；原169历史事实在单独表中保留，不代表当前部署身份。

| 层 / Layer | 状态 / State | 证据 / Evidence | 解释 / Boundary |
| --- | --- | --- | --- |
| code | partial | fresh | 185read-onlyimpactmetadata/sourcepin/pathselection/currentWaveCLIonly;184application/schema137/current181unchanged |
| local-test | partial | fresh | 185whole27portabletoolgroupsinitial+affectedand8actualreadonlyCLI;notnativeproof/testselectionexecution;Windowsfirstmetadatarefusal/3fixturefailurespreserved;184appresultsretainednotrerun |
| deployed | partial | reused | Current181release/configcommittedonce/independentreadonlyverified75servicesDBPIDoldmetadataunchanged;noDBrestartmigrateunittoolsitetlsmodechange;observationOff/notformalacceptance; exactprior181factretainednot182deployment |
| config | partial | reused | Current181release/configcommittedonce/independentreadonlyverified75servicesDBPIDoldmetadataunchanged;noDBrestartmigrateunittoolsitetlsmodechange;observationOff/notformalacceptance; exactprior181factretainednot182deployment |
| accepted | open | reused | 23正式工作包保持open；已有源码、本机结果与目标服务状态均不代替真实业务签署。 |

### 当前已部署目标 / Current verified deployment

仅采用明确pin的部署与独立核验回执；这是retained观察，不表示本次重新部署。

| 当前字段 / Current field | 精确回执值 / Receipt-bound value |
| --- | --- |
| release_id | r-bb05ec0a483ec096175bf0ec |
| manifest_sha256 | bb05ec0a483ec096175bf0ecdfc9ae5516ffb44d763a79e7c8771f01969926f2 |
| configuration_id | local-server-181 |
| configuration_sha256 | 05f385dc23c88fc887f30e99a4286a0774f306ed6d99a3e200892a66cc9a3df1 |
| artifact_source_sha256 | 68d28784ce444424bf643f11da955316860e02c57c2796caabd8878ae88a1b08 |
| observer_source_sha256 | 68d28784ce444424bf643f11da955316860e02c57c2796caabd8878ae88a1b08 |

部署来源：[181-final-verification.json](<../quality/evidence/batch-round-181/181-final-verification.json>)；artifact与observer来源分开，未推得formal/business acceptance。

### 原169历史事实 / Historical169 facts, not the current target

以下baseline facts保持原回执，不用旧release/config覆盖上方当前目标。

| 事实 / Fact | 精确历史回执值 / Exact historical value |
| --- | --- |
| release_id | r-f1bca0c9715d9930cd4953d6 |
| schema | 137 |
| artifact_files | 806 |
| origin | http://192.168.196.204:18480 |
| configuration_id | local-server-169 |
| configuration_sha256 | c41883ba8c8133709be3ce75092dfd932f193d0b90a0deb6ac436b624d5f33b3 |
| active_enabled_units | ["copypaste-db.service", "copypaste-release-api.service", "copypaste-release-notification.service", "copypaste-release-subscription.service", "copypaste-release-report-export.service"] |
| database_identity_checks | [{"elevated": false, "exact_schema_entries": 137, "loopback": true, "postgres_major": 18, "role": "copypaste_app", "ssl": false}, {"elevated": false, "exact_schema_entries": 137, "loopback": true, "postgres_major": 18, "role": "copypaste_migrator", "ssl": false}] |
| source_sha256 | 0d5005dfed2f952b78379bb9dafa7bd5d5af52a14bc57598fdd7854b640a7826 |
| admin_mfa_enrollment_pending | True |
| broker249_not_started | True |
| unconfigured_external_disabled | True |
| source8_skills_remain_draft | True |
| tls_configured | False |
| production_ready | False |
| initial_apply_failed | True |
| manual_owned_continuation | True |

active/ready只说明已有回执时点；不证明worker持续消费、后续可用性或完整业务签署。八Skill仍draft；249不启broker；未配置cloud/model/TG保持停用；Android延期。

## 2. 34项逐项进度 / All optimization items

本轮列是声明的待做范围；只有带immutable receipt和source-hash的后续实际记录才能改变结果。测量列是待验证契约，不是已经达到的指标。

| ID / 状态 | 优化项 | 本轮所做（声明/实证分开） | 后续 | 公司输入 | 测量 |
| --- | --- | --- | --- | --- | --- |
| OPT-01 / partial | 统一任务清单深链接与Web路由 | 计划: C171-01；实证: Canonical work task deep links, shared Web/mobile contract fixtures | 统一canonical任务URL，复用现有项目task入口或明确新增解析路由；共享URL与客户端路由契约同批更新。 | 公司项目模板/角色/目录/结项制度及业务签字人; 跨渠道收件人/投递规则、真实群/个人接收与未知状态对账; 完整四端业务旅程样本/签字人；平台准入另行验收 | not_measured: 遍历任务四分组：链接打开准确project/task，不落404；移动详情与撤权拒绝保持。 |
| OPT-02 / partial | 财务提交中的关闭保护与未知结果续接 | 计划: C171-01；实证: Session-only finance intent controller, exact confirmed next revision, captured attempt callbacks and pagehide unknown marker | 将pending传入Dialog.busy；统一提交中/结果未知/已确认状态及会话内来源标识与幂等键，不自动重放写入。 | 审批人、金额阈值、本人审批/撤回例外与真实样本; 公司币种/汇率日期/舍入/税费/摊销政策与实际算例; 完整四端业务旅程样本/签字人；平台准入另行验收 | not_measured: 延迟/丢响应/X/Esc/返回重开不生成新经济意图；原来源和operation可对账；不能声称当前后端已经重复入账。 |
| OPT-03 / partial | 移动完整待办到期状态机 | 计划: C182-02, C182-03；实证: Explicit inventory initial/paging/expired/error/cancelled state and actual-deadline ownership | 区分initial_loading/paging/expired/error；30秒到期结束busy并允许重核对，旧权限数据继续隐藏。 | 跨渠道收件人/投递规则、真实群/个人接收与未知状态对账; 完整四端业务旅程样本/签字人；平台准入另行验收 | not_measured: fake clock覆盖29–31秒初载/分页交错；到期重试可用、晚到响应不回填、Scope关闭不留永久Busy。 |
| OPT-04 / partial | 移动首页只读分区故障隔离 | 计划: C171-02；实证: Common identity gate plus four independent home read partitions and permission invalidation | 保留/me共同权限门；将dashboard/notification/business/followup区独立成功、失败、取消和重试。 | 跨渠道收件人/投递规则、真实群/个人接收与未知状态对账; 完整四端业务旅程样本/签字人；平台准入另行验收 | not_measured: 通知摘要单独失败时其他授权区域及导航可用；/me失效或授权epoch变化时整体清空。 |
| OPT-05 / partial | 财务导出类型创建与列表一致 | 计划: C171-03；实证: One closed four-kind report/export filter source and exact OpenAPI query consumer | 将amortization导出创建/筛选/列表/下载类型集中定义，并同步OpenAPI与四端消费者。 | 公司币种/汇率日期/舍入/税费/摊销政策与实际算例; 完整四端业务旅程样本/签字人；平台准入另行验收 | not_measured: 每种合法kind创建→列表→状态→下载可达，非法kind仍拒绝；本次未调用真实账户接口验证422。 |
| OPT-06 / partial | 修复原生CI数据库连接参数遗留 | 计划: C171-04；实证: Shared explicit libpq coordinates, random nondefault CI destination and nonsecret cleanup failure handling | nativeCI不再把完整URI只放PGDATABASE，复用经过验证的显式libpq目标参数适配；合并重复解析实现的发布依赖闭包。 | 真实原生CI runner、受控发布/回退签字；未来CF origin由用户提供; 正常事务/重启持久性业务样本；正式对象存储按GAP-20; 正式发布依赖/签名/产物安全签核与Android正式产物; 适用30AC/72TC、公司制度/真实配置/正式交付签字 | not_measured: 纯契约验证argv无密码/URI、host/port/user/db准确；授权隔离原生Linux中实际随机端口和错误默认5432不误连，失败也清理。 |
| OPT-07 / partial | 请求、池等待、事务和业务结果分层观测 | 计划: C179-01, C179-02；实证: Route-template/status/error/time request logs and opt-in fixed-cardinality PG client duration histograms; Opt-infixedaggregateoperationalconsumerlogsfromactualnotificationdescriptor,defaultoff/oneattemptperminute/1sreaderbudget/privacyunknownerrorseparate | 181已安装exact180内含的179通知consumer观测支持，但DB与consumer开关保持off；未取得现场启用/持续进度/独立告警或实际送达验收，不将snapshot当heartbeat。 | 实际管理员与审计/运行/TG/存储治理配置; 独立监控目标、外部接收通道及主机故障仍送达的验收; 真实原生CI runner、受控发布/回退签字；未来CF origin由用户提供; 正常事务/重启持久性业务样本；正式对象存储按GAP-20 | recorded: 同一请求可定位HTTP/池/SQL/锁瓶颈；错误率分母与统计窗口清楚；无秘密、无权限泄漏。 |
| OPT-08 / partial | 按服务的数据库连接预算及有界参数化 | 计划: C171-05；实证: Bounded explicit pool/deadline settings and pure cross-process budget report; defaults retained | 默认10/1/15s池已实测饱和100/200ms超时、取消、释放成功、SQL/lock取消、提交回滚与恢复；生产池/PG大小只有实际业务资源统计支持才调整，当前不调大。 | 独立监控目标、外部接收通道及主机故障仍送达的验收; 真实原生CI runner、受控发布/回退签字；未来CF origin由用户提供; 正常事务/重启持久性业务样本；正式对象存储按GAP-20 | recorded: 在合成受控业务负载记录吞吐/p95/池等待/PGwait；总池上限加预留不超DB可用连接；没有证据不抬80上限。 |
| OPT-09 / partial | 文件页内能力和保留信息集合投影 | 计划: C176-01；实证: Currentpagefilecapabilitiesoneboundedsetstatement,detail/pagination/currentrightsoracleunchanged | 集合投影已测非空页2次SQL并保持detail/seed oracle；保留真实业务/高并发与独立EXPLAIN后才加索引，不扩大为已部署或正式验收。 | Q-14逐格式真实业务样本、OCR准确性判定; 完整四端业务旅程样本/签字人；平台准入另行验收; 正常事务/重启持久性业务样本；正式对象存储按GAP-20 | recorded: 减少随页长线性增长的往返；公司/项目/trashed/hold/撤权矩阵结果等价；索引只经EXPLAIN确认后追加。 |
| OPT-10 / partial | 财务导出与分页的重复重建优化 | 计划: C180-01, C180-02；实证: BoundedimmutableCSVbytesreuseonly,currentguards/rawhashdecode/session/source/expiryremainandHTTPfulltokenrechecked; SingleboundedordinalmetadataqueryafterunchangedauthorizedIDs;max100,same14fields/DBclockexpiry/caps/RR/cursor;actualfull20SQL25to6/full100105to6withoriginal179seed/detailoracleandlegalexpiry/sourceexception | 181已部署exact180列表投影，保留本地20/100页25/105→6客户端SQL/14字段seed-detail/DBexpiry例外证据，未以生产业务行重测；后续只依据新实测追踪剩余rawhash/decode成本，不缓存授权。 | 公司币种/汇率日期/舍入/税费/摊销政策与实际算例; 完整四端业务旅程样本/签字人；平台准入另行验收; 正常事务/重启持久性业务样本；正式对象存储按GAP-20 | recorded: 1/8/16MiB合成快照不同chunk数CPU/alloc/SQL曲线改善；相同CSVhash、过期/撤权/来源失效中途仍中断。 |
| OPT-11 / partial | 订阅调度公平性与Worker租约契约 | 计划: C176-03；实证: Privateorgcontrolcandidateprojection,peritemDBclock/enqueueTX/dedup/workerfenceunchanged;earliercontrolobservationdisclosed | 候选org/control投影已测每item少1次SQL，逐条DBclock/事务/workerfence不改；后续deadline/renew/持续到达公平性须独立测量，singleton约束下不宣多组织公平性。 | 公司币种/汇率日期/舍入/税费/摊销政策与实际算例; 跨渠道收件人/投递规则、真实群/个人接收与未知状态对账; 完整四端业务旅程样本/签字人；平台准入另行验收; 正常事务/重启持久性业务样本；正式对象存储按GAP-20 | recorded: 多组织/时区/1000上下规模不饥饿；重启/锁等待/lease到期旧fence不能提交，不重复账期或副作用。 |
| OPT-12 / partial | 按启用consumer监测outbox与作业进展 | 计划: C179-01, C179-02；实证: Read-only per-enabled-consumer/EventTypes/processed lag projection; ConnectreadonlyConsumerLagtoactualnotificationworkerloop; no inventedsubscription/reportconsumer,heartbeat,SLOorendtoenddelivery | 181已安装exact180内含的179通知consumer观测支持，但DB与consumer开关保持off；未取得现场启用/持续进度/独立告警或实际送达验收，不将snapshot当heartbeat。 | 跨渠道收件人/投递规则、真实群/个人接收与未知状态对账; 独立监控目标、外部接收通道及主机故障仍送达的验收; 正常事务/重启持久性业务样本；正式对象存储按GAP-20 | recorded: active但不消费显示degraded；未启用consumer不假告警；每consumer去重及事务语义不变；独立告警通道仍待真实配置。 |
| OPT-13 / pending | PG参数与正常持久性的证据化调优 | 计划: C175-04；实证: 无本项实际完成回执 | 只读确认有效设置、shared cache/I/O/temp/locks；在独立原生PG评估buffer/work_mem/checkpoint等单因子曲线，保留fsync/full_page_writes/synchronous_commit。 | 真实原生CI runner、受控发布/回退签字；未来CF origin由用户提供; 正常事务/重启持久性业务样本；正式对象存储按GAP-20; 适用30AC/72TC、公司制度/真实配置/正式交付签字 | recorded: 无业务统计时不改128MB/80基线；有收益且资源预算明确才生成配置新版本；正常提交/重启验证不扩成灾备或历史迁移。 |
| OPT-14 / partial | 普通JSON/refresh功能超时与取消 | 计划: C184-02, C184-03；实证: Bounded ordinary JSON/refresh/body lifetime, shared-flight cancellation and unknown-write no-replay classification; Dedicatedcurrentruntimepath/basis/epoch/revisionrequestlifetimes hidebeforeeffect/latecallbackguard/manualGETretry,no globalAPIchangeorPOSTautoretry | 184将runtime读依据绑定公开Me/会话/epoch与读取generation，Web/移动全部profile消费者及迟到回调同门控；原pendingpayload/key与只读结果核对保留。后端API/session/helper未改，真实模型/平台与原生构建验包因vault锁定未执行，不从局部覆盖推广全业务完成。 | 完整四端业务旅程样本/签字人；平台准入另行验收 | not_measured: 永不settle传输替身在讨论时限内结束Busy；写请求原键保留，下载/上传使用独立契约。 |
| OPT-15 / partial | 统一导航错误、筛选和返回位置 | 计划: C182-02；实证: Finiteproject/requeststate-onlyURLs, safePromiseawaremobilehelpers, numericliveRAMreturnafterfreshidentity/list; ordinarypaginationunchanged | 统一Promise-aware导航及失败反馈；非敏感筛选同步URL，返回恢复分页/滚动，不保存失权资料。 | 公司项目模板/角色/目录/结项制度及业务签字人; 审批人、金额阈值、本人审批/撤回例外与真实样本; 完整四端业务旅程样本/签字人；平台准入另行验收 | not_measured: 拒绝跳转/重复点击/详情返回/前进后退保持输入和上下文，四端canonical目标一致。 |
| OPT-16 / partial | 读状态与领域词汇一致性 | 计划: C184-01, C184-02, C184-03；实证: Safe runtime/result wording in both clients; not a global navigation/error rewrite; Closedstate-only7reportexportlabelsdescriptionsandtones/unknownsafeimmutablefallback;Webreadphasefeedback;H5miniRNBusyNoticebridge;currentreadhiding/capabilityseparation; Summaryandallprofile-drivenconsumerssharevalidatedcurrentoptions,closedknownreasonnextsteps/fixederrorcopy,existing5layerunknownfactsnotduplicated | 184补当前配置摘要与真实表单/引用/发送/TG入口一致性、固定读取错误及5knownreason安全下一步；不重复172层摘要、不推断MFA/安装/Provider健康。Web本机799覆盖(非全量重跑)、移动适配17与合成界面通过；实际平台/更广领域status仍独立开放。 | 公司项目模板/角色/目录/结项制度及业务签字人; 审批人、金额阈值、本人审批/撤回例外与真实样本; 跨渠道收件人/投递规则、真实群/个人接收与未知状态对账; 完整四端业务旅程样本/签字人；平台准入另行验收 | not_measured: 读屏status/alert可识别；字段错误/到期/无权/未知结果不同；state枚举四端无裸英文，焦点和撤权测试通过。 |
| OPT-17 / partial | 静态资源压缩与构建体积预算 | 计划: C171-08；实证: Deterministic precompressed hash-named assets with exact bytes/digest budget receipt and app-only Nginx static gzip | 保留已有lazy拆包；先对hash静态JS/CSS生成并核验压缩副本，改本应用renderer而非全局Nginx；按profile设置体积预算。 | 完整四端业务旅程样本/签字人；平台准入另行验收; 真实原生CI runner、受控发布/回退签字；未来CF origin由用户提供; 正式发布依赖/签名/产物安全签核与Android正式产物 | not_measured: 当前主包291916B，构建估算gzip93.70kB，不混同wire/首屏；静态压缩hash/Content-Encoding/Vary正确、HTML/API no-store不变，真实UI指标后测。 |
| OPT-18 / partial | 面向管理员的人用能力与启用向导 | 计划: C184-01, C184-02, C184-03；实证: Current RuntimeOptions explanation and safe reasons; no installed/provider/broker inference; CurrentRuntimeOptionsreadeligibility+safehuman-nextstepsnotnewinstallationwizard/noProviderMFAhealthinference;callbackbasisandheldintentreadreconciliation | 184当前运行配置投影、安全下一步与所有客户端选择/引用/发送一致性已实现并本机验证；原TG意图回执单独只读核对。安装台账/发布/Provider在线保持原unknown边界，不替代实际配置；原生构建验包需vault解锁后准确输入新attempt，当前不宣部署。 | 开户核验、可信交付、角色授予、MFA恢复/离职制度; 实际管理员与审计/运行/TG/存储治理配置; 真实Codex供应商/模型、专用私有凭据与可用目标; systemd&gt;=255/cgroup-v2等合格目标及隔离验收; 公司L1/L2预授权范围与真实模型计划/审批/撤权样本; 真实Codex与公司样本、八项Skill逐项签署; 真实样本评测、签名/信任策略、公司发布批准和精确安装; 真实Bot/群/话题/人员绑定及送达验收; 实际OSS/R2/Bucket/CORS/独立身份/原生版本及扫描复制配置 | not_measured: draft/249/缺provider/无权/未绑定MFA分别准确解释；不显示秘密，不绕过门禁或自动启用。 |
| OPT-19 / partial | AI可信结果与未完成动作证据链 | 计划: C172-02；实证: Run states, declared outcomes and typed operation evidence separated; no whole business completion | 统一意图→准确来源→工具回执→operation/正式版本→尚需人动作的只读摘要，复用当前强校验，不重造执行器。 | Q-14逐格式真实业务样本、OCR准确性判定; 真实Codex供应商/模型、专用私有凭据与可用目标; 公司L1/L2预授权范围与真实模型计划/审批/撤权样本; 真实Codex与公司样本、八项Skill逐项签署; 真实Bot/群/话题/人员绑定及送达验收 | not_measured: succeeded+pending不能显示业务已完成；队列接受不等于送达；失权来源隐藏；不展示CoT/凭据。 |
| OPT-20 / partial | 草稿恢复资格与文件流水线阶段解释 | 计划: C172-03；实证: Exact draft stage and existing-helper recovery selection reasons; new run always rechecks authority | 投影每草稿可恢复/不可恢复依据及scan/verify/promotion/commit阶段；interrupted先准确对账，恢复仍新run、新会话授权、新scan。 | Q-14逐格式真实业务样本、OCR准确性判定; 公司保留制度、未知外部对象的可信生成者/准确原生身份/完整清单; 真实Codex供应商/模型、专用私有凭据与可用目标; 公司L1/L2预授权范围与真实模型计划/审批/撤权样本; 真实Codex与公司样本、八项Skill逐项签署; 实际OSS/R2/Bucket/CORS/独立身份/原生版本及扫描复制配置 | not_measured: 已提交/blocked/放弃不可恢复；原session失效新登录不能接管；无云配置不能伪报clean/已生成，读取不触发重试。 |
| OPT-21 / partial | 脱密外部接入与Skill安装一致性清单 | 计划: C184-01；实证: Current capability source/observed/unknown layers only; no full connection or installation discovery | 汇总已有签名/候选/SDK/配置摘要/broker pins/安装回执；公司批准、真实模型/存储/Bot/平台资料分项登记，不自动发布draft。 | 真实Codex供应商/模型、专用私有凭据与可用目标; systemd&gt;=255/cgroup-v2等合格目标及隔离验收; 真实样本评测、签名/信任策略、公司发布批准和精确安装; 真实Bot/群/话题/人员绑定及送达验收; AppID/私钥/Secret/受信域名/合法主体/审核材料（不写入此文档）; 实际OSS/R2/Bucket/CORS/独立身份/原生版本及扫描复制配置; 正式发布依赖/签名/产物安全签核与Android正式产物 | not_measured: 漂移定位责任层；249仍拒broker；实际成功必须有真实配置和受控调用回执；文档不带secret。 |
| OPT-22 / partial | Office按操作能力与真实样本矩阵 | 计划: C172-05；实证: Operation-specific Office facts and exact read-only workspace; true sample acceptance remains open | 分别记录读取/提取/创建/精确unit编辑/恢复的支持和限制，关联Q-14样本、OCR误差与引擎版本，不扩成任意Office无损编辑。 | Q-14逐格式真实业务样本、OCR准确性判定; 真实Codex与公司样本、八项Skill逐项签署 | not_measured: 不支持特征明确只读/拒绝，摘录不冒充完整diff/版式；公司样本未提供保持待验收。 |
| OPT-23 / partial | 公司字面模板与业务政策采纳 | 计划: C172-05；实证: Selected literal template revision/hash coverage only; no company policy adoption | 意图→目录/任务/里程碑/字面文件覆盖表及公司审批/财务口径决定；每样本固定revision/hash，缺制度不代码猜填。 | 公司项目模板/角色/目录/结项制度及业务签字人; 审批人、金额阈值、本人审批/撤回例外与真实样本; 公司币种/汇率日期/舍入/税费/摊销政策与实际算例; 公司L1/L2预授权范围与真实模型计划/审批/撤权样本; 真实Codex与公司样本、八项Skill逐项签署 | not_measured: 旧无files兼容、旧项目不换新模板，不加URL/插值/Office执行；决策人和采纳记录明确。 |
| OPT-24 / partial | 已知生命周期屏障与释放证据导航 | 计划: C172-04；实证: Exact known plan/item/generation GET receipt binding; no guessed release/space credit | 保留172已知plan/item/generation准确GET导航；177兼容发布不是生命周期释放证据。真实保留制度、原生对象身份/absence和unknown屏障仍开放。 | 公司保留制度、未知外部对象的可信生成者/准确原生身份/完整清单; 实际OSS/R2/Bucket/CORS/独立身份/原生版本及扫描复制配置 | not_measured: 放弃不显示空间已释放；unknown不能删除，真实absence必须精确证明，hold/引用/恢复屏障保持。 |
| OPT-25 / partial | 统一原生PG工具与动态库闭包 | 计划: C171-04；实证: Shared strict PG adapter and opt-in read-only binary/libpq/extension digest/reachability manifest | toolchain manifest绑定工具路径/binary/libpq/扩展/loader环境和身份；root可达及service-user可执行分阶段验证，CI/bootstrap/controller使用同契约。 | 真实原生CI runner、受控发布/回退签字；未来CF origin由用户提供; 正常事务/重启持久性业务样本；正式对象存储按GAP-20; 正式发布依赖/签名/产物安全签核与Android正式产物 | not_measured: 系统PG14＋旧0700安装＋独立PG18复制情景不误载；不改已有权限/系统库，不继承任意LD变量，所有失败不留模糊身份。 |
| OPT-26 / partial | 可审阅的owned阶段续接代替一次性脚本 | 计划: C173-01, C173-02；实证: FuturefreshHTTPownedresumewithexactphaseproof; legacy169neveradopted/uncertainmutationsneverreplayed | 保留173futurefreshowned阶段续接源码/用例，当前目标未安装该bootstrap工具且不能adopt169；实际阶段中断/续接需专属新owned目标，不把177组件组装算作续接实现。 | 真实原生CI runner、受控发布/回退签字；未来CF origin由用户提供; 正常事务/重启持久性业务样本；正式对象存储按GAP-20; 适用30AC/72TC、公司制度/真实配置/正式交付签字 | not_measured: 每阶段中断重入无重复initDB/secret/role，未知状态继续拒绝，旧失败保留；已部署目标不重新bootstrap。 |
| OPT-27 / partial | 组件DAG、build once与可解释复用 | 计划: C185-01；实证: Five-component exact prior sealed output assembly with source/tool/flags/profile/runtime-installed-dependency binding; Exact177compatibleassemblyfiveverified176componentsreusedwithcommands[]; original170OPT27meaning, nofreshcompilerclaim; Exact180fivecomponentoutputreuse/current177fourunitbytes/new181compatmetadata/0compilercommands;actualdeploymentthroughpreservedinstalled172coordinator; Explicitmatchingcomponentsplan/buildafterwholepinnedpriorselfadmission;legacystrictall5unchanged,COMMON/scopes/keyformattoolpinsnotrelaxed;actualbaseline5/unchanged0/Webfixture1reuse4vsfresh5identicalarchive; 185advisorysourceinputselectiononly/entire-sealinputsupersetnotfinerGoDAGorcomponentkeychange/noautoartifactreuse | 185新增source-freeze只读保守检查义务，不是更细组件Go依赖DAG或自动复用。183原matching/fresh同候选精确对照保持；后续只有独立证据才缩小Go闭包，COMMON/工具/profile/权限边界不放宽。 | 真实原生CI runner、受控发布/回退签字；未来CF origin由用户提供; 正式发布依赖/签名/产物安全签核与Android正式产物; 适用30AC/72TC、公司制度/真实配置/正式交付签字 | recorded: 同键二次组装零编译且digest一致；源码/工具/profile任一变化必须失效；不重标cached为fresh。 |
| OPT-28 / pending | 版本化配置与用户未来CF origin迁移 | 计划: external_decision_or_later_complete_wave；实证: 无本项实际完成回执 | 分清监听IP/loopback API/外部origin/allowed origins/cookie；用户确定CF域名后生成新不可变configuration版本与脱密diff，原profile保持。 | 实际管理员与审计/运行/TG/存储治理配置; AppID/私钥/Secret/受信域名/合法主体/审核材料（不写入此文档）; 真实原生CI runner、受控发布/回退签字；未来CF origin由用户提供; 正式发布依赖/签名/产物安全签核与Android正式产物 | not_measured: 未知域名不猜填；旧/新origin、CSRF、刷新/退出契约完整；本轮不配置CF、TLS、HTTPS或改既有权限。 |
| OPT-29 / partial | 普通服务依赖、停止和诊断闭环 | 计划: C173-03, C173-04；实证: FuturefourordinaryDBdependenciesandboundedreadonlydiagnose; loadedidentityrequiresNeedDaemonReloadno | profile级owned DB依赖和就绪策略，结构化诊断unit/restarts/heartbeat/release/config，优雅退出与租约可解释。 | 独立监控目标、外部接收通道及主机故障仍送达的验收; 真实原生CI runner、受控发布/回退签字；未来CF origin由用户提供; 正常事务/重启持久性业务样本；正式对象存储按GAP-20 | not_measured: 隔离native情景DB晚启动/短断/worker重启可恢复，无重复事实；目标不擅自reboot或重启无关服务。 |
| OPT-30 / partial | 原生CI完整发现、影响集和证据分层 | 计划: C185-01, C185-02, C185-03；实证: Complete native Python test inventory/outcome layers and source-sealed affected batch collector; Complete affected client manifest and transitive receipt-validator dependency contract; Completebootstrap/releaseconsumerclosureandPythononlyoperationscollector; Completeclient/shared/nativeadapterandfuturetoolconsumerfixtures; Exactmeasurementcollector/knownGoproducerprefix/nonempty3packageoutcome/sourcehashcontracts; Strict175producer-current176executiondistinction,completefourpkgoutcomesandboundedcachebenchparser; Complete177assembly/plan/apply/readonlyobservertoolcontracts and layeredfailureaffectedprovenance; Sourcepinned178two-packageexactproducer/metric/outcomenativeownedPGvalidationrunner; Sourcepinned3package179nativevalidationandstrictsinglepackageaffectedreport-listrecheck;retained10+fresh1notfullrerun; Exact180two-package/producer179-execution180fixturedistinctionandstrictprojection/stateparser;387selectedresults0skip plus43Pythoncontracts; Exact181assembly/zerowriteplan/singleapply/independentreadonlyverifier/sourceconsumerfixtures;21Windowstoolgroups+80nativePythonpasses; Explicit182source/client/tool/testconsumerclosurewithretainedinitialpassesandfreshaffectedrechecks;noformalpromotion; Explicit26toolgroupsandnewcomponent/caller/experiment/SkillCLIclosure,finiteexhaustive32subsets,exactnative117contracts;initialvsrepair1/2/3source/executionseparate; Complete184client/hook/grant/sharedcase/toolconsumers,initial793pass1fail/repair1parallel797pass2timingfail/isolated7pass sourcebound separately;notfull799rerun; Explicitreadonlypinnedfreezeimpact/dailyvsfull/unknownanddeletedfull/sharedallfour/5mandatoryLinuxIDs/noimplicitWindowsproof/noautomaticselectionexecutionorevidencereuse | 185已实现两份SHA固定封存→added/modified/deleted→19检查义务的只读计划，未知/删除/manifest/plan全选、shared四端、Linux5必测与Android/systemd延期显式；27组工具+8CLI来源记录。计划不执行、不自动裁剪或复用，完整原生CI/实际逐业务测试图与Linux5执行仍独立，不用portable数量冒native证明。 | 正式签名/版本发布资料；Android JS/新APK按授权延期; 完整四端业务旅程样本/签字人；平台准入另行验收; 真实原生CI runner、受控发布/回退签字；未来CF origin由用户提供; 正式发布依赖/签名/产物安全签核与Android正式产物; 适用30AC/72TC、公司制度/真实配置/正式交付签字 | not_measured: 已知四Linux-only用例真实被发现和执行才给native proof；shared contract变化覆盖四端；每日影响集与周期全量区分。 |
| OPT-31 / partial | 单一当前状态与23GAP分层台账 | 计划: C185-02, C185-03；实证: Evidence-bound current-state source/ref validation and controlled generated progress projection; Explicit171/172 state/plan/fresh-evidence increment binding; no automatic fact promotion; Explicit173plan/source/fresh-receiptbounds; noformalpromotion; Explicit174plan/source/freshresultbindingwithoutautomaticadoption; Explicit175measurementreceiptbinding; recordedbaselinenotoptimized/deployed; Exactmeasuredoptimization/initialfailures/source/consumerreceiptlayersseparate; Artifactrepair2/observerrepair4exactsourcebindings; independenttargetverificationnotformalacceptance; Receipt-boundcurrenttargetidentities/deployedverifiedandseparatecurrentvshistoricalprojection;currentsemanticcorrections; Explicit179source/result/provenanceandsafecurrent177retention;noautomaticdeploymentorformalpromotion; Explicit180optimization-baseline/artifact/source/resultadoptionseparatefromunchangedcurrent177deploymentandformalacceptance; Receiptboundsingleoperation/deploy/postverify/source/artifact/current181projection;actualdeliverynotformalacceptance; Exactinitialfailure/repair/source/execution/browser/build/current181layeredstatefacts; 183baselineartifactvsfixedWebfixture/current181/reconstructedGit/sourceexecutionlayeredreceipts;noformalpromotion; ExactlocalWebartifactandcurrent181/deferrednativeaccessseparation;noautomaticdeployment/acceptancepromotion; Planobligationsseparatefromexecutionresults/retainedfailures/deferrednativeandAndroid/systemd/precisecurrenttargetartifactstate | 185current-state精确分开只读计划和工具执行、保留184失效/超时及当前181部署/183服务器包/184Web包。后续仅据相应层真实回执提升，不能从plan_sha或本机工具通过推断部署与正式验收。 | 公司项目模板/角色/目录/结项制度及业务签字人; 审批人、金额阈值、本人审批/撤回例外与真实样本; 公司币种/汇率日期/舍入/税费/摊销政策与实际算例; 开户核验、可信交付、角色授予、MFA恢复/离职制度; 实际管理员与审计/运行/TG/存储治理配置; 跨渠道收件人/投递规则、真实群/个人接收与未知状态对账; 完整四端业务旅程样本/签字人；平台准入另行验收; 独立监控目标、外部接收通道及主机故障仍送达的验收; 真实原生CI runner、受控发布/回退签字；未来CF origin由用户提供; 正常事务/重启持久性业务样本；正式对象存储按GAP-20; 正式发布依赖/签名/产物安全签核与Android正式产物; 适用30AC/72TC、公司制度/真实配置/正式交付签字 | not_measured: 当前投影不同时声称已部署与ACL暂停；普通Worker/PG已启子项准确，23ID/5exclude保持，旧receipt不改。 |
| OPT-32 / partial | 未来证据内容寻址与历史可发现性 | 计划: C183-04；实证: Future&gt;=175explicitcontentobjectseal/verify/restoreandpinnedlocalhistory; oldZIPproducer/receipts/tagsnotrewritten; Explicitfuture175selected8newsourceobjectverify/restoreonly,fullZIPpreserved | 只对未来波次采用不可变attempt manifest＋内容对象/增量引用，生成已有freeze/APK/business/schema索引，不重写已存ZIP/失败/九freeze。 | 正式发布依赖/签名/产物安全签核与Android正式产物; 适用30AC/72TC、公司制度/真实配置/正式交付签字 | not_measured: 未来任意attempt离线可还原并同full digest；first fail/fresh/reused语义保留；本地缺远端tag对象不推断远端不存在。 |
| OPT-33 / partial | 四端依赖、SDK与产物兼容矩阵 | 计划: C185-03；实证: Compatibility/verification source scopes and fresh/reused evidence separation for this wave; Source-only shared client compatibility and current tested Web/mini builds; no new Android JS/APK; ExplicitES2020compatiblepresentationandnativefeedbackpropertyadapter/tests,miniappbuildcoverageboundedseparately;noAndroidJS/APK | 185保守影响目录声明Web/微信/抖音/Android义务，未新构建四端；184Windows小程序600秒超时和vault锁定原生补验延期保持。182/184纯合同与nativeAST证据不替代新AndroidJS/APK/平台签署。 | 正式签名/版本发布资料；Android JS/新APK按授权延期; 完整四端业务旅程样本/签字人；平台准入另行验收; AppID/私钥/Secret/受信域名/合法主体/审核材料（不写入此文档）; 正式发布依赖/签名/产物安全签核与Android正式产物 | not_measured: 依赖升级实际consumer编译/业务契约无漂移，正式签名与平台配置单独验收；不强迫本轮重建延期Android或做真机专项。 |
| OPT-34 / partial | 公司决策、真实旅程及正式验收计划 | 计划: C172-06；实证: All34 per-item and all23 formal-gap dispositions with explicit missing inputs/measurement/follow-up; Accurate per-item scope and user actions documentation; no signer/business acceptance | 按项目→申请审批→费用→付款→结项和文件/AI/TG独立旅程选小范围试点；指定业务签字人、样本、准确版本、负向场景、外部输入owner。 | 公司项目模板/角色/目录/结项制度及业务签字人; 审批人、金额阈值、本人审批/撤回例外与真实样本; 公司币种/汇率日期/舍入/税费/摊销政策与实际算例; 开户核验、可信交付、角色授予、MFA恢复/离职制度; 实际管理员与审计/运行/TG/存储治理配置; 跨渠道收件人/投递规则、真实群/个人接收与未知状态对账; 真实Codex供应商/模型、专用私有凭据与可用目标; systemd&gt;=255/cgroup-v2等合格目标及隔离验收; 公司L1/L2预授权范围与真实模型计划/审批/撤权样本; 真实Codex与公司样本、八项Skill逐项签署; 真实样本评测、签名/信任策略、公司发布批准和精确安装; 真实Bot/群/话题/人员绑定及送达验收; 正式签名/版本发布资料；Android JS/新APK按授权延期; 完整四端业务旅程样本/签字人；平台准入另行验收; AppID/私钥/Secret/受信域名/合法主体/审核材料（不写入此文档）; 实际OSS/R2/Bucket/CORS/独立身份/原生版本及扫描复制配置; 独立监控目标、外部接收通道及主机故障仍送达的验收; 真实原生CI runner、受控发布/回退签字；未来CF origin由用户提供; 正常事务/重启持久性业务样本；正式对象存储按GAP-20; 正式发布依赖/签名/产物安全签核与Android正式产物; 适用30AC/72TC、公司制度/真实配置/正式交付签字 | not_measured: 本机通过/target启用/真实业务签署分层；缺公司阈值、Bot、Bucket、平台主体保待决定，不能用继续写代码代替批准。 |

## 3. 23GAP分层 / Formal packages stay open

不把子项源码或普通Worker/PG已启用误成整包完成；not_assessed表示尚未在此表逐包聚合覆盖，不能从总通过数推断。

| GAP / 名称 | code | local-test | deployed | config | accepted | 仍待完成 |
| --- | --- | --- | --- | --- | --- | --- |
| GAP-01 项目完整管理 | partial/reused | not_assessed/deferred | not_assessed/deferred | awaiting_input/deferred | open/reused | 有界初始化/任务链已有实现不等于完整项目验收；公司真实模板、角色、结项制度和任务→交付→OA→归档完整旅程仍开放。 |
| GAP-02 合同、采购、报销 | partial/reused | not_assessed/deferred | not_assessed/deferred | awaiting_input/deferred | open/reused | 公司审批制度/金额权限和真实采购、合同、报销的正常/退回/冲突/部分履行旅程仍开放。 |
| GAP-03 费用、订阅与报表 | partial/reused | not_assessed/deferred | partial/reused | partial/reused | open/reused | 普通subscription/report-export已在169部署回执active-enabled；持续消费、公司会计政策采纳和完整财务旅程仍待独立验收。 |
| GAP-04 文件正文、预览与检索 | partial/reused | not_assessed/deferred | not_assessed/deferred | awaiting_input/deferred | open/reused | 有界读取/提取/创建/精确编辑与真实样本准确性分开；Q-14、PDF/OCR与目标原生引擎逐项验收仍开放，不承诺任意Office无损版式。 |
| GAP-05 文件生命周期 | partial/reused | not_assessed/deferred | not_assessed/deferred | awaiting_input/deferred | open/reused | 保留既有已知对象/派生文字屏障；未知对象缺可信身份仍拒绝猜删，保留制度和真实云受控删除仍开放。 |
| GAP-06 账号生命周期 | not_assessed/deferred | not_assessed/deferred | not_assessed/deferred | awaiting_input/deferred | open/reused | 169管理员已创建但MFA仍待enroll；公司身份核验/可信凭据交付/角色/MFA恢复/离职制度及实际管理员验收仍开放。 |
| GAP-07 统一后台管理 | partial/reused | not_assessed/deferred | not_assessed/deferred | awaiting_input/deferred | open/reused | 既有后台源码和独立候选不是实际模型/Skill安装；真实组织治理、TG/存储/运行配置与完整验收仍开放。 |
| GAP-08 工作台与通知 | partial/reused | not_assessed/deferred | partial/reused | partial/reused | open/reused | 169普通notification服务已active-enabled；不由active推断持续消费或跨渠道送达，真实收件人/未知状态对账与完整工作台验收仍开放。 |
| GAP-09 真实Codex秘书接入 | partial/reused | not_assessed/deferred | blocked/reused | awaiting_input/deferred | open/reused | systemd249目标不启broker；真实模型/精确候选安装/合格原生运行和完整会话工具执行仍开放。 |
| GAP-10 AI原生执行隔离 | not_assessed/deferred | not_assessed/deferred | blocked/reused | awaiting_input/deferred | open/reused | 隔离源码/本地证据不等于目标运行；必须合格systemd&gt;=255目标、cgroup-v2/可信路径/pins与真实限制验收。 |
| GAP-11 AI计划与授权 | partial/reused | not_assessed/deferred | not_assessed/deferred | awaiting_input/deferred | open/reused | 已有准确授权/原会话/MFA边界保留；公司预授权采纳和真实模型计划→审批→取消/撤权旅程仍开放。 |
| GAP-12 秘书业务工具 | partial/reused | not_assessed/deferred | not_assessed/deferred | awaiting_input/deferred | open/reused | 有界普通业务工具已存在，不把所有open重报为待开发；更广工具须明确需求，真实Codex/业务样本/Skill验收仍开放。 |
| GAP-13 八项Skill正式发布 | partial/reused | not_assessed/deferred | not_assessed/deferred | awaiting_input/reused | open/reused | 八源码包仍draft；真实评测、信任/签名/公司批准、合格目标精确安装与正式发布/回退验收仍开放。 |
| GAP-15 股东TG入口 | partial/reused | not_assessed/deferred | not_assessed/deferred | awaiting_input/reused | open/reused | 真实Bot/群/人员绑定/入站/执行/独立披露及送达/人工对账验收仍开放，未知结果不自动重发。 |
| GAP-16 Android构建与发布 | partial/reused | not_assessed/deferred | deferred/reused | awaiting_input/deferred | open/reused | Android JS/新APK按用户授权延期；九freeze/APK164保持业务163/schema129，正式签名/发布资料和准确产物验收仍开放。 |
| GAP-18 四端业务覆盖 | partial/reused | not_assessed/deferred | not_assessed/deferred | awaiting_input/deferred | open/reused | 四端目标和共享源码保留；完整真实正常/失败/冲突跨模块旅程、平台准入和正式Android产物仍开放，旧APK不冒充171。 |
| GAP-19 微信／抖音平台接入与发布准备 | not_assessed/deferred | not_assessed/deferred | not_assessed/deferred | awaiting_input/reused | open/reused | 微信/抖音真实平台主体、AppID、密钥/域名、审核资料及真实配置/发布仍开放，构建不代替准入。 |
| GAP-20 实际OSS＋R2 | not_assessed/deferred | not_assessed/deferred | not_assessed/deferred | awaiting_input/reused | open/reused | 未配置cloud workers保持停用；真实OSS/R2身份/版本/CORS、扫描/复制/恢复/准确清理验收仍开放。 |
| GAP-23 服务监控与告警 | partial/reused | not_assessed/deferred | not_assessed/deferred | awaiting_input/deferred | open/reused | 已有资源/站内提醒源码不能替代独立目标安装；真实故障/恢复/采集断流unknown与独立外部告警仍开放。 |
| GAP-24 生产部署与发布工程 | partial/reused | partial/reused | partial/reused | partial/reused | open/reused | 169内网HTTP/普通服务已部署，不再当前宣称ACL暂停/HTTPS必需；171优化实际部署、原生CI/故障处置/回退仍待受控证据。 |
| GAP-25 生产数据持久化 | not_assessed/deferred | not_assessed/deferred | partial/reused | partial/reused | open/reused | 169独立PG18已运行、137迁移/角色核对已有真实回执；普通持久性/实际事务与后续升级验收仍开放，不引入历史迁移或灾备门槛。 |
| GAP-26 依赖安全与产物 | partial/reused | partial/reused | partial/reused | partial/reused | open/reused | 169精确包已构建并部署；当前正式依赖风险签核/签名/正式Android等产物仍开放，历史audit不冒充171新跑。 |
| GAP-28 当前范围完整验收 | partial/reused | not_assessed/deferred | partial/reused | partial/reused | open/reused | 23正式包及适用30AC/72TC继续开放；本机源码/选定通过/HTTP部署均不替代完整真实制度、配置与业务签署。 |

excluded（不是通过）: GAP-14, GAP-17, GAP-21, GAP-22, GAP-27.

## 4. Immutable refs、as-of与未来结果 / Provenance

| Source | 保留策略 | SHA-256（精确bytes） | 本次读取状态 |
| --- | --- | --- | --- |
| [04-current-scope.json](<04-current-scope.json>) | immutable | df319d5248a3370e9c5a42699c7f17ab08791d6f3ab6f52756255082b132e7ac | verified |
| [170-optimization-backlog.json](<../development/170-optimization-backlog.json>) | immutable | af09608d81281a7f51aa3106de1acd060e6ab4c149e4e2c6435920a162ee2609 | verified |
| [171-batch-code-plan.json](<../development/171-batch-code-plan.json>) | snapshot | f24f47b222e69036f0ceb99f26a53584f85f0980946630b5244f8c9a7a7e9609 | verified |
| [freeze-code-repair9.json](<../quality/evidence/batch-round-169/freeze-code-repair9.json>) | immutable | 636fc168582d18fca16f95f50a1c58aa3e42633ced4f7d713f87b49304d10c5f | verified |
| [169-http-deployment.json](<../quality/evidence/batch-round-169/169-http-deployment.json>) | immutable | 191cb63a94cc6a0a806a8757d4b3e078cfd52b4de6cfe56af39c00994ace455a | verified |
| [169-http-verification.json](<../quality/evidence/batch-round-169/169-http-verification.json>) | immutable | d4322f549cfe0dd578fcb0e1c6b1e6152aa81c166184aa354c2bbc00d0cf2a31 | verified |
| [http-deployment-checks-repair9.json](<../quality/evidence/batch-round-169/http-deployment-checks-repair9.json>) | immutable | 6ea979273b376cc3037e8af77b12c01decb076ff78d30b516010f47936876ed8 | verified |
| [clients-initial.json](<../quality/evidence/batch-round-171/clients-initial.json>) | future | pending / 未pin | available_unpinned |
| [native-windows-initial.json](<../quality/evidence/batch-round-171/native-windows-initial.json>) | future | pending / 未pin | pending |
| [release-initial.json](<../quality/evidence/batch-round-171/release-initial.json>) | future | pending / 未pin | available_unpinned |
| [freeze-code-repair3.json](<../quality/evidence/batch-round-171/freeze-code-repair3.json>) | immutable | ec5ee4c7ab2e26f5e9771dbf13a52d09b7b005e36d45bd7a3c96f06ad4b35193 | verified |
| [171-final-verification.json](<../quality/evidence/batch-round-171/171-final-verification.json>) | immutable | 990c20228858c0725a68e7b11052a3d0a024041c17791b18734eed51ca6f32a9 | verified |
| [172-batch-code-plan.json](<../development/172-batch-code-plan.json>) | snapshot | 2830dbd87e3b138d5b6a59f795e32e3f1c7b6a32094825501b46e0d274b5d344 | verified |
| [freeze-code-mapping-amendment.json](<../quality/evidence/batch-round-172/freeze-code-mapping-amendment.json>) | immutable | 51da79190998eca867982b329cb8e2d1533aa209c5bfcfa0be9cec2019fe77d7 | verified |
| [172-local-final-verification.json](<../quality/evidence/batch-round-172/172-local-final-verification.json>) | immutable | fa6aaee0a9236b8a36739364e22dfe0845c171cdeaf7be1aee3d6ab3883b902b | verified |
| [172-final-verification.json](<../quality/evidence/batch-round-172/172-final-verification.json>) | immutable | 03f6f46dad804fd022f654bdac0a60cafbf2ccb4738793841890ea3c56a02bbf | verified |
| [173-batch-code-plan.json](<../development/173-batch-code-plan.json>) | snapshot | b065b8fadf47a84e6aef0d2076a55120cfc67ad93703c4adbf3bfc3648f88b1c | verified |
| [freeze-code-repair1.json](<../quality/evidence/batch-round-173/freeze-code-repair1.json>) | immutable | 553d4c256f4b500ccae353b4e8c9414da54eb49c1dc2349995fb131852649238 | verified |
| [173-final-verification.json](<../quality/evidence/batch-round-173/173-final-verification.json>) | immutable | 0dd09c6886bbe87fa073e9d06912fc0fb3f9ebb4ab8ba01efc0452bfde96ea42 | verified |
| [174-batch-code-plan.json](<../development/174-batch-code-plan.json>) | snapshot | 065f7b4602e0dc6788fdb7db62e5ce891658a950bcc8fcbfeb6e4ea7c62e6e03 | verified |
| [freeze-code-repair1.json](<../quality/evidence/batch-round-174/freeze-code-repair1.json>) | immutable | 231c6e42f12b4b32a9fa2881bb121a7ec5ad20f3930861c46c8ee2c37612c0df | verified |
| [174-final-verification.json](<../quality/evidence/batch-round-174/174-final-verification.json>) | immutable | c40d96b4839ab87d26cde4210f9570b7b6ec752022cb789d599c9e5e7605f23e | verified |
| [175-batch-code-plan.json](<../development/175-batch-code-plan.json>) | snapshot | efb6d759b4c5f9b7373f541587257fe66af6b5515a3eba943b011c6ee4de277a | verified |
| [freeze-code-repair1.json](<../quality/evidence/batch-round-175/freeze-code-repair1.json>) | immutable | 96a754d4a11b34a1a00b104470a2ebe40a4decea2901c5207d7e4bbdbd764bbc | verified |
| [175-final-verification.json](<../quality/evidence/batch-round-175/175-final-verification.json>) | immutable | 45d64330534db2418fefb0127b013fef2adb868cda79865b463493995c2da5db | verified |
| [176-batch-code-plan.json](<../development/176-batch-code-plan.json>) | snapshot | 82139b0cd27addc9eb86bb08ad5d9ec24165ac2c6444e241e3328efdf8bbe6da | verified |
| [freeze-code-repair1.json](<../quality/evidence/batch-round-176/freeze-code-repair1.json>) | immutable | 0ebf91e41456934a774780c3716e07ccbbec0cbee96c650d7196743cb86f68fe | verified |
| [176-final-verification.json](<../quality/evidence/batch-round-176/176-final-verification.json>) | immutable | e82ffcd72a887c246247973b35509ef4e45eefcdb2abcc74f13be6b88953c601 | verified |
| [177-batch-code-plan.json](<../development/177-batch-code-plan.json>) | snapshot | 9b80f70fe8f88e7020eb9641f433103c23a27017796d9e288e2a4c6c738db4d3 | verified |
| [freeze-code-repair4.json](<../quality/evidence/batch-round-177/freeze-code-repair4.json>) | immutable | e15f4c54ca89527f5b399a7c4ac244fa4d6180856e90e0b93f47b7ec66d622a9 | verified |
| [freeze-code-repair2.json](<../quality/evidence/batch-round-177/freeze-code-repair2.json>) | immutable | 9f7fbe1abee6b44b5584a006f3cbdafddeb946e8dd9330bbb8e7bc87d5c6b784 | verified |
| [177-final-verification.json](<../quality/evidence/batch-round-177/177-final-verification.json>) | immutable | 0570e172316ec4f30d88561821d1476eae337af97b9c2338827426ce464dbc81 | verified |
| [178-batch-code-plan.json](<../development/178-batch-code-plan.json>) | snapshot | 08eaf7c95fb3c65711e5f4a3f7faff86eaa3f204bde86fd368adc3a6a4950f8d | verified |
| [freeze-code-repair1.json](<../quality/evidence/batch-round-178/freeze-code-repair1.json>) | immutable | 5156de249e56d16487b5056bfc167d6d518a66395b85bb5e266219ba82e4ea3e | verified |
| [freeze-code-initial.json](<../quality/evidence/batch-round-178/freeze-code-initial.json>) | immutable | a3ec18b974e582fec5a1838b1bd8cb5cb2b02b5888fefb9a3d75122a30777928 | verified |
| [178-final-verification.json](<../quality/evidence/batch-round-178/178-final-verification.json>) | immutable | e9f171b0412f69c2bb6cd3e869f3879a1827da41dd09235da6f5f031ee4f58c2 | verified |
| [179-batch-code-plan.json](<../development/179-batch-code-plan.json>) | snapshot | 97b520165d8d0380f3550bad73bc10e294f2358ceee1abf41c27803169ef46f5 | verified |
| [freeze-code-repair2.json](<../quality/evidence/batch-round-179/freeze-code-repair2.json>) | immutable | 64d2cab8343784f03576a00d7f082300e56e5bb8f872027e1a64ace97dd1e0d2 | verified |
| [freeze-code-repair1.json](<../quality/evidence/batch-round-179/freeze-code-repair1.json>) | immutable | ecd27e20d3675d0543943e16a2f72169c2040178a45306a729948c391b8899f1 | verified |
| [179-final-verification.json](<../quality/evidence/batch-round-179/179-final-verification.json>) | immutable | 23a811f684fc6ff9531c7c5c5cc1a3cf2c5a26f9fa60426dd436606b85bc3e2a | verified |
| [180-batch-code-plan.json](<../development/180-batch-code-plan.json>) | snapshot | 04b6a9aa68d80ec99399a0bc68644b53e5e7d146c3ea03624e8d55cb14248684 | verified |
| [freeze-code-initial.json](<../quality/evidence/batch-round-180/freeze-code-initial.json>) | immutable | 40203240412df6901f458ace9845b9c3e9ce9db93d9fa50159dfadd7515463b1 | verified |
| [180-final-verification.json](<../quality/evidence/batch-round-180/180-final-verification.json>) | immutable | 8ec86ec465a6124574152849888f3c25cd9f4679d5866ab83495189a2afad51e | verified |
| [181-batch-code-plan.json](<../development/181-batch-code-plan.json>) | snapshot | bb88e52873946a795fe8fa930f2434bc8b64fe6cd853b42e3ead44b4f59ea5ec | verified |
| [freeze-code-initial.json](<../quality/evidence/batch-round-181/freeze-code-initial.json>) | immutable | df5985a765043b795c70f76de71047f8a0d24e9454f24c240cace0eba27b7fdb | verified |
| [181-final-verification.json](<../quality/evidence/batch-round-181/181-final-verification.json>) | immutable | 39ac40890f72ab0d6bf14bc72accd29c993c7e7bad1606900fb78013bb8f0018 | verified |
| [182-batch-code-plan.json](<../development/182-batch-code-plan.json>) | snapshot | 263c03831af3063a284ef08674f5f1a29f28a925c1d34f2194c680a11178df6c | verified |
| [freeze-code-repair1.json](<../quality/evidence/batch-round-182/freeze-code-repair1.json>) | immutable | b471788a33e43abc31c11c41de4e7ab15d45717b9e12143edf60cc7c56772680 | verified |
| [freeze-code-initial.json](<../quality/evidence/batch-round-182/freeze-code-initial.json>) | immutable | 089614233e3dc6057fe43450219ae4c0da3770c99ba27bfac36066d4e769e616 | verified |
| [182-final-verification.json](<../quality/evidence/batch-round-182/182-final-verification.json>) | immutable | 5bd3b6d2f8372415a8369d8b6e74c939910fabccd701107803e9b57aad58c2a9 | verified |
| [183-batch-code-plan.json](<../development/183-batch-code-plan.json>) | snapshot | ef7851f8587a370a5a5d3a118624fd79c97ebdb7330a281ce8a4c85b601c6609 | verified |
| [freeze-code-repair3.json](<../quality/evidence/batch-round-183/freeze-code-repair3.json>) | immutable | 477946c24dba1f97f90cd9f483c804a663982f46a6cb83ee69112a9a66ff9981 | verified |
| [183-final-verification.json](<../quality/evidence/batch-round-183/183-final-verification.json>) | immutable | b3b1be75c7e9921b5bca92d4257bfcf5d4cb4f919bb36f9be057b46542bb5194 | verified |
| [184-batch-code-plan.json](<../development/184-batch-code-plan.json>) | snapshot | 7c09ee6bc695a0189a272dc8069f86a752102421dd9f0a07a5015bb36159f540 | verified |
| [freeze-code-repair1.json](<../quality/evidence/batch-round-184/freeze-code-repair1.json>) | immutable | 3a01a22e8bc848287a65f255b9bfbed49a58508646a0fbc61aeb80340f546fa5 | verified |
| [184-local-verification.json](<../quality/evidence/batch-round-184/184-local-verification.json>) | immutable | 37d798745b57ead473fe5d874cb1188ec9415d6417e18443c1aa4e678adedbca | verified |
| [185-batch-code-plan.json](<../development/185-batch-code-plan.json>) | snapshot | 84ab2df227d229b64e5532eade7277f4963844589e99fcb740e7708bf89881a0 | verified |
| [freeze-code-repair1.json](<../quality/evidence/batch-round-185/freeze-code-repair1.json>) | immutable | 03029012b9ea8c0fbe20b3529c8e7c2a99517695559c92e99f8a136a106776f1 | verified |
| [185-final-verification.json](<../quality/evidence/batch-round-185/185-final-verification.json>) | immutable | b9493df33e41990bf4dcf7ba3f05f13b7f3069f047b65301dd10b7876f4a33fa | verified |

可变当前计划只保留as-of hash；漂移显示warning并要求显式刷新，不阻断独立结果引用。future文件不存在或未pin时保持pending，不猜测未来receipt schema。

169历史文档中的ACL暂停、未部署、旧HTTPS设计是各自as-of记录；当前部署/配置层只采用真实HTTP回执，不更改任何旧receipt。

### 读取提示 / Warnings

- clients-171: available but not adopted; explicitly pin hash/projections before use
- release-171: available but not adopted; explicitly pin hash/projections before use

## 5. 受控CLI / Controlled projection

仅验证离线JSON/哈希，不运行tests/build/network；render默认只给计划，显式apply还须相同plan hash。唯一可写目标是本页。

```text
python app/scripts/current_state.py validate
python app/scripts/current_state.py plan
python app/scripts/current_state.py render
python app/scripts/current_state.py render --apply --expect-plan-sha256 <plan-sha256>
```

不会写README、CHANGELOG、root AGENTS、169历史文档或原receipt；不自动启用服务、不自动重试写业务、不把计划名当实现。
