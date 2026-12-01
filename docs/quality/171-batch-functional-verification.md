# 171首批功能验证记录与实际部署（partial）

> **当前171已完成首批限定源码验证、构建与HTTP部署；准确当前结果见本页末尾最终主集成收口及最终回执。下列草稿时点文字保留历史，不代表当前仍未部署。** 23正式包仍open，34项优化并非全部完成。

> **不是全批通过或171部署回执。** 本稿依据已封存source、已完成的initial／repair1回执及已知repair2修复范围，区分fresh／reused／pending。repair2各消费者和新包结果须收齐terminal receipt后再补准确计数；单步通知不作整阶段成功。文档编写仅本地只读检查与限定Markdown草稿写入，未运行tests／build／format／网络／SSH／vault。

## 1. 依据与验收边界

- 方案与逐项映射：[170积压](<../development/170-optimization-backlog.json>)、[171代码计划](<../development/171-batch-code-plan.json>)及[逐编号审查](<../development/171-audit/README.md>)。本轮10个限定源码任务覆盖全部34OPT／23有效GAP的盘点与处置；盘点不等于全部优化实现，C171-08／09等仅完成限定子范围。
- 功能与partial说明：[171源码闭环](<../development/171-batch-functional-closure.md>)；源码使用入口／默认值：[运行使用草稿](<../operations/09-optimization-runtime171.md>)。[17项限定实现范围回执](<evidence/batch-round-171/171-implementation-scope.json>)是reviewed-source-implementation-scope-not-test-result，绑定repair2的2924source；不能提升test_passed／deployed／formal_optimization_complete。
- 当前线上仍是169：r-f1bca0c9715d9930cd4953d6／schema137。当前169真实部署事实保留其原始[HTTP部署回执](<evidence/batch-round-169/169-http-deployment.json>)，不当作171重新执行或启用。
- 不改schema137、旧迁移、九个freeze、APK164业务163／schema129；23正式包open、8源Skills draft。全四端目标保留，Android JS／新APK仍延期，真实provider／平台／模型／公司制度／业务旅程正式验收不由本地用例代替。

## 2. 三次源码封存，摘要类型不混用

每波都先完成全量应用／消费者／fixture／工具修改并封存，再运行其统一检查。原失败和原source不被覆盖；repair仅重跑受影响消费者，未受影响结果须以确切来源标reused。

| 波 | source files | source_sha256 | 原始封存／归档 |
| --- | --- | --- | --- |
| initial | 2924 | 34eaede1225ff587064826493ab8c57ec67fab21feee2b77719eea5387e7dda8 | [freeze initial](<evidence/batch-round-171/freeze-code-initial.json>)、[code wave initial](<evidence/batch-round-171/code-wave-initial.zip>) |
| repair1 | 2924 | 5a48f96ccba1c22b9ee790d58b877617ed0d5e327d7f2c410d7560681b322f17 | [freeze repair1](<evidence/batch-round-171/freeze-code-repair1.json>)、[code wave repair1](<evidence/batch-round-171/code-wave-repair1.zip>) |
| repair2 | 2924 | 8e3fca3a883bbacc586ddcf244f6dec61c5a9ce22972c40e936abce0e43f82a7 | [freeze repair2](<evidence/batch-round-171/freeze-code-repair2.json>)、[code wave repair2](<evidence/batch-round-171/code-wave-repair2.zip>) |

对应ZIP的archive SHA-256分别为318e3b3a74e9664ce5e6d6c6c997ee108d51b8b82977cd4b35d3b8dafe51d083、8aa4eea09f3ffc458ae137bdf8c6e470ef337bae1c39a74d65f0f12a39cb983b、bde8b8c81c5473a1d5c6960716d9f94a038ccb4eb1cd0de78646fbb3797663ce。它们不是source_sha256，也不是release manifest摘要。封存记录的tests_executed=false只说明**封存动作本身**未执行测试，不能覆盖随后阶段回执。

