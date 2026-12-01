# 173候选完整波：Owned故障盘点、人工单步续接与普通服务诊断（设计，未实现）

本设计承接[170优化积压](<170-optimization-backlog.json>)的OPT26／29及[前次候选设计B1–B3](<172-next-optimization-wave-design.md>)；172源码正在准确构建收口，本页不改其源码、计划、用例或封存。这里只读源码设计，不是已执行或已部署。

## 四任务与独占源码

| 任务 | 最小建设 | 源码／消费者 | 必须随批写齐的fixtures |
| --- | --- | --- | --- |
| C173-01 | 新owned操作phase与只读inspect-failure；准确source policy、工具proof和receipt锚定事件链 | Bootstrap owner独占[local_server.py](<../../app/deploy/bootstrap/local_server.py>)及[test_local_server.py](<../../app/deploy/bootstrap/test_local_server.py>) | fresh零写，legacy拒绝adopt，坏链／孤立事件／source-tool-prefix漂移／未知账号目录unit-dropin／已有release-current |
| C173-02 | 只读resume-plan与人工exact-step-apply，一次只做一个确定步骤 | 同一Bootstrap owner与原CLI、exclusive write／ownedlock消费者 | 五账号后libpq14失败、secret/initdb/role开始未完成的未知副作用、重复complete仅核对不重做，HTTP不TLS／CA |
| C173-03 | 未来package四普通服务显式DB依赖，不安装当前unit | Release owner独占[catalog.py](<../../app/deploy/release/catalog.py>)、[controller.py](<../../app/deploy/release/controller.py>)及原releasefixtures | api/notification/subscription/report-export准确After/Requires，其他unit原样，旧package精确字节preflight仍保留，不偷自动安装修复 |
| C173-04 | bounded按需只读diagnose＋人工exact步骤说明，不偷偷restart | 同一Release owner／controller CLI与installed工具闭包fixtures | DB晚启动、受影响unit停止、pending-maintenance、identity／dropin不符、前后identity变化、总deadline；无锁文件等写副作用、无env/secret输出 |

## 最小协议，不重写Bootstrap

- 新操作可记录owned-resume-v1／operation_id／source_policy_sha／toolchain_proof_sha／event_head-count／failed_step-next_step。只复用原canonical、O_EXCL、fsync与ownedlock，固定step_started／complete／failed事件，不构造通用DSL。
- source policy固定当前sourcehash、OWNER、transport、PGprefix、字面ports与ownedtargets；工具proof固定binary/version、pg_trgm.control与选定launcher及专用账号probe。漂移即拒绝，不能换绑后来新工具来规避旧断点。
- inspect-failure只读，旧169receipt永远legacy-unproven，不能自动adopt／upgrade／reset或对真实169重新bootstrap。未来新owned操作才能做准确单步。
- resume-plan锁外重验receipt/journal/inventory，返回唯一step的pre/post与planhash；exact-step-apply锁内重算并且要求同一operation/step/hash/confirm，完成后立即返回不串跑。
- 已started无可信complete就是未知副作用；不能因文件看起来存在就假定已完成，也不重复initdb、secret或CREATE ROLE。complete步骤仅核对，重复调用无再次创建。

## 普通服务与诊断

只显式依赖copypaste-db.service的api／notification／subscription／report-export，DB不依赖自己，broker和其他worker不顺带改变。未来package可产生对应After与Requires字节，现有单位与stagedpackage不符时沿原preflight拒绝；安装切换须独立明确、准确执行和验证，不在build时改线上。

诊断默认writes:false，核对准确committed release/config/pointer/pending/gate、selectedunit fragment/dropins、DB unit/ready及内部APIready。不能套用会创建锁文件的全局locked路径；采用前后identity复核并报告race。只给人工步骤，有pending交回原recover；不reboot、不扫描全机journal、不重启无关服务、不增加monitor/timer/exporter/alert或公开health。若后续增加repair apply，需另有exact plan＋confirm，不藏在diagnose。

## 不变的目标与验证顺序

不新增／改写业务SQLmigration，拟保持137但实际代码产生后仍须核对；不改TLS／HTTPS／CA或既有路径mode，不要求systemd升级、不在249启broker，不动PG14／80／443及无关服务，不启动本地Docker／WSL／VM／emulator。

四任务完整source／CLI消费者／fixture／工具齐后统一seal，再统一检查；初次失败收齐集中修复，仅重跑受影响输入。实际Linux、服务变更、真实工具linkage和formal23验收分层，不凭Windowsdouble或metadata证明。每个人工执行轮仅单步，按需诊断有界退出；超时保现场，不自动继续。
