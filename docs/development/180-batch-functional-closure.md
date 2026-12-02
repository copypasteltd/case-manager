# 180：有界导出页元数据投影（实测优化、准确构建，未部署）

[最终分层回执](<../quality/evidence/batch-round-180/180-final-verification.json>)：完整三任务源码/调用方/用例/工具先齐，封存3026源码后统一检查。原生**387个通过结果、0fail/skip**，13条测量，原生Python工具43条通过；准确五组件fresh构建并独立Linux验包通过，当前177目标保持不变。

## 依据179基线，只改当前页元数据

[179基线](<../quality/evidence/batch-round-179/native-repair2.json>)已测得完整20/100条页25/105次客户端SQL。[原ReportExports](<../../app/backend/internal/finance/report_export_list.go>)仅将已授权、已slice的ID页之后的N次metadata查询改为[一次有界投影](<../../app/backend/internal/finance/report_export_projection.go>)。授权ID SQL/predicates/参数/ordering/limit+1、reportIdentity/共享锁、repeatable-read、cursor与commit前后代码均对原179字节核对不变。没有缓存任何权限或新增授权捷径。

新helper仅接受0至100个唯一合法ID；空页返回非nil空数组且不查询，其他页使用参数化unnest WITH ORDINALITY，org/requester与原detail元数据join一致。要求ID/ordinal/行数全部准确，SQL/scan/Rows.Err/JSON/缺行/乱序/重复/extra失败都返回nil，外部不会看到半页。JSON按原json.Unmarshal，不改原schema/DTO。

14字段和caps保持原规则：每行DB clock_timestamp判断expiry，expired清空AsOf/RowCount/CSVBytes/CSVSHA256，只有queued/running/retry_wait可取消，succeeded且SHA非nil才可下载。没有改为now/调用方时钟，也未把一条批量语句与旧多条语句在并发跨expiry瞬间称为严格字节等价。

## 原oracle当前执行与实际收益

[180基线wrapper](<../../app/backend/internal/httpapi/optimization180_export_projection_test.go>)直接调用未改的179原测试；101个普通API导出、normaljob/worker/fence快照、独立seed/order、14字段含pointer/null的detail对照、当前org/user/source权限、cursor与完整101项oracle均重新执行。原文件MEASUREMENT179来源明确标producer179/execution180，不冒新producer或仅复用旧测试结果。

[精确实测对比](<../quality/evidence/batch-round-180/180-measurement-comparison.json>)按scenario/size/page/repeat逐条配对：

| 实际页 | 179客户端SQL | 180客户端SQL | 调用数减少 |
| --- | ---: | ---: | ---: |
| 完整20条first/next | 25 | 6 | 76% |
| 完整100条first | 105 | 6 | 约94.3% |
| 请求100的next实际尾1条 | 6 | 6 | 无减少 |

计数含BEGIN/COMMIT，server权限函数不是额外client roundtrip。3次完整100条wall44.41–49.79ms→31.18–40.29ms；20条范围25.98–38.21ms→17.07–27.49ms，但部分20条next或尾1条repeat更慢，尾1条原1.34–3.36ms→1.55–2.85ms。不是CPU、p95、生产latency或所有请求都提速的保证。

新增状态fixture通过普通queued/succeeded/cancelled、无snapshot、otherowner/cursor；为expiry在INSERT前选择合法created/expires并生成精确job，normalworker先成功再跨DBexpiry，所有immutable/snapshot guards保持开启。来源cost.read撤销后，expired仍按原list例外可见且metadata/caps清空；未过期succeeded隐藏。没有强行把失权后的detail授权规则与expired-list例外混为一谈。

## 验证、准确构建与部署边界

[纯投影用例](<../../app/backend/internal/finance/report_export_projection_test.go>)覆盖每个N1–100的3种确定性顺序、8状态×32nullable组合及19种atomic故障（含顶层组计20个结果）；不引入新property-testing依赖。[原生执行](<../quality/evidence/batch-round-180/native-initial.json>)共6个顶层组，含有限子用例387结果通过，13记录；[原生Python43](<../quality/evidence/batch-round-180/native-toolcontracts-initial.json>)单独是工具契约，不加到业务测试数。18组Windows工具检查通过，release4项Linux-only skip如实保留；没有修复重跑或伪造首次失败。

[五组件fresh准确构建](<../quality/evidence/batch-round-180/server-package-initial.json>)执行3个Go+Web/runtime共5命令，新包**r-4160aff2d7c48168c64d0cc3 /887文件/schema137**。[独立原生Linux验包](<../quality/evidence/batch-round-180/180-independent-inspection-initial.json>)non-root通过exact archive/manifest；不执行应用或部署。Manifest4160aff2d7c48168c64d0cc3c429755feb23d41580ff10b8fbc3abd2a02af3a5，archive2e6cf0b386de0909ab2dc61625cb194d0003eb99412b2d09e3fc27d85c38921b。

当前仍为[177准确目标](<../quality/evidence/batch-round-177/177-final-verification.json>)r-cd0058a1f2acbd84cfb6e0ca/configlocal-server177，179观测off未由本轮启用；新包future unit模板不能直接冒旧177兼容部署包。所有ownedPG已停止、normal11byte sentinel仅探针，不是业务恢复/断电/灾备；无生产连接/业务数据。

原179测试源码与所有旧证据/迁移/四端/runtime/Skills规则保持不变；fresh Web/runtime build不冒四端业务回归或AndroidJS/APK。32partial/2pending(OPT13/28)、23formalopen/8draft保持；noTLS/HTTPS/CA/existingmode/PGpoolworkerincrease、noDocker/WSL/VM/emulator。真实公司/云/模型/TG/平台、CF域名/PG收益调参/Android正式验收继续开放。