阶段回执保留source_unchanged、freeze摘要、collector摘要、private log摘要与terminal exit，后续集成须核对各自边界；不得把输出路径、总pass数或计划中的tests_started字段代替执行证据。

## 3. 初始调用失败：pretest，不计业务结果

[collector invocation失败](<evidence/batch-round-171/initial-invocation-failure.json>)记录clients／release／native／runtime四phase初次使用Python -I时，script目录未进入sys.path，本地development_wave import失败。tests_executed=false、application_sources_changed=false，测试／cluster未开始。后来用普通本地import方式调用同sealed collector是执行入口纠正，不伪称初次成功、不改原失败，也不把pretest报错当业务断言失败。

## 4. Initial统一检查：有通过，也有明确失败

| 阶段 | 已收terminal事实 | 保留限制与失败来源 |
| --- | --- | --- |
| clients | Web tests、旧mobile tests、mobile initialization、Web build退出0 | [clients initial](<evidence/batch-round-171/clients-initial.json>)整阶段passed=false；typecheck退出2，新home imports失败，小程序微信／抖音build失败。旧移动用例通过不能覆盖新home未运行 |
| runtime | runtime tests退出0；已收记录77pass | [runtime initial](<evidence/batch-round-171/runtime-initial.json>)；没有真实模型／provider／Linux broker调用 |
| release | bootstrap38、optimization collector5、static assets10、components10、wave tool6有各自通过 | [release initial](<evidence/batch-round-171/release-initial.json>)整阶段failed；release发现94／4skip但有importlib问题，PG／CI20与current-state19有失败；跳过不当pass |
| native | PG init／start／app role及最终stop成功 | [native initial](<evidence/batch-round-171/native-initial.json>)中的Go检查835.39秒无输出、exit1、test_results为空；约14分钟仅终止owned child，cleanup=true。**没有业务pass，不宣称全Go失败根因已定位或没有发现测试** |

已知初始问题分别是移动home相对import路径、release的component_receipts经importlib载入路径、CI cleanup fixture缺release key及current-state投影CRLF marker比较。只在收齐本轮失败后集中修复；原报错、原日志hash与source封存保留。

## 5. Repair1受影响复验

### 5.1 客户端与release工具

[clients repair1](<evidence/batch-round-171/clients-repair1.json>)记录typecheck、Web tests、Web／微信／抖音build全部退出0，但home测试53项中51pass、2fail，整阶段仍passed=false。两个失败均为实际deadline到达、后台timer未运行时expiry被classified成cancelled；不得把其余51通过改写为53全通过。

[release repair1](<evidence/batch-round-171/release-repair1.json>)记录：

| 组 | 已收结果 | 解释 |
| --- | --- | --- |
| release | discovered94，90pass／4skip，exit0 | Windows portable结果；4个Linux跳过不是Linux通过，native_linux_capability_proven=false |
| PG／CI contract | 20，exit0、0skip | 显式目的地／发现／toolchain契约，不是完整native CI运行 |
| current-state | 19，exit0、0skip | 离线投影／哈希／marker契约，不运行生产网络或自动更新台账 |
| static assets | 10，exit0、0skip | 确定性gzip／预算／私有输出拒绝的artifact契约，不证明wire加速 |
| component receipts | 13，exit0、0skip | source／tools／locks／actual installed runtime dependencies绑定与reuse拒绝边界，不是实际171包已构建 |

初始通过且输入未受影响的bootstrap／runtime／旧移动等按原回执reused；不编造repair1又完整重跑。各phase选择与本轮原collector来源保留，不把受影响复验称作完整全仓regression。

### 5.2 真实native PG业务与观测

[native repair1](<evidence/batch-round-171/native-repair1.json>)确实启动隔离native PG，并记录以下来源分层：

