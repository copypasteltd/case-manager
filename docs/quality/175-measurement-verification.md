# 175：实际性能基线与来源核对（未优化、未部署）

[最终汇总](<evidence/batch-round-175/175-final-verification.json>)passed=true、measurement_only=true、application_optimized=false；准确来源为原生执行initial与collector repair1的分层记录，不是原始失败改成成功。

## 封存与统一检查

| 来源 | 实际结果 |
| --- | --- |
| [initial封存](<evidence/batch-round-175/freeze-code-initial.json>)／[ZIP](<evidence/batch-round-175/code-wave-initial.zip>) | 2987 source，执行源摘要c330308258dd121b90a10c379ec4c67dd1b05b90e9e1eb58ec38148da8edabec |
| [initial工具](<evidence/batch-round-175/release-initial.json>) | release108发现/104pass/4Linux-only skip；bootstrap55、runner18、future20、history17、PGCI20、state23、static10、components13、wave7通过；performance12中1fixture失败 |
| [原生initial](<evidence/batch-round-175/native-initial.json>) | 81条测试pass，0fail/skip；24组benchmark；原overall=false、measurement_missing，不能称首次全通过 |
| [repair1封存](<evidence/batch-round-175/freeze-code-repair1.json>)／[ZIP](<evidence/batch-round-175/code-wave-repair1.zip>) | 2987 source，collector源8d90827ad6f4c8912a3a0c99c9b3669171708442cb9743945f113f919688dda7；仅collector及其fixture两文件变化 |
| [受影响复验](<evidence/batch-round-175/release-repair1.json>) | performance13通过；其它工具初检沿用，不冒重跑 |
| [准确原日志重解析](<evidence/batch-round-175/native-repair1-reparsed.json>) | 同SHA日志重解析得到70条测量、24组benchmark、81pass；DB场景未重跑，原false回执保留 |

[首轮发现](<evidence/batch-round-175/175-initial-findings.json>)：Go t.Log实际带文件名:行号，初collector只识别marker行首；修复只接受三个准确producer/test/package的锚定前缀并保严格schema。清理fixture修复区分“准确owner、无PID时no-op”和“owner不符/坏PID拒绝”，不削弱真实身份核对。

## 实际基线与限制

准确分析：[全部矩阵及基准](<evidence/batch-round-175/175-measurement-analysis-repair1-reparsed.json>)。

| 项 | 实际观测 | 不可外推 |
| --- | --- | --- |
| 文件页 | 公司20/100为113/561 SQLclient；同项目133/661；混合hold/head下6cap、legal_hold、head/scope等detail/seed oracle一致；每组3次 | 非SQL内部函数次数、非生产p95；next100仅剩1条，不冒100满页 |
| CSV16MiB | full196.48ms/80.60MiBalloc；64KiB256次full重建56.42s/20632.38MiBalloc；512KiB32次7.13s/2579.06MiBalloc | 1xwall与累计分配，不是CPU时间/峰值RSS/p95；纯CSV不含PG权限/网络 |
| 调度 | 999/1000/1001/1500有限种子；1000首次5001SQL，1500第二500/2501SQL；无重复、有限尾部完成 | org_count=1；三时区不是三组织，未测持续新到达公平性；实际DB时钟，未伪固定日期 |
| PG持久性 | PG18.6，80 connections/128MB，fsync/full_page_writes/synchronous_commit on；11byte提交/rollback探针正常重启一致 | 非业务job恢复、OS冷缓存、断电、迁移或灾备；无调参收益 |

实际stop/start/reconnect约0.268461/0.118690/0.102537秒；cleaned owned PID absent、目录保留。原生进程982125及owned集群已结束，不触及生产服务/DB。

## 原始输出、future objects与重用

- [原selected日志](<evidence/batch-round-175/native-initial-selected-tests.log>)和[原CSV日志](<evidence/batch-round-175/native-initial-csv-benchmark.log>)的SHA由重解析回执固定。execution_source=initial，collector_source=repair1；不能把81条DB测试说成repair1重跑。
- [8选定源object manifest](<evidence/batch-round-175/175-selected-source-object-manifest.json>)与[准确还原](<evidence/batch-round-175/175-selected-source-object-verification.json>)只覆盖8个明确的新测量/工具输入，future175显式opt-in。不是全2987文件替代；原完整ZIP、169–174旧receipt/tag保持。
- Web724/mobile554+92+navigation30+AST3+home53+init14/runtime77等174来源保留、未重跑；本轮仅新增测试与测量工具，生产输入摘要相同。未重建175server/client包，174产物不改名175。

## 当前范围

台账仍29partial/5pending，OPT09/10/11/13只记baseline recorded，生产优化未实现。当前目标172；173–175工具/unit未安装。schema137、23formalopen、8Skillsdraft；noTLS/HTTPS/CA、noexistingmodechange、noDocker/WSL/VM/emulator、无PG/pool/worker调大；AndroidJS/APK及真实公司/云/模型/TG/平台与业务验收继续开放。

[176设计](<../development/176-measured-optimization-design.md>)依据此基线另起完整代码批次，不是已实现优化或承诺按查询比加速。
