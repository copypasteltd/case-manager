# 180：导出页元数据批量读取验证（已执行，未部署）

[最终回执](<evidence/batch-round-180/180-final-verification.json>)passed=true/application_optimized_this_increment=true/deployed_this_increment=false；当前线上177身份保持原回执。本轮不调整PG/pool/worker参数、不改权限或TLS。

## 整批完成后封存与统一检查

[三任务声明](<../development/180-batch-code-plan.json>)盘点全部34OPT/23GAP；production仅改ReportExports授权ID页后的metadata读取，调用方/用例/工具齐备后[封存3026源码](<evidence/batch-round-180/freeze-code-initial.json>)，source b9a27a73dc4efcce47ebf732167de8dcdfae41f99e8c30667b2870611dbdf798。原authorizedID SQL、reportIdentity/RR、limit+1/order/cursor/commit字节核对不变，旧migrations和原179baseline源码未改。

| 证据 | 实际结果 |
| --- | --- |
| [统一Windows工具](<evidence/batch-round-180/release-initial.json>) | 18组通过：release108发现/104pass/4Linux-only skip；bootstrap55/manifest31/future20/history17/175collector13/176collector29/assembly12/owneddeploy11/observer10/178tool12/179tool13/180tool12/PGCI20/state31/static10/components13/wave7 |
| [原生执行](<evidence/batch-round-180/native-initial.json>)／[原始日志](<evidence/batch-round-180/native-initial-selected-tests.log>) | 387pass/0fail/skip（6顶层+有限子用例），13测量：12列表+1状态；source/tool前后无漂移，ownedPG停止 |
| [原生工具契约](<evidence/batch-round-180/native-toolcontracts-initial.json>) | 180runner12+state31=43pass/0error/fail/skip；不重复Go/DB业务测量 |
| [五组件构建](<evidence/batch-round-180/server-package-initial.json>) | 3Go+Web/runtime共5命令fresh，不是reuse；887files/schema137，全部准确source输入绑定 |
| [独立Linux验包](<evidence/batch-round-180/180-independent-inspection-initial.json>) | non-root/manifest/archive/887files/137migration通过，未执行应用或安装服务 |

## 有界域与失败关闭

最大100ID；空不查询；ID合法/唯一与case-duplicate检查。fake DBTX/Rows覆盖N1–100每个3种顺序，8state×32nullable、全部14字段/JSON语义/空SHA、SQL/参数/context，query/scan/Rows.Err/JSON/缺行/extra/ordinal/ID次序等错误均整页nil且关闭Rows。生产参数化投影只join已选ID+org/requester，不缓存授权、不改snapshot下载或worker。

## 实际179→180对比

[对比回执](<evidence/batch-round-180/180-measurement-comparison.json>)按12个scenario/size/page/repeat配对。原179完整101合法export/job/snapshot由180wrapper重新执行，原MEASUREMENT179/file准确标producer179/execution180；不是改旧回执数字。14字段seed/detail、完整101无重复/丢失、filter/cursor/currentorg-user/sourceauthority均通过。

完整20条SQL25→6（-76%），100条105→6（约-94.3%）；100next尾1条6→6。SQL含BEGIN/COMMIT，不计server permission函数为额外往返。100首wall44.41–49.79ms→31.18–40.29ms；20页17.07–27.49ms，相比原25.98–38.21ms但有单次next更慢；尾1条有repeat更慢。不作CPU/p95/线上延迟或全部case提速声称。

## 状态、过期与当前权限

普通API queued无snapshot/canCancel，normalworker succeeded全14字段与原detail一致，普通cancelled caps/空metadata通过。短期export按INSERT前合法时限/精确Queue.Enqueue job建立，normalworker先成功，boundedDBwait跨expires_at；未禁trigger、不更新immutable记录或替换时钟。随后cost.read失权：expired仍按原list例外可见，AsOf/RowCount/CSVBytes/CSVSHA256四NULL和两caps false；未过期succeeded隐藏；otherowner/cursorfilter隔离通过。原detail失权规则与list expired例外独立，不强制此时detail相等。

clock_timestamp仍每行DBclock，但一条batch不同于旧N条statement的时间位置；临界并发expiry不承诺同一瞬间输出字节完全一致。正常11bytecommit/rollback重启探针前后一致，PG18.6/max80/shared128MB/durability3on不改；ownedPG已停止，探针不等业务恢复/灾备。

## 产物与目标独立

新包r-4160aff2d7c48168c64d0cc3，manifest4160aff2d7c48168c64d0cc3c429755feb23d41580ff10b8fbc3abd2a02af3a5，archive2e6cf0b386de0909ab2dc61625cb194d0003eb99412b2d09e3fc27d85c38921b。**未部署**，future unit模板不冒旧177compatibilitymanifest。

当前仍[177](<evidence/batch-round-177/177-final-verification.json>)r-cd0058a1f2acbd84cfb6e0ca/configlocal-server177；未启179观测/未替installedtool/site/unit/指针。四端源码/旧evidence/migrations/Skills和真实外部接受不自动变化。[限定源码复核](<evidence/batch-round-180/180-bounded-source-review.json>)无确定finding，仅指定source覆盖，非全安全/业务签署。

32partial/2pending、23formalopen/8draft，noTLS/HTTPS/CA/existingmode/PGpoolworkerincrease/noDocker/WSL/VM/emulator；AndroidJSAPK/CF域名/PG测量调优/真实公司云模型TG平台验收仍开放。没有新截图或完整四端业务回归声称。