- 四kind生命周期／authority：incurred、cash、forecast、amortization各自创建、过滤列表、状态与准确CSV；非法kind、owner隔离、MFA／cursor／source撤权与固定历史等有terminal pass。
- 旧FinancialReportsAndExports与AgentProjectTemplateInitialization有terminal pass；保留准确原批准session／device、手工commit、自有AI audit与旧无files兼容边界。
- DatabaseObservationPostgreSQL的opt-in真实PG callback与pool／SQL／transaction观测通过，默认off／bounded sampling／固定内存／pool设置等对应单元记录通过；测试显式打开观察不意味着生产已打开。
- HTTP template／status／redaction有通过，但UnmatchedCORSAndPreflight fixture缺完整Projects服务导致nil pointer panic；本阶段未达到HTTP观察整套通过。
- ConsumerLag纯只读／disabled／unknown／range边界有通过；真实PG fixture因同参数uuid／text推导冲突（SQLSTATE42P08）失败，不能当真实consumer lag已通过。
- PG最终stop成功，native_cleanup.started=true／stopped=true／production_database_used=false。整个native阶段passed=false，不用已通过业务子组掩盖两处fixture失败。

业务断言、fixture初始化与collector执行故障区分记录；“fixture已修”仍不是“复验通过”。

## 6. Linux隔离repair1实证与原失败

以下是既有完成回执的引用；本稿没有再SSH或重跑，未使用本地Docker／WSL／VM／emulator。

1. [首次Linux source projection失败](<evidence/batch-round-171/linux-tools-initial-projection-repair1.json>)保留退出1。初始投影漏带既有[platform main消费者](<../../app/backend/cmd/platform/main.go>)，不是源代码未实现；补齐同一repair1source的遗漏消费者后重跑，code_changed=false。原失败不删除。
2. [Linux release重跑](<evidence/batch-round-171/linux-release-repair1.json>)绑定repair1ZIP摘要8aa4eea09f3ffc458ae137bdf8c6e470ef337bae1c39a74d65f0f12a39cb983b：94 discovered、94pass、无skip、all_discovered_passed=true；source projection同时已收bootstrap38pass。记录production_services_touched=false、production_database_used=false、kernel_broker_execution_tested=false。
3. [隔离PG首次probe失败](<evidence/batch-round-171/linux-pgci-first-probe-repair1.json>)的AssertionError／退出1保留；不以最终成功吞掉探针失败或臆测没有副作用。
4. [Linux隔离PG18目的地实证](<evidence/batch-round-171/linux-pgci-repair1.json>)记录实际native PG18 psql执行，127.0.0.1随机端口58765／postgres数据库／postgres身份均核对，explicit libpq fields且URI／密码不在argv，toolchain opt-in；cluster cleanup.started／stopped=true。生产DB与原服务未动。

**不能外推：** Linux边界fixture通过不等价kernel broker／systemd cgroup隔离；隔离PG连接／cleanup不等价完整npm／Go／clients／build的full CI，回执full_ci_or_model_executed=false；toolchain hash／mode与linkage_observed=false不能冒称实际加载全动态库闭包或服务用户执行。release94本身不是171新包部署。

## 7. Repair2：修复范围封存，最终计数由准确回执补入

[repair2源码](<evidence/batch-round-171/freeze-code-repair2.json>)只集中修改：

1. 移动inventory实际时钟已到时保留expired终态，不让Scope close回调覆盖成cancelled；
2. HTTP observation fixture补齐完整Projects服务依赖；
3. ConsumerLag PG fixture对相同uuid参数显式cast，排除uuid／text参数推导冲突。

受影响复验为clients typecheck／home／微信与抖音build，以及native HTTPObservation／ConsumerLag／Database相关组；新产物构建也在独立收集。主集成人员已通知部分单步完成，但**本草稿不据通知先填完整phase passed或发布身份**。最终整合时填：

