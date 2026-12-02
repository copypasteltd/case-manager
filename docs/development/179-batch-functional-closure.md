# 179：实际consumer观测与导出列表基线（已验证、已构建，未部署）

[最终回执](<../quality/evidence/batch-round-179/179-final-verification.json>)：3020源码封存，原生latest coverage **10条保留+1条定向fresh=11条**、15条测量；不是11条整批重跑。修复后原生Python契约43条通过0skip。五组件fresh准确构建r-7110186176c91f944d48ef20，887文件/schema137，独立Linux验包通过；**当前仍为177**，未安装或启用179观测。

按[四任务声明](<179-batch-code-plan.json>)先完成全部实际consumer/调用方/用例/工具，initial封存3019源码后统一检查。首次本机native全迁移fixture超时、repair1列表seed错误和传输拒绝均保留，集中修复后只复验受影响输入，不能改旧attempt为通过。

## C179-01/02：默认关闭的实际通知consumer观测

[ConsumerObserver](<../../app/backend/internal/jobqueue/consumer_observer.go>)包裹原ConsumerLag只读聚合；复制实际descriptor，默认off无读取/日志，启用后每分钟最多一次，reader deadline≤1秒。成功/失败都推进下次时间，互斥inflight不重叠，不持锁做DB/log I/O；没有独立goroutine、metrics listener或新API。

[通知worker](<../../app/backend/cmd/platform/notification_worker.go>)从有效CP_OBSERVABILITY_ENABLED读取启用值，把真实notification.Consumer传入观察器，在原loop边界做due check。5分钟degraded阈值是显式内部运维阈值，不是sample cadence或送达SLO。没有为subscription/report worker虚构outbox consumer，不改变调度、claim、去重、lease/fence或业务写事务。

固定日志consumer_observation/log_schema179，只允许consumer、sample_status/source_state/sample_error和聚合计数/nullable时间。错误只给固定category，不公开原err或部分计数；unknown没有历史时仍unknown，不能当emptyhealthy。SQL/参数/用户/组织/job/event/payload不进该日志。snapshot、LastProcessedAt、linked LastJobSucceededAt不是heartbeat或端到端送达证明。

[纯用例](<../../app/backend/internal/jobqueue/consumer_observer_test.go>)核对defaultoff、取消、输入/依赖、分钟cadence、backward clock、描述符隔离、inflight、deadline、完整JSONallowlist及坏快照；[实际调用方用例](<../../app/backend/cmd/platform/notification_observation_test.go>)核对真实descriptor与错误隐私。3条PG观测记录覆盖linked_states/no_history/disabled、6种job state、expiredlease、missingref、otherconsumer隔离和队列表行哈希不变。

repair1使用[四表最小隔离PG fixture](<../../app/backend/internal/jobqueue/consumer_observer_minimal_fixture_test.go>)，只验证真实PostgreSQL下原只读SQL/日志合同；它不含完整生产constraints，不冒全迁移或端到端队列验收。旧ConsumerLag源码及历史fullschema用例不修改，首次fullfixture超时保留。

## C179-03：原ReportExports完整页实测

[基线用例](<../../app/backend/internal/httpapi/optimization179_export_list_test.go>)以普通API创建101个合法export，逐个精确claim对应job，正常worker/fence发布101个snapshot；1个确认成本/项目证据，101个实际source reference。没有禁trigger或手工伪造immutable快照。

独立owner seed在Go排序(created_at,id)DESC；每个返回值14字段含pointer/null与原detail一致；20/100完整遍历均为准确101项无重复/漏项，cursor正确。测量只包ReportExports，setup/auth/detail/seed在外，first/next各3次共12记录：

| 实际页面 | 客户端SQL（含BEGIN/COMMIT） | 3次wall范围 |
| --- | ---: | ---: |
| 完整20条first/next | 25 | 25.98–38.21ms |
| 完整100条first | 105 | 44.41–49.79ms |
| 请求100的next实际尾1条 | 6 | 1.34–3.36ms |

这确认metadata loop仍随行数放大；server can_access等函数不是额外客户端往返，静态N+3 SELECT与实际N+5含事务不同。本轮**未优化生产ReportExports**，不宣CPU/p95/线上收益。other requester/kind/state/cursor/stale org-user/source cost.read负向通过；本轮未造expired fixture，原expired-source例外语义没有据此新签署。

## 精确来源、构建与限制

Consumer/cmd10个通过结果来自repair1源6cfd3c1491204b26b5af6ca75195b133796d847a201817c65fcf5a6c32accf74，list1个fresh结果来自repair2源71beb045ad81bf7b6a37f0aa55b3697decee33cd9de9096b3e9ab826269a52c7。3+12测量15条，各rawlog/source/producer独立绑定，不能说全11重跑。所有ownedPG已停止，正常11byte commit/rollback probe仅为探针，不是业务恢复/断电/灾备。

[准确构建](<../quality/evidence/batch-round-179/server-package-repair2.json>)执行3个Go+Web/runtime共5编译命令，没有把旧组件reuse冒作fresh；[独立Linux验包](<../quality/evidence/batch-round-179/179-independent-inspection-repair2.json>)non-root/887files/137schema通过。Manifest7110186176c91f944d48ef20afa1f9b18dcbfebaf0920136295ca0044535bc93；archivec699b957628335114e9291372770cf96638470ab52fe2a8ecf903899a757f679。

新包保留当前producer的future unit模板；不能直接当177兼容部署包，未替换currentunit/tool/site/配置或切指针。当前[177回执](<../quality/evidence/batch-round-177/177-final-verification.json>)仍准确有效，CP_OBSERVABILITY_ENABLED未由本轮开启。四端源码/runtime/Skills业务输入未改；fresh Web/runtime build不等于新四端业务回归或AndroidJS/APK。

32partial/2pending(OPT13/28)、23formalopen/8draft保持；noTLS/HTTPS/CA、noexistingmodechange、noPGpoolworkerincrease、noDocker/WSL/VM/emulator。真实公司/云/模型/TG/平台/签字与CF域名/PG收益调参/Android新JSAPK继续开放。
