# 175：原样性能基线（已测量，未优化）

五项测量／fixture／工具任务已完整实现；initial和repair1各封存2987份源码，再统一验证。准确结论见[最终回执](<../quality/evidence/batch-round-175/175-final-verification.json>)和[实际分析](<../quality/evidence/batch-round-175/175-measurement-analysis-repair1-reparsed.json>)。本轮未改生产实现、API或schema137，未新建175服务包、未部署。

## 已执行的合同

| 任务 | 实际执行 | 保留边界 |
| --- | --- | --- |
| C175-01 文件页 | 原Files服务20/100、first/next、公司/项目/hold/head/trashed/viewer/archive/revoke；每组重复3次，原detail六能力及种子oracle一致 | sql_client.Observed是客户端查询计数，不是SQL内部函数执行次数；setup、认证、detail oracle在测量外 |
| C175-02 CSV | 原renderer的1/8/16MiB、64/128/512KiB分块；独立1332-byte golden和SHA、37-byte尾块；24组benchmark | 每组1x，ns/op是wall elapsed，不是CPU时间/p95；纯CSV不代替PG当前授权，原导出生命周期回归另有实际执行 |
| C175-03 调度 | 原scheduler的999/1000/1001/1500有限种子、HK/LA/Kiritimati三时区、实际DB日期、去重和尾部 | [singleton约束](<../../app/backend/migrations/0001_identity_platform.sql#L1-L10>)保持；org_count=1，不是多组织或持续到达公平性证明 |
| C175-04 原生PG | 新owner/data/随机非默认loopback端口，实际设置核对；11-byte提交/回滚探针正常stop/start | 探针不是业务job持久性、断电、灾备或历史迁移；所属PID已停止，目录保留 |
| C175-05 证据 | 严格解析、175台账与来源绑定；8个选定新源码的future object exact restore | 8文件不是全2987源码替代；完整ZIP和所有旧receipt/tag保持原样 |

## 实际基线

- 公司文件页20/100条：113/561次客户端SQL；同项目页133/661次。混合hold/head矩阵全部oracle相等。这是重复往返基线，不是优化收益。
- 16MiB CSV完整重建约196.48ms、80.60MiB累计分配；按64KiB下载重复256次重建，约56.42s、20632.38MiB累计分配；512KiB重复32次，约7.13s、2579.06MiB。基准不含网络和当前PG授权成本。
- 1000订阅首次5001次SQL、约0.77–0.83s；1500有限种子第二次500/2501次SQL、约0.383s，最终无重复。无持续新负载或跨组织结论。
- PG18.6、max_connections80、shared_buffers128MB，fsync/full_page_writes/synchronous_commit均on。正常stop/start/reconnect约0.268/0.119/0.103s；已提交11字节不变、rollback行不存在。

## 初失败与修复时序

原生实际81条测试通过、70条原始测量与24组基准完成，但[initial原回执](<../quality/evidence/batch-round-175/native-initial.json>)整体false：collector未识别Go日志的文件:行号前缀。Windows首轮测量工具12项中1项fixture错误地要求“准确owner且无PID”抛异常。收齐后集中repair1仅修改collector和对应fixture；13项工具复验通过。

[重解析回执](<../quality/evidence/batch-round-175/native-repair1-reparsed.json>)使用同SHA原始日志，数据库场景未重跑；execution_source为initial，collector_source为repair1。原false回执及[发现记录](<../quality/evidence/batch-round-175/175-initial-findings.json>)不改。

## 下一步与不变量

[176候选设计](<176-measured-optimization-design.md>)仅按此基线限定文件页集合投影、CSV不可变字节复用及调度候选projection；尚未实现，不能按查询比例许诺加速。PG/pool/worker参数不改。

当前目标仍172，173–175未来工具/unit未安装；174产物不改名175。29partial/5pending，OPT09/10/11/13仅baseline recorded，23formalopen、8Skillsdraft。noTLS/HTTPS/CA、noexistingmodechange、noDocker/WSL/VM/emulator；Android新JS/APK及真实公司/外部/平台/模型验收保持开放。