| 待集成结果 | 本稿处置 | 必须补入的实际证据 |
| --- | --- | --- |
| repair2客户端 | 待收齐准确phase回执；保留repair1的51／53失败历史 | exact source／freeze／collector／private log hashes、各step terminal exit与home准确计数、两小程序build结果 |
| repair2 native观察 | 待收terminal结果；不以过去Database或四kind通过替代新HTTP／lag fixture重跑 | 精确选择器、package／test ID／pass-fail-skip、实际PG连接边界、owned cleanup |
| 171fresh build／inspection | pending，不填release ID、manifest、files或大小 | 同sealedsource build来源、五组件fresh/reused、actualdeps／gzip manifest、独立inspect结果 |
| 显式组件assembly reuse | 未有本稿可采用的真实组装回执，工具契约已验证范围单列 | 独立pin旧receipt、五组件key与输出bytes复核、当前整体source及最终包identity |
| 171目标配置／启用 | **未部署；169仍为current** | 用户批准与准确release／configuration／operation／状态／服务核对；不借用169回执 |

后续若仅补证据或文档，不重写initial／repair1／repair2封存，不以当前source更名早期结果。build成功也必须继续保持deployed与formal acceptance独立。

## 8. 各源码任务的验证覆盖及partial限制

| 类别 | 本轮要核对的契约 | 尚不能证明的范围 |
| --- | --- | --- |
| task链接 | 四任务组准确project/task、恶意／缺失标识拒绝、旧mobile详情不变 | 人工四端端到端业务正式验收 |
| 财务intent | pending防关闭、unknown保持原source/key、离页非回滚、session变化不继承、准确回执再续修订 | 持久跨tab恢复、所有财务命令已统一、实际公司账务验收 |
| mobile home／inventory | 29–31秒初载／分页、late response不回填、expiry／cancel区别、共同/me和四读区权限隔离 | 新APK／Android JS／真实小程序平台发布或人工视效 |
| report四kind | 创建／历史／过滤／job／CSV／owner／MFA／scope／snapshot不变 | 完整公司财务政策采纳、优化CSV性能 |
| API deadline | header及body都限时、shared refresh lifetime、GET取消区别、写不自动重放 | 服务端必定撤销、全链路网络性能SLO |
| HTTP／DB观察 | redaction／status／接口能力保留、fixed sampling denominators／histogram／incomplete／pool默认不变 | 纯SQL与lock分解、业务p95、生产exporter／持续观测启用 |
| consumer lag | 各consumer processed identity、event范围、只读、unknown／disabled／degraded、job linkage | 自动接入所有worker、end-to-end heartbeat／告警／修复 |
| PG／CI工具 | 六release工具闭包、显式host／port／db／user、安全env、discovered ID与skip分层 | 完整full CI、toolchain实际加载闭包、kernel broker／systemd255验收 |
| gzip／组件 | 确定性sidecar／预算、source／locks／tool／flags／profile／actual runtime dependency bytes绑定、显式全匹配reuse | 性能收益、任意混合组件DAG、tests／信任背书／部署 |
| current-state | immutable refs／exact hash、五层状态、fresh-reused-deferred、受控projection／CRLF | 自动提升计划为实现、通过count直接关闭GAP、当前生产持续健康 |

## 9. 观测、配置与正式验收不混为一层

[目标只读基线](<evidence/batch-round-171/target-readonly-baseline.json>)是bounded低流量快照：4idle业务连接＋1观察连接、jobs空、deadlocks／temp为0；明确no_load_test=true、no_configuration_changes=true、no_business_writes=true。不能计算业务p95／容量、推导扩大pool／PG、把累计rollback当业务失败率，或按published_at判断所有consumer积压。

保留pool max10／min1、statement／idle transaction各15秒、PG80／shared_buffers128MB；DB extra observations默认off。源码存在这些配置并不代表169线上启用。OPT-09／10／11／13的查询／CSV／调度／PG tuning仍需隔离合成数据与control／rollback实验；未实现后续能力与缺公司资料分别列partial／pending／awaiting input，不笼统写“只待验收”。

不更改TLS／HTTPS／CA、既有路径权限、旧PG14、80／443或原服务，不重bootstrap既有DB；systemd249 broker继续disabled，cloud／TG／model未配置保持未启用。23正式GAP维持open，5excluded保持原范围而非pass；formal_acceptance=false、production_ready=false仍有效。

