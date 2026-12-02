# 178：准确技术验证与当前目标投影（已执行）

[最终汇总](<evidence/batch-round-178/178-final-verification.json>)passed=true，deployed_this_increment=false、application_optimized_this_increment=false。当前177应用与配置保留，测试网络/数据库均为新的隔离合成环境，原177部署回执未重写、未再执行激活。

## 封存、统一检查与修复

| 来源 | 实际结果 |
| --- | --- |
| [initial seal](<evidence/batch-round-178/freeze-code-initial.json>) | 3011源码；native执行源06aba3d54779bb65ac61a0d1e6010cba91804efa0002e89fdbe7a8350aa47ba1 |
| [initial工具](<evidence/batch-round-178/release-initial.json>) | release108发现/104pass/4Linux-only skip；bootstrap55、manifest25、future20、history17、175collector13、176collector29、assembly12、owneddeploy11、observer10、PGCI20、state29、static10、components13、wave7通过；新validation178纯用例12中2failure |
| [初失败](<evidence/batch-round-178/178-initial-findings.json>) | Windows Path字符串使用反斜线，2个fixture却硬编码POSIX斜线；native runner行为正确，失败仍保留 |
| [repair1 seal](<evidence/batch-round-178/freeze-code-repair1.json>)／[定向复验](<evidence/batch-round-178/release-repair1.json>) | 只改test_validation178.py的2个路径期望为str(Path(...))；12条通过，其余15组工具未重跑 |
| [原生HTTP/pool执行](<evidence/batch-round-178/native-initial.json>)／[原日志](<evidence/batch-round-178/native-initial-selected-tests.log>) | 16条通过0fail/skip；14测量（4stream+1DB隔离+9pool），准确initial source/tool/hash，owned cluster stopped，未因fixture修复重跑 |
| [原生Python契约](<evidence/batch-round-178/native-toolcontracts-repair1.json>) | 修复后的runner12+state29=41条通过0fail/error/skip；仅纯工具用例，不重复HTTP/PG场景 |

## 实际场景

真实173115-byte CSV由180条普通合成成本API及正常worker生成。首65536-byte经真实socket Write/Flush、客户端读到后提交source/session撤权，跨原2秒校验窗口等待2101ms，两者都在准确前缀后unexpected EOF，完整Content-Length保留，partial/full SHA不相等。正向full SHA一致，取消context可观察并释放handler gate，独立新请求可成功。此用例不证明失权瞬间没有缓冲字节。

两个真实独立DB/pool/Service同export UUID、不同CSV准确读取，warm cache无跨池混用，返回buffer无可写共享，wrong owner拒绝。合法job及snapshot触发器均启用，org_id_collision=false：不是full-key碰撞或多组织公平性证明。

默认pool10/1、statement/idle15s在所有10连接实际读回。饱和100/200ms等待约101.45/200.49ms超时，acquire error且SQL count0；显式取消约101.64ms；释放后一条约151.46ms成功；SQL/行锁取消约101.88ms，事务固定字节commit与rollback absent、无取消副作用和全部连接恢复。人工压力与客户端观察不等于生产sizing、CPU、p95或服务端内部等待归因。

PG18.6/max80/shared128MB/三项durability on不改。正常11-byte探针stop/start前后相同、rollback行不存在，所属PG已停止且目录保留；仅probe，不是业务恢复/断电/灾备。当前177未使用本轮测试连接/数据。

## 当前目标与编号纠正

当前target六身份字段与deployed/verified必须来自同一明确pin的177实际回执，artifact/observer分别有freeze links；渲染页先列当前177、再列原169历史baseline。纯用例覆盖每个身份near-miss、plan/future/未pin、错误deployed/verified与source link缺失拒绝。

原170OPT24是生命周期屏障/释放导航、OPT26是owned阶段续接、OPT27是组件DAG/build-once，旧177某些scope误归。本轮只修当前投影：恢复原OPT24/25/26code/test来源及范围，177组件reuse归OPT27，发布plan不当组件DAG实现。旧177回执/旧计划/源码ZIP/所有历史失败与原170backlog均不改。详见[最终回执纠正清单](<evidence/batch-round-178/178-final-verification.json>)。

## 仍开放

生产业务/四端/runtime/Skills/migration输入字节未改，新backend仅测试2文件；不构建新server/client包，不再部署。32partial/2pending(OPT13/28)、23formalopen/8draft；无PGpoolworker调大、无TLS/HTTPS/CA/既有权限变更、无Docker/WSL/VM/emulator。CF域名、Android新JS/APK、真实公司/云/模型/TG/平台及业务验收保持明确开放。
