# 175：隔离原生测量的实际执行边界

本轮已经完成原生测量和清理，见[最终回执](<../quality/evidence/batch-round-175/175-final-verification.json>)、[运行原回执](<../quality/evidence/batch-round-175/native-initial.json>)及[修复收集回执](<../quality/evidence/batch-round-175/native-repair1-reparsed.json>)。不是生产运行/调参/安装手册。

## 隔离与归属

- non-root原生Linux、准确封存源码及runner hash；全新数据目录、随机loopback端口（排除5432和18432）、新随机凭据；不读development配置、不接现有cluster、不改已有mode。
- 显式Go1.27.3、PG18.6工具和离线module/build cache；缓存复用不复用旧PG数据、角色凭据或owner。
- child clean environment只传固定测试连接；密码不在argv或公共回执。测试须CP_ENV=test且显式127.0.0.1/postgres目的地。
- 实际PG80 connections、128MB shared_buffers、SSL off、三项durability on；pool10/1和15s基线不提高。
- 命令分为selected tests、CSV benchmark、normal restart probe；单阶段失败仍记录并执行清理，不把cleanup请求当成功。

## CLI语法（只供未来另行审阅的新隔离attempt）

依据[源码](<../../app/scripts/performance_measurement175.py>)，不能直接对已运行目录重复执行，也不能用此命令操作当前172：

```bash
python3 -I -B /reviewed-source/app/scripts/performance_measurement175.py \
  --source-root /new-isolated-source \
  --freeze-json /reviewed-freeze.json --expected-sha '<freeze-file-sha256>' \
  --new-work-dir /absent-owned-work --go-bin /reviewed-go/bin/go \
  --pg-prefix /reviewed-pg --module-cache /reviewed-module-cache \
  --build-cache /reviewed-build-cache --attempt '<new-attempt>'
```

所有路径/摘要均是占位，必须先核对准确source map、tool hashes、目录归属和absence；不能猜默认开发库。已完成attempt保留原结果，使用新attempt，不能reset/adopt。工具不执行自动优化。

## 正常重启与清理

11字节独立binary sentinel在单独事务提交；另一行明确回滚。正常停止全部owned连接、按原data/port/tool/uid核对后stop/start，重新读取相同payload hash与row count。实际探针前后相同、rollback行不存在。它不证明业务job恢复、OS冷缓存、断电、备份恢复、历史迁移或灾备。

最终cleanup核对owner、postmaster.pid目录/端口、/proc PID executable/uid和工具摘要后，只停止本attempt的PG；实际pid_absent=true。数据目录、redacted日志和owner保留，不递归删除、不触碰用户无关服务。

## 结果解释

initial原生测试81pass、0fail/skip，但原overallfalse仅因漏解析带文件行号的70条日志。repair1不重新执行DB，只重解析SHA固定的原始日志；[原始selected测试](<../quality/evidence/batch-round-175/native-initial-selected-tests.log>)、[CSV基准](<../quality/evidence/batch-round-175/native-initial-csv-benchmark.log>)和两版回执保持分离。13项工具复验通过不自动改写原失败。

单组织三时区不是多组织公平性；1x wall/allocation不是CPU时间或p95。baseline recorded不等于optimized/deployed/accepted。当前172/schema137、noTLS/HTTPS/CA、既有权限、pool/PG/worker参数、23formalopen/8draft及Android/真实外部限制均不变。