## 10. 主集成人员最后补录清单

- 收齐仍相关的client／native／build terminal回执，不以running、无输出或单步成功作全批结论；停止并记录不再相关的自有作业。
- 按来源填fresh／reused／deferred与准确source／archive／manifest／operation identity，保留所有首次失败与部分执行。
- 若最终构建／受控发布获准且确实完成，另补准确artifact及部署回执；未完成则保持169 current，不提前改deployed层。
- 更新最终counts时只改本稿明确结果区，不重写raw／旧receipt、不把future unpinned转通过；[current-state台账](<../delivery/current-state.json>)与[投影页](<../delivery/06-optimization-progress-171.md>)由主集成人员按独立证据维护，本次文档分工不修改它们。


## 最终主集成收口（覆盖上文草稿时点，不重写历史失败）

本页前述draft/pending叙述保留当时边界；当前以[最终准确回执](<../quality/evidence/batch-round-171/171-final-verification.json>)及[分层台账](<../delivery/06-optimization-progress-171.md>)为准。repair3只补既有theme-init.js公开根文件白名单／负例，并增加隔离PGfixture准备预算；此前包被拒绝和fixturetimeout均保留，不把修复前检查抹成通过。最新类型、Web／微信／抖音构建和各受影响用例通过；fresh与reuse包均核验，r-c1d3e58479d3c1880690524a／schema137／887文件已部署，配置local-server-171。

- 最新Web602、移动554＋home53＋initialization14、runtime77；原生164latestpass，fresh/reused来源分开，不是完整全仓重跑。
- 实际Linux94release/38bootstrap及隔离PG18随机port/cleanup单列；四项portableLinuxskip不充当Linuxpass。
- fresh3Go/Web/runtime五组件全构建；显式旧componentreceipt pin组装commands=[]、所有compiled=false，manifest/archive逐字节一致。静态文本1766909→gzip526084bytes；HTTP实际解压内容/hash/Vary/1yassetcache及HTML/APInostore核对，不推断业务p95。
- 普通DB/API/notification/subscription/report-exportactive-enabled；旧服务保留、root0777／原PG0700／既有modes不改，零TLS/CA/HTTPS，池/PG参数不增。
- all34非完成，23formalopen、8draft；只读lag未接持续告警、DB观察默认off、真实模型/cloud/TG/公司政策/AndroidnewAPK仍未宣称。

### 最终原生复验与已保留的失败

repair2／repair3在Windows分别因隔离数据库迁移准备2分钟／10分钟预算超时而失败，原始回执保留；另一次补充入口因共享DOS路径别名在前一集群清理后失效，init-password路径不可读，未开始业务测试。未修改迁移、耐久性参数或线上数据库来绕过。最终将同一repair3封存源码及精确离线Go依赖投影到服务器独立临时目录，以随机loopback端口的临时PG18执行选定四包完整选择器：[原生Linux164条实际结果](<../quality/evidence/batch-round-171/native-linux-repair3.json>)全部通过，源码投影未变，测试库关闭；这164条本身是fresh Linux执行，不是由旧Windows子组补成通过。它不是全仓所有业务组重跑、真机或真实模型／云验收。

部署schema探测显式复用已证明的PG18 launcher和public.application_schema_manifest()权限边界，受控子进程注入exact effects；在activation锁内重新核对旧release＋config摘要、pointer、pending和gate。既有五工具与Nginx只替换已pin内容且mode保持0644，新增pg_native；新config独立0700／0600，不修改原config或重新生成secret。源码中的普通默认release effects未在本批改成此目标专属路径；本次精确适配以随回执保存的target helper为准。

浏览器桥仅成功创建并关闭过一个空白owned session；后续页面会话又在Windows Job Object daemon启动阶段失败，没有171实际交互截图／录屏／GIF，不将SSR／HTTP或空白session当UI验收。
