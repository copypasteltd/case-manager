# 173：Owned 运维批次验证（当前实际结果）

**五任务源码已完成；initial／repair1 各封存2963 source，统一初检失败已完整保留，受影响 repair1 已通过；不是173部署／整体健康／正式验收报告。** 本次文档更新仅 read 与写三文档，未执行 tests／build／compile／network／SSH／vault，不创建 raw report 或修改封存。封存内旧 source-only 初稿的“未执行／CLI 待确认”是历史截止描述；本页用实际回执分层更新，不抹去首次失败。

## 来源与当前部署

合同见[五任务批计划](<../development/173-batch-code-plan.json#L862-L928>)与[建设闭包](<../development/173-batch-functional-closure.md>)；实际读取最终[bootstrap CLI](<../../app/deploy/bootstrap/local_server.py#L1088-L1149>)及[controller CLI](<../../app/deploy/release/controller.py#L910-L955>)，future fresh HTTP-only 人工 grammar 见[运维手册](<../operations/11-owned-operations173.md>)，未在现目标执行。

[172 最终回执](<evidence/batch-round-172/172-final-verification.json#L858-L926>)确认目标 `r-d941ed5727b0809c57dffe50`／schema137／`local-server-172`，真实操作 `128ef452b2154df5854608b329e819b4`已 committed，无 pending，五 owned 服务 active-enabled。历史 vault-locked 不再是当前阻塞，173无新 activation。

## 不可变 seal 与 fresh／affected-only

| attempt | 封存事实 | source／archive SHA-256 |
| --- | --- | --- |
| [initial](<evidence/batch-round-173/freeze-code-initial.json>)／[源码包](<evidence/batch-round-173/code-wave-initial.zip>) | 2963 source，code_wave_complete=true，封存时 tests_executed=false | source `354ce00a11f01d71ec58dec6e64a49cbcab767cbff73033bdee4898d4864a607`；archive `be928d1857a7bbe897b152f1328741f6a1ec3048ae5dd94ff44f2f6673ce6751` |
| [repair1](<evidence/batch-round-173/freeze-code-repair1.json>)／[源码包](<evidence/batch-round-173/code-wave-repair1.zip>) | 2963 source，集中修复后新封存，不回写 initial | source `7b29509763a30ddd481c3c73968ddddb0f1bc16104cf20f3dd537b4235d302fc`；archive `94835df2c6ccc7fb4d6d434feaf273d9b9d57b182bfbb9ad9f894d59ff983ba3` |

下表“发现”是 unittest 顶层 tests，**含 skips**；不能把106／4 skip写成106个实际通过。initial bootstrap55为52通过、2 errors＋1 failure。所有记录都是本轮实际检查，不从172套用数量。

| 平台／attempt | suite | 发现 | 通过 | error／failure | skip | 证据／性质 |
| --- | --- | ---: | ---: | --- | ---: | --- |
| Windows initial | release | 106 | 102 | 0 | 4 | [统一初检](<evidence/batch-round-173/release-initial.json>)；suite通过，native Linux capability=false |
| Windows initial | bootstrap | 55 | 52 | 2 errors＋1 failure | 0 | 同上；suite及整批 initial passed=false |
| Windows initial | runner／PG-CI contract／state／static asset／component receipt／wave | 12／20／21／10／13／7 | 12／20／21／10／13／7 | 0 | 0 | 同上；各suite exit0；PG-CI contract不是本次实际PG CI运行 |
| Windows repair1 | release | 108 | 104 | 0 | 4 | [受影响复测](<evidence/batch-round-173/release-repair1.json>)；source_unchanged=true |
| Windows repair1 | bootstrap | 55 | 55 | 0 | 0 | 同上；两受影响suite通过，其他suite保留initial结果，不称重跑 |
| Linux initial（原生，uid1000） | release | 106 | 106 | 0 | 0 | [原生初检](<evidence/batch-round-173/native-linux-initial.json>)；临时隔离fixture |
| Linux initial | bootstrap | 55 | 52 | 2 errors＋1 failure | 0 | 同上；整批passed=false，与Windows同三问题 |
| Linux initial | runner／state／wave | 12／21／7 | 12／21／7 | 0 | 0 | 同上；不是其余Windows工具suite的Linux重跑 |
| Linux repair1（原生，uid1000） | release／bootstrap | 108／55 | 108／55 | 0 | 0 | [原生受影响复测](<evidence/batch-round-173/native-linux-repair1.json>)；其余沿用initial，不碰生产服务／DB |

Windows四 skips 全为 BrokerReleaseTests 的真实 symlink 边界：changed configuration／broker pin 拒绝、anchored pending 的 initial switched candidate、preflight 与 live service 字面 binary/config、unrecorded／relative pointer 拒绝。依据[原生边界 fixture](<../../app/deploy/release/test_deployment_boundary.py#L227-L230>)；这些 cases 在原生Linux已实际执行无skip，不以Windows file-pointer double冒充Linux能力。Linux0skip也仅证明该隔离套件，并不证明真实服务 restart、生产unit安装／动态工具链或故障恢复已完成。

## 初失败、集中修复与独立 P2

首次[initial receipt](<evidence/batch-round-173/release-initial.json>)及[公开保留的Linux bootstrap失败日志](<evidence/batch-round-173/native-linux-initial-bootstrap.log#L53-L101>)保持不变；Windows私有日志按receipt中的路径与摘要保留，未作为可公开下载的交付文件。原生Linux初检与Windows为同三项失败。

1. `test_completed_secret_missing_account_parent_unit_or_cluster_drift_refused_without_recreate`的 secret-missing 分支：metadata 的 FileNotFoundError 未归一。repair1将文件缺失／不可读收敛为固定脱密 BootstrapError，不自动重建、不输出底层路径／异常。
2. `test_failed_account_secret_initdb_sql_or_finalize_remains_unknown_with_private_files_intact`的 initdb 分支报error，及 `test_readonly_probe_started_without_complete_can_retry_but_crashed_initdb_cannot`的initdb分支断言fail：fixture fail／crash marker 原先误命中 `initdb --version`只读probe，发生在真实 mutation 的 step_started 前。repair1限定实际 initdb mutation（非 `--version`）才注入；不删除未知副作用拒绝断言。
3. 独立 P2：仅磁盘字节和 dependencies不能证明manager loaded identity。repair1补固定 `NeedDaemonReload`为第九观察字段，仅明确 `no`才允许普通unit的 `selected-manifest`；`yes`／空／异常值保留unknown＋`review-manager-unit-load`，前后变化raced。新增两顶层case使release106→108，并扩展独立CLI closure；不将该P2伪称原bootstrap失败。

## 已执行 cases 的具体边界

| 合同 | 当前源码 cases 与实际覆盖 | 不可外推 |
| --- | --- | --- |
| C173-01／02 | [OwnedResumeTests](<../../app/deploy/bootstrap/test_local_server.py#L885-L1248>)：fresh inspect／begin-plan／resume零写无锁；每账号独立checkpoint；五账号后lib14 probe同pins重审；source／prefix／control／launcher／library漂移；operation／step／hash／confirm和锁内重算；stale hash、complete只核对；secret／initdb／role／finalize started未知不重放；坏链／孤立事件；未知库存；legacy拒绝；nonroot／nonlinux／HTTPS拒绝；new CLI 与旧派发 | doubles与临时目录不是fresh生产主机实际bootstrap；legacy fixture不是实际旧主机inspection |
| C173-03 | [HTTP catalog cases](<../../app/deploy/release/test_http_catalog.py>)与[固定catalog](<../../app/deploy/release/catalog.py#L133-L158>)：四普通服务未来After／Requires含DB；DB无自依赖，其他unit不变；旧package exact-byte检查保留 | 渲染不安装、不重启；当前172并未拥有173 DB依赖模板 |
| C173-04 | [operations173 cases](<../../app/deploy/release/test_operations173.py#L62-L247>)：DB晚ready、unit停止、pending／gate、错误identity／budget／manifest、fragment／drop-in／loaded依赖、NeedDaemonReload no／yes／unknown、unit／config前后race、provider缺失／脱密、总deadline、固定show／SELECT1与loopback内部API | portable!=actual serviceRestart，readiness!=DBunit来源，unknown不升级healthy |
| 独立CLI闭包 | [隔离已打包CLI case](<../../app/deploy/release/test_deployment_closure.py#L105-L182>)：从独立工具目录导入；无provider保持unknown；合成no／yes区分loadedidentity；锁／recover／execute／atomic写／umask均拒绝；前后树一致 | portable CLI和合成observer不是目标systemctl实测 |
| C173-05 | [runner cases](<../../app/scripts/test_optimization_batch173.py>)、[state cases](<../../app/scripts/test_current_state.py>)及上述runner／state／wave真实结果：精确hash绑定、完整发现、future未钉hash不提升 | 不把23 formal open／八draft或34 OPT全部关闭 |

## 当前172 shadow：真实只读，但整体仍unknown

[实际观察回执](<evidence/batch-round-173/173-shadow-current172-readonly.json>)不是portable substitute：真实systemctl九字段、SELECT 1及内部API均观察，DB／API ready；四普通unit无dropin、NeedDaemonReload=no，loadedidentity为selected-manifest；DB unit identity／database_unit_basis仍unknown，因此 diagnosis.state=unknown。before=after、current172files_unchanged=true，既有operation.lock未变；173tools_installed=false、173futureunits_installed=false、services_restarted=false、bootstrap_started=false。外层passed仅代表这份只读观察满足约束，不能作整体healthy／173安装／34项验收。

另[真实 legacy observer 调用超时](<evidence/batch-round-173/173-legacy-observer-invocation-timeout.json>)：upload_client_timeout=true、run_client_timeout=true、stdout不可用、completion_unknown=true。没有begin/apply授权或结果；不计pass，不重放，不把fixture legacy拒绝替代实际legacy观察。

## artifact／final 已完成，173未安装

新包 `r-c04af28c665ade8715417b65`（887 files／schema137）已完成五组件精确复用组装与独立验包；manifest `c04af28c665ade8715417b65dace08b9cdd59400762950c30d7fd7e2ef00a8e8`，archive SHA-256 `efe0158e4d2616758c52c49c4f638459060712dd9e88d5ad4e546200077f2900`。实际编译 commands=[]，五组件 compiled_this_attempt=false；不是173重新编译。

准确依据：[构建回执](<evidence/batch-round-173/server-build-repair1.json>)、[独立验包](<evidence/batch-round-173/173-independent-inspection.json>)与[最终汇总](<evidence/batch-round-173/173-final-verification.json>)。首次独立验包180秒[超时](<evidence/batch-round-173/173-independent-inspection-timeout.json>)保留，原输出不覆盖；扩大预算后在新输出目录通过。

[包差异](<evidence/batch-round-173/173-artifact-difference.json>)核对887项中880项不变，仅catalog/controller、source-inputs及4普通unit改变，137schema完全一致，五组件输出不变。Bootstrap为源码交付，不是新增installedrelease-tool；六发布工具集合不变。当前172target没有安装173tool/unit。Web701／mobile554＋92＋53＋14、runtime77／native164是准确旧输入复用，未在173重跑，不并入fresh计数。

台账173为27partial／7pending；23formalopen，不是34项全完成。

## 明确保留未验收

不改业务API／schema137／旧migration、不改TLS／HTTPS／CA、既有mode／权限／DB参数／当前172unit或工具，不adopt旧169、不对现目标重新bootstrap。systemd249broker off；禁止本地Docker／WSL／VM／emulator。23 formal packages open、八Skills draft、Android JS／新APK deferred；真实freshLinux安装／服务故障restart、cloud／TG／model／公司政策／完整业务旅程与正式验收继续独立开放。保留全部历史freeze／原失败，测试通过不等于production ready。
