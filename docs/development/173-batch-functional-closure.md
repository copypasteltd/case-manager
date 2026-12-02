# 173：Owned 运维完整源码波与当前证据

**当前：C173-01–05 已完成；initial／repair1 各封存2963项源码，先封存再统一检查，原失败保留，repair1 仅重测受影响 release／bootstrap。** 这不是173已部署或34 OPT 全部完成。本文由 source-only 初稿按真实回执更新；文档更新者仅 read／写本组三文档，未执行 tests／build／compile／network／SSH／vault。完整数量与限制见[验证记录](<../quality/173-batch-functional-verification.md>)，exact CLI 与人工示例见[运维手册](<../operations/11-owned-operations173.md>)。

## 当前基线与历史分层

- 当前目标是 `r-d941ed5727b0809c57dffe50`／schema137／`local-server-172`，操作 `128ef452b2154df5854608b329e819b4` 已 committed，无 pending，五 owned 服务 active-enabled。依据[172 最终回执](<../quality/evidence/batch-round-172/172-final-verification.json#L858-L926>)；历史 vault-locked 不再是当前阻塞。
- [173 shadow 只读观察](<../quality/evidence/batch-round-173/173-shadow-current172-readonly.json>)已真实读取当前172的 systemctl／SELECT 1／内部 API，前后 identity 与选定文件不变；DB／API ready，但 DB unit basis 不可证明，整体 `unknown`。未安装173工具／未来 unit，未 restart／bootstrap，不把观察回执外层 passed 当173激活或健康。
- [173 设计](<173-owned-operations-wave-design.md>)及[五任务批计划](<173-batch-code-plan.json#L862-L928>)是原合同；封存中的三文档 source-only 初稿只代表初稿截止时刻，不是当前“未实现／未检查”的结论。initial／repair1 raw source、旧失败、历史冻结均保持原字节。

## 五任务已实现合同

| 任务 | 实现与消费者 | 已实际执行的 case 边界／保留限制 |
| --- | --- | --- |
| C173-01／OPT-26 | [bootstrap](<../../app/deploy/bootstrap/local_server.py>)＋[fixture](<../../app/deploy/bootstrap/test_local_server.py#L885-L958>)：fresh owned receipt／event anchor、原 source policy／toolchain proof；只读失败盘点 | fresh 零写不锁、legacy 拒绝、坏链／孤立事件、source／prefix／control／launcher／library 漂移、未知账号／组／目录／unit／drop-in、已有 release/current 拒绝 |
| C173-02／OPT-26 | 同一 bootstrap 新 CLI，exact operation／step／hash／confirm，锁内重算，只执行一个 checkpoint | 五账号分别 checkpoint；lib14 probe 同 pins 只读重审；secret／initdb／role／finalize 的 started 缺 complete 均未知不可重放；stale hash 拒绝；complete 仅核对 |
| C173-03／OPT-29 | [catalog](<../../app/deploy/release/catalog.py#L133-L158>)＋[HTTP fixture](<../../app/deploy/release/test_http_catalog.py>)／[release fixture](<../../app/deploy/release/test_native_release.py>)：四普通服务未来 DB After／Requires | api／notification／subscription／report-export 精确依赖；DB 无自依赖，其他 worker／broker 不变；旧 package exact-byte preflight 不弱化；不安装当前 unit |
| C173-04／OPT-29 | [controller](<../../app/deploy/release/controller.py#L697-L833>)＋[运维 cases](<../../app/deploy/release/test_operations173.py>)＋[独立 CLI closure](<../../app/deploy/release/test_deployment_closure.py#L105-L182>)：按需 bounded diagnose | DB 晚启动、普通服务停止、pending／maintenance、fragment／drop-in、deadline、unit／config race、provider 缺失／脱密异常；零写无锁；九字段包含 NeedDaemonReload，明确 no 才可识别普通 loaded identity；yes／未知给人工建议，前后变化 raced |
| C173-05／OPT-30／31／34 | [状态工具](<../../app/scripts/current_state.py>)、[状态 fixture](<../../app/scripts/test_current_state.py>)、[批收集器](<../../app/scripts/run_optimization_batch.py>)与[173 fixture](<../../app/scripts/test_optimization_batch173.py>) | 精确 plan／source／receipt 绑定、完整发现非空集合、保留 collector suites，fresh／reuse／skip 分层；未钉 hash 的 future 结果不提升事实 |

新 owned 协议仅未来 fresh HTTP-only，legacy `plan/dry-run/apply`派发仍保留。六个 step 是 `serviceaccounts`、`dedicated-toolprobe`、`private-layout-secrets`、`initdb-configunit`、`dbprovision`、`configfinalize`；serviceaccounts 一次只处理一个账号，其余也不串跑。新 `begin-plan/begin-owned/inspect-failure/resume-plan/exact-step-apply`与 diagnose 的 exact grammar 已按最终源读取，不以旧169 receipt 或后来工具换绑原 operation。命令示例仅见[人工 CLI](<../operations/11-owned-operations173.md>)，本轮未在目标执行。

## 封存、初检与集中 repair1

| 来源 | 当前事实 |
| --- | --- |
| [initial seal](<../quality/evidence/batch-round-173/freeze-code-initial.json>)／[原源码包](<../quality/evidence/batch-round-173/code-wave-initial.zip>) | 2963 source；source SHA-256 `354ce00a11f01d71ec58dec6e64a49cbcab767cbff73033bdee4898d4864a607`；封存时 tests_executed=false |
| [Windows initial](<../quality/evidence/batch-round-173/release-initial.json>)／[Linux initial](<../quality/evidence/batch-round-173/native-linux-initial.json>) | release106（Windows4 skip，Linux0）；bootstrap55 首次3问题（2 errors＋1 failure）；其余 runner／state／wave 等通过，不涂成首次全通过 |
| [repair1 seal](<../quality/evidence/batch-round-173/freeze-code-repair1.json>)／[修复源码包](<../quality/evidence/batch-round-173/code-wave-repair1.zip>) | 2963 source；source SHA-256 `7b29509763a30ddd481c3c73968ddddb0f1bc16104cf20f3dd537b4235d302fc`；保留 initial，不回写旧封存 |
| [Windows repair1](<../quality/evidence/batch-round-173/release-repair1.json>)／[Linux repair1](<../quality/evidence/batch-round-173/native-linux-repair1.json>) | affected-only：release108（Windows4 skip，Linux0），bootstrap55通过；无影响工具 suites 引用 initial，不冒称重跑 |

集中修复包含：缺失 completed artifact 的 metadata FileNotFoundError 改为固定脱密 BootstrapError；initdb fail／crash fixture 原把 `--version`误当真实 mutation，在 step_started 前触发，现限定实际 initdb mutation；另独立 P2 发现 NeedDaemonReload 原未观察，补固定九字段及 no／yes／未知／前后 race 和独立 CLI cases。Windows与Linux均保留初检失败，repair1不是首次一遍成功。portable／临时隔离 Linux fixture 不等于真实服务故障 restart；当前 shadow 也没有触发 restart。

## artifact／final 截止与保留

新包 `r-c04af28c665ade8715417b65`（887 files／schema137）已完成五组件精确复用组装与独立验包；manifest `c04af28c665ade8715417b65dace08b9cdd59400762950c30d7fd7e2ef00a8e8`，archive SHA-256 `efe0158e4d2616758c52c49c4f638459060712dd9e88d5ad4e546200077f2900`。实际编译 commands=[]，五组件 compiled_this_attempt=false；不是173重新编译。 [构建](<../quality/evidence/batch-round-173/server-build-repair1.json>)／[验包](<../quality/evidence/batch-round-173/173-independent-inspection.json>)／[最终回执](<../quality/evidence/batch-round-173/173-final-verification.json>)。独立验包首次180秒超时保留，后以新目录扩大预算通过。[差异](<../quality/evidence/batch-round-173/173-artifact-difference.json>)为880项不变＋7项工具/元数据/未来unit变化，无业务API／schema变化。完整工具源码或 future unit render 不等于目标173 enabled；当前仍172，27partial／7pending、23formalopen。

[真实 legacy observer 调用超时](<../quality/evidence/batch-round-173/173-legacy-observer-invocation-timeout.json>)无结果、完成未知，不计 pass、不重放；legacy fixture 通过与真实 legacy 主机观察分开。

不改业务 API／schema137 或既有 migrations，不改 TLS／HTTPS／CA、既有路径 mode／权限、当前 unit／工具／配置／PG pool；不重跑真实169 bootstrap、不 adopt legacy，不替换当前172。systemd249 broker off；禁止本地 Docker／WSL／VM／emulator。23 formal packages open、八 Skills draft，Android JS／新 APK deferred；公司政策、完整业务旅程、cloud／TG／model与正式验收继续开放，不称34 OPT 全部 done。
