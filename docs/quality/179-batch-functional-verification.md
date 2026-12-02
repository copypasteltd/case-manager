# 179：实际consumer观测、列表基线与准确构建验证

[最终分层回执](<evidence/batch-round-179/179-final-verification.json>)passed=true，deployed_this_increment=false，application_optimized_this_increment=false；observer support implemented。当前服务仍177，不连接生产DB或启用观测。

## 封存／初失败／集中修复／定向复验

| 来源 | 实际结果与边界 |
| --- | --- |
| [initial seal](<evidence/batch-round-179/freeze-code-initial.json>) | 3019源码先齐再封存；34OPT/23GAP保持原编号与formalopen |
| [统一工具initial](<evidence/batch-round-179/release-initial.json>) | 17组通过；release108发现/104pass/4Linux-only skip，bootstrap55/manifest28/future20/history17/175collector13/176collector29/assembly12/owneddeploy11/observer10/178tool12/179tool12/PGCI20/state30/static10/components13/wave7 |
| [本机迁移超时](<evidence/batch-round-179/179-initial-findings.json>)／[原始日志](<evidence/batch-round-179/native-windows-initial-interrupted.log>) | 既有ConsumerLag fullschema和新observer共享fixture各10分钟Apply超时，分别在迁移0078/0057；旧迁移未改。进程中止后无179测量被接纳，不冒正常fullschema通过 |
| [终止只读核验](<evidence/batch-round-179/179-windows-initial-termination.json>) | owned PID30404保留process object已signaled/exit1，loopback51544关闭；已停止而非仍运行。旧cluster目录保留；仅在pg_ctl报无进程后清理stale marker，不动无关进程 |
| [repair1 seal](<evidence/batch-round-179/freeze-code-repair1.json>)／[工具](<evidence/batch-round-179/release-repair1.json>) | 新observer用四表minimalfixture，保原ConsumerLag源码/历史fullfixture，selector限新179；3020源码，179tool12/state30通过 |
| [native repair1](<evidence/batch-round-179/native-repair1.json>)／[原日志](<evidence/batch-round-179/native-repair1-selected-tests.log>) | 10pass/1fail/0skip；consumer3record和cmd/privacy通过；list101exports/snapshots已生成，但seed统计使用不存在的costs表，失败保留、无list记录 |
| [repair2发现](<evidence/batch-round-179/179-repair1-findings.json>)／[seal](<evidence/batch-round-179/freeze-code-repair2.json>) | 只修seed为actual_cost_entries、补严格report-list定向runner和用例；不改productionReportExports/observer。工具13通过 |
| [native list定向](<evidence/batch-round-179/native-repair2.json>)／[原日志](<evidence/batch-round-179/native-repair2-selected-tests.log>) | 1pass/0fail/skip、12条记录，只选list。当前coverage10retained+1fresh=11，**不是11条整批重跑**；consumer原3记录保留 |
| [原生Python契约](<evidence/batch-round-179/native-toolcontracts-repair2.json>) | repair2 runner13+state30=43通过，0error/fail/skip，未重跑consumer/list测量 |

同名extractor再次上传遭exclusive拒绝，启动前先只读核对源码ZIP/freeze/extractor摘要与source/invocation/work不存在，才继续已验证传输；没有重放旧激活或未知执行。

## 实际测量

3个consumer场景：linked_states、no_history、disabled；enabled1read/1log，disabled0/0，全队列计数及完整行哈希不变，固定allowlist排除私有identity/payload。纯/cmd用例验证真实notification descriptor/defaultoff/1分钟错误cadence/≤1s deadline/nooverlap/unknown-error分离。这是本地运维snapshot而非heartbeat、送达保证或长期运行证据。minimalfixture不验证全生产DDL/constraints。

12个list记录：普通API+normalworker产生101合法export/job/snapshot、1实际cost和101引用；20/100first-next各3次，完整20/100页实测25/105次客户端SQL（含BEGIN/COMMIT），100next尾1条6次。各次14字段seed/detail/cursor和准确101完整inventory通过。20条25.98–38.21ms、100首44.41–49.79ms、尾1条1.34–3.36ms，仅小样本wall，不是CPU/p95/生产capacity或优化收益。生产list未改，当前是下轮boundedmetadata projection的基线。

每次独立nativePG18.6/max80/shared128MB/三项durability on保持；当前pool/worker不调大。正常11-byte commit/rollback probe前后相同，所有ownedcluster停止且目录保留；非业务恢复/灾备。

## 产物与当前部署分开

[新包构建](<evidence/batch-round-179/server-package-repair2.json>)五组件fresh、5编译命令；release r-7110186176c91f944d48ef20 /887files/schema137。[独立原生Linux验包](<evidence/batch-round-179/179-independent-inspection-repair2.json>)non-root通过exact archive/manifest，未安装/启动。Manifest7110186176c91f944d48ef20afa1f9b18dcbfebaf0920136295ca0044535bc93；archivec699b957628335114e9291372770cf96638470ab52fe2a8ecf903899a757f679。

当前target仍[177准确回执](<evidence/batch-round-177/177-final-verification.json>)r-cd0058a1f2acbd84cfb6e0ca/configlocal-server177，观测off。新179包future unit模板不能直接冒177compatibility包，未改installedtool/site/unit/指针。旧源码ZIP/回执/tag/迁移不改。[限定源码复核](<evidence/batch-round-179/179-bounded-source-review.json>)无确定finding，仅指定source review、不冒测试执行。

32partial/2pending、23formalopen/8draft不变；noTLS/HTTPS/CA/existingmode/PGpoolworkerincrease、noDocker/WSL/VM/emulator。AndroidJS/APK、公司/云/模型/TG/平台签署/CF域名/PG收益调优继续开放；没有新截图或完整四端业务回归声称。
