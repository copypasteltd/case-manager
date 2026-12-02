# 176：有界性能优化的运行边界

本轮实现及原生验证已完成，当前目标仍172/schema137，**未安装176或未来173unit**。准确性能对比见[实际比较](<../quality/evidence/batch-round-176/176-measurement-comparison-final-covered.json>)。构建与目标安装是独立层，不以此文档宣已启用。

## 不增加生产参数

PG最大连接80、shared_buffers128MB、pool10/1、statement/idle-tx15s保持；fsync/full_page_writes/synchronous_commit均on。不增加worker、lease或timeout压掉失败。noTLS/HTTPS/CA、既有mode/ACL不改；noDocker/WSL/VM/emulator。

## 文件页

非空页原list+一次当前页集合投影共2次客户端SQL，空页只有原list。bool只显示能力，不授予mutation权限。两statement间若行版本/scope/head/metadata改变，整页拒绝重查；缺失/重复/不完整结果或SQL错误同样拒绝。比旧逐条查询的DB错误降false更保守，不宣并发观察时刻完全相同。无跨请求授权cache，下一请求重查policy/hold/projectstate。

## CSV字节cache

- 每Service实例私有，resident按slice容量计最多64MiB、单条16MiB、最多8条；最多2个16MiB生成reservation、16个waiter、等待2秒；TTL5分钟仅回收资源。cache本身resident+flight reservation<=96MiB，**不含**请求decoded snapshots、响应copy、Go allocator/RSS；不是整进程内存承诺。
- 生成在mutex外，所有错误释放reservation；同内容singleflight只合并字节工作，等待者各自授权。预算满返回bounded busy，不走无界fallback。取消、过期、token mismatch不发布bytes。
- 缓存不保存会话或权限；每chunk/full仍执行owner、current session/user/org、report/source、DBexpiry、完整raw hash/JSON decode/protocol/scope。copy后再次检查session/export时效，之后commit；public调用拿独立slice，最多512KiB range或独立fullcopy，不暴露resident别名。
- Full每2秒重新s.actor并Validate初始私有token，仍保全部current guard/rawdecode，仅省render。token变更或撤权中止，保原Content-Length使客户端拒收不完整传输。
- 内存驱逐不等于业务撤权；撤权依赖每请求guard。重启只丢cache、不改持久导出或业务历史。

已执行pure资源/alias/concurrency/cancel/expiry与真实HTTP/PGwarm后授权/完整性拒绝。实际慢速HTTP中途撤销未单独录制，两真实DB碰撞ID未执行；private Service架构审读不能冒这些场景通过。

## 调度

首query投影org/control，保每条DBclock和两个固定window、每job独立Begin/Enqueue/Commit。control观察提前，旧revision/control/fence在worker仍skip，后续调度发现新control。有限singleton三时区进展不代表多组织或持续新到达公平性。正常rollback/dedup/stale-control与五种合法状态变化用例已执行。

## 原生验证与安装

所有测量使用新随机loopback端口、data/owner/凭据、准确tool/source摘要与offlineGo，结束只停止身份核对后的所属PID。11-byte提交/回滚正常stop/start只证明探针，不是业务恢复、冷缓存、断电或灾备。

Initial原生失败保留，fixture-only repair后只重测导出guard用例；所有生产/测量代码字节相同，性能记录不重跑。最终服务包需准确manifest/archive摘要和独立native验包后交付，目标172安装仍须另核对当前release/config/unit、可逆步骤及权限，禁止自动套未来unit。23formalopen/8draft及Android/外部验收边界不变。
