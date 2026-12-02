# 178：剩余技术验证与当前投影准确性（已验证，目标未变）

本轮[最终回执](<../quality/evidence/batch-round-178/178-final-verification.json>)固定的是**测试、默认pool测量及当前证据投影**，不是新应用优化或部署。当前仍运行[177准确目标](<../quality/evidence/batch-round-177/177-final-verification.json>)：r-cd0058a1f2acbd84cfb6e0ca / local-server-177 / 888文件 / schema137。生产源、API、schema、四端、runtime/Skills均未改，没有新server包、没有连接生产库或再次发布。

按[四任务声明](<178-batch-code-plan.json>)先完整盘点34OPT/23GAP/TODO，完成两组Go用例、原生执行器及当前目标引用契约后封存initial/repair1各3011份源码，再统一检查。原生16条测试通过、0fail/skip，14条真实测量；Windows首轮纯fixture有2处路径拼写失败，集中修复仅改test_validation178.py，12条定向复验通过。原生场景未重跑，execution源initial与最终工具契约源repair1分别保留。

## C178-01：真实HTTP下载中途失权与双DB隔离

[新用例](<../../app/backend/internal/httpapi/optimization178_export_stream_test.go>)通过普通loopback HTTP API创建180条200个CJK字符标题的合法成本，按正常worker/fence/快照触发器生成**173115字节**CSV；没有禁用约束或伪造大snapshot。

真实HTTP client/server包裹未改的生产handler。测试wrapper首64KiB实际Write+Flush，客户端读到准确65536字节后，分别提交来源权限撤销和普通logout，等待2101ms跨原2秒周期，再释放写入。两种失权均只有准确前缀、返回unexpected EOF，保留完整Content-Length，partial SHA不等于full SHA；不会把残缺文件当成功。原周期不是瞬时撤权，不能据此声称失权后零缓冲字节。

正向下载173115字节与full SHA吻合；context取消返回context_cancelled，handler门释放，之后独立明确的新合法请求成功，不是自动重放。4条stream记录均准确来源绑定。

另建两个真实独立数据库/连接池/private Service，使用同export UUID、不同内容；pending export与job通过合法Enqueue/INSERT guard，再由正常worker生成。warm读取无混用、调用方修改返回slice不影响任何cache、wrong owner仍拒绝。**org_id_collision=false**，所以只证明同export ID跨库隔离，不冒完整cache token碰撞或跨tenant验收。

## C178-02：默认pool等待、取消与事务边界

[默认pool用例](<../../app/backend/internal/platform/optimization178_pool_test.go>)使用新owned probe数据库和非提升app角色。所有10条连接实际读回pool10/1、statement/idle15000ms、PG18.6及durability on；不改变默认或生产参数。

9条记录/8种scenario：baseline；饱和100/200ms等待分别约101.45/200.49ms超时，无SQL开始；显式取消约101.64ms；释放一连接后约151.46ms成功；SQL取消与锁等待取消约101.88ms；固定字节事务提交可见、取消/rollback行不存在；锁等待取消无副作用，解锁后的独立明确命令只写一次。每场景连接池均恢复，最大10连接。

请求级pool_acquire/sql_client/transaction_client计数区分等待与SQL/事务；人工100ms等待不是生产容量、CPU/p95或服务端锁归因。此数据不支持调整生产pool/PG大小。独立正常重启11-byte提交/回滚探针吻合、所属PG已停止；不是业务恢复、断电或灾备。

## C178-03／04：准确执行与当前证据

[执行器](<../../app/scripts/validation178.py>)只选两包的178三项顶层测试，严格绑定文件/test/package/marker/kind，原始日志哈希保留、两包必须非空、skip不当pass。工具/源码前后无漂移，new owner/PID/端口、clean env/offline Go、新凭据和exact UID/exe/cmdline清理均有契约。修复后[原生Python契约41条](<../quality/evidence/batch-round-178/native-toolcontracts-repair1.json>)通过0skip；HTTP/PG测量没有因此重跑。

[当前投影验证器](<../../app/scripts/current_state.py>)从178起要求current target六字段及deployed/verified来自同一immutable实际回执，artifact/observer分别链接准确freeze；错值、未pin、plan/future引用或未部署/未核验均拒绝。生成页明确单列当前177身份，原169baseline只作历史，不能覆盖当前状态。

## 只纠正当前语义，不改历史

[原170编号](<170-optimization-backlog.json>)未改，旧177回执与旧计划保留。当前投影撤下177中误放在OPT24的兼容发布、误放在OPT26的组件复用、误放在OPT27的发布plan；恢复OPT24的172已知生命周期导航、OPT26的173 future ownedresume（未安装）边界。177实际五组件reuse事实归回OPT27；OPT25的当前PG健康事实不再冒作动态库闭包新实现。纠正记录与所有旧来源一起保留，未给任何新完成/正式验收信用。

32partial/2pending（OPT13无调参收益、OPT28未知CF域名）、23formalopen/8draft不变。noTLS/HTTPS/CA、noexistingmodechange、noDocker/WSL/VM/emulator；Android新JS/APK及真实公司/云/模型/TG/平台/业务签署保持开放。
