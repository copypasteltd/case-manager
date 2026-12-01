# 171：优化首批源码、验证与HTTP交付（partial）

> **当前171已完成首批限定源码验证、构建与HTTP部署；准确当前结果见本页末尾最终主集成收口及最终回执。下列草稿时点文字保留历史，不代表当前仍未部署。** 23正式包仍open，34项优化并非全部完成。

> **本稿只说明已封存源码、使用方式与已知限制。repair2受影响复验及新包构建未收齐，不能由本稿推断整批通过、发布或部署。** 结果收齐后由主集成人员补齐准确计数与最终回执；本稿编写未运行tests、build、format、网络、SSH或vault。

本轮依据用户批准的[170优化积压](<170-optimization-backlog.json>)、[170综合方案](<170-comprehensive-optimization-plan.md>)与[171完整代码计划](<171-batch-code-plan.json>)，以aac46373b243969e48db40ed3fce6801246ed120为基线。**线上仍为169：r-f1bca0c9715d9930cd4953d6／schema137，内网HTTP目标不变。** 本轮源码实现、局部本机结果、目标启用、真实配置及正式业务验收分别记录。

## 1. 完整盘点、封存与统一检查顺序

先盘点全部34个OPT和23个有效GAP，逐项审查见[171审查索引](<171-audit/README.md>)。首批是完整的10任务应用／契约／消费者／fixture／工具代码波，不是完成全部34项优化，也不是关闭23个正式包。全批写齐后封存；首轮结果收齐后统一repair1，repair1结果收齐后统一repair2，均只复验受影响消费者并保留原失败。

| 源码波 | 封存依据 | 精确source摘要 | 用途／限制 |
| --- | --- | --- | --- |
| initial | [初始封存](<../quality/evidence/batch-round-171/freeze-code-initial.json>)、[源码归档](<../quality/evidence/batch-round-171/code-wave-initial.zip>) | 34eaede1225ff587064826493ab8c57ec67fab21feee2b77719eea5387e7dda8 | 首轮统一检查原输入，不被后续通过覆盖 |
| repair1 | [repair1封存](<../quality/evidence/batch-round-171/freeze-code-repair1.json>)、[源码归档](<../quality/evidence/batch-round-171/code-wave-repair1.zip>) | 5a48f96ccba1c22b9ee790d58b877617ed0d5e327d7f2c410d7560681b322f17 | 集中修复后受影响复验；Windows与隔离Linux证据分开 |
| repair2 | [repair2封存](<../quality/evidence/batch-round-171/freeze-code-repair2.json>)、[源码归档](<../quality/evidence/batch-round-171/code-wave-repair2.zip>) | 8e3fca3a883bbacc586ddcf244f6dec61c5a9ce22972c40e936abce0e43f82a7 | 2924份源码已封存；只改移动expiry原因与两处native测试fixture；复验／新包结果待收齐 |

source摘要是封存清单摘要，不是ZIP摘要、release manifest摘要或部署身份，不能互换。新[17项限定实现范围回执](<../quality/evidence/batch-round-171/171-implementation-scope.json>)绑定repair2source，只证明已审阅代码子范围，其test_passed／deployed／formal_optimization_complete均不作正向结论。完整来源与每次失败见[本轮验证草稿](<../quality/171-batch-functional-verification.md>)。

## 2. 10项实现及实际边界

| 任务／OPT | 已实现的首批源码范围 | 人用方式与不能外推的部分 |
| --- | --- | --- |
| C171-01／OPT-01、02 | [任务清单URL契约](<../../app/packages/contracts/src/work-inventory.ts#L48-L51>)、[财务意图状态](<../../app/web/src/finance-intent.ts>)及[会话绑定](<../../app/web/src/useFinanceIntent.tsx>)接入[费用付款](<../../app/web/src/CostPayment.tsx>)与[费用编辑](<../../app/web/src/CostEditor.tsx>) | 四任务组进入现有Web项目task入口；移动保留准确task详情。pending防关闭／重复提交；unknown保留原来源、命令与依据用于只读核对，不自动重放。仅本标签页当前会话内存，不是持久恢复或全部财务窗口覆盖 |
| C171-02／OPT-03、04 | [完整待办控制器](<../../app/mobile/src/pages/home/inventory-controller.ts>)、[首页控制器](<../../app/mobile/src/pages/home/home-controller.ts>)及[移动视图](<../../app/mobile/src/pages/home/index.tsx>) | 完整列表30秒窗口不因分页延长，到期清空旧资料并可重核对；首页先过共同/me，再隔离四个普通只读区域。权限／会话失败清空全部，不把403当可选区域故障 |
| C171-03／OPT-05 | [报表查询](<../../app/backend/internal/finance/report_query.go>)与[导出列表](<../../app/backend/internal/finance/report_export_list.go>)共享kind约束 | incurred、cash、forecast、amortization创建、过滤、历史与CSV按同一类型；非法值拒绝。原owner、当前权限、MFA、cursor、固定快照及既有CSV不变 |
| C171-04／OPT-06、25、30 | [共享原生PG适配器](<../../app/deploy/release/pg_native.py>)、[原生CI](<../../app/scripts/native_ci_release.py>)及[release工具清单](<../../app/deploy/release/catalog.py#L5>) | 显式libpq目的地，不以连接URI／密码作argv，不继承ambient PG／loader覆盖。工具链是可选脱密元数据核验，不宣称已加载libpq、完整动态库闭包或服务用户实跑 |
| C171-05／OPT-07、08、12 | [HTTP脱密观察](<../../app/backend/internal/httpapi/observation.go>)、[数据库观察](<../../app/backend/internal/platform/database_observation.go>)、[池预算](<../../app/backend/internal/platform/database_settings.go>)及[consumer lag](<../../app/backend/internal/jobqueue/consumer_lag.go>) | HTTP记录模板／状态／业务错误码；DB额外采样默认关闭，连接默认10/1不变。lag是可信本地调用的只读聚合helper，尚无生产worker周期采集／公开端点／告警闭环 |
| C171-06／OPT-31 | [离线current-state验证器](<../../app/scripts/current_state.py>)与[结构化台账](<../delivery/current-state.json>) | code、local-test、deployed、config、accepted五层及fresh／reused／deferred分开；immutable回执与source hash才可支撑正向事实。台账保留其as-of声明，不能把新源码或本稿自动晋升为171部署 |
| C171-07／OPT-14 | [Web API](<../../app/web/src/api.ts>)与[功能deadline](<../../app/web/src/request-deadline.ts>) | 普通JSON20秒、会话refresh10秒，覆盖读取响应体并主动settle；读取取消与timeout分开。仅GET允许一次受控会话续接，已派发写操作结果未知时不重发，不是网络性能SLO |
| C171-08（partial）／OPT-17、27 | [静态资源封存](<../../app/scripts/static_assets.py>)、[组件回执](<../../app/scripts/component_receipts.py>)与[打包入口](<../../app/scripts/build_production_release.py>) | hash-named文本assets确定性gzip；五组件source／locks／tools／flags／profile／实际runtime依赖bytes绑定，显式pin旧回执才可全组件组装。不是任意组件DAG调度、通用缓存或业务通过证明 |
| C171-09（partial）／OPT-30、33 | [批次collector契约](<../../app/scripts/test_optimization_batch171.py>)、[native CI发现](<../../app/scripts/native_ci_release.py>)与客户端检查入口 | shared home／initialization等消费者列入批次；发现ID、pass／fail／skip与native／portable分开。初始计数、跳过项、历史scenario CLI及未跑的完整CI不能合成全通过兼容矩阵 |
| C171-10／OPT-34 | 本页、[运行使用草稿](<../operations/09-optimization-runtime171.md>)与[验证草稿](<../quality/171-batch-functional-verification.md>) | 记录首批范围、公司输入及交付层次，不是公司签批／真实旅程完成。新产物、配置、operation、目标启用与正式验收仍须独立证据；本稿不写171 deployed |

## 3. 六项正确性修复与功能使用

1. **任务深链**：从“我的任务／逾期／参与／可安排”打开原任务。Web进入现有项目页带task参数，移动仍为task详情；链接携带精确project/task，不授予额外权限。
2. **财务意图**：提交期间等待准确回执。结果未知时保留原永久source及command key，去原记录或列表只读核对；列表没找到不代表没入账。离页／取消网络不代表撤销，不能更换来源再登记。确认新的一笔与准确现有修订分别走显式人用入口；会话更新不继承旧写批准。
3. **完整待办到期**：初载／分页／ready／expired／error／cancelled分开；30秒到期收起旧行，重核对启动新窗口，晚到响应不可回填。repair2修正实际deadline先到而后台timer未执行时被误分类为cancelled的原因，最终复验按后续准确回执登记。
4. **首页分区**：共同/me成功后任务概览、通知、业务待办、申请与交付独立读取，普通500不抹掉其他已授权区；重试单区前重新/me，身份／授权／session改变则全清。
5. **四kind报表**：在对应类型的历史里查看／下载自己的固定导出，不因支持amortization而弱化权限或重算已完成CSV。
6. **原生CI连接**：隔离PG18选择随机非5432端口，显式校验host／port／database／user并仅清理自有cluster，不误连既有DB。真实隔离PG目的地与Python契约／完整CI证据不能互换。

配置参数、源码入口及安全上限见[运行使用草稿](<../operations/09-optimization-runtime171.md>)。

## 4. 已知结果、失败保留与当前未完成

- 初四phase用Python隔离模式时本地import在pretest失败，未开始业务测试；[原始invocation失败](<../quality/evidence/batch-round-171/initial-invocation-failure.json>)不作任何通过记录。
- initial有Web／runtime及旧移动用例通过，也有新home import、typecheck、小程序build、release import／fixture及current-state CRLF marker失败。native初次约14分钟无输出，仅终止owned子进程，PG已清理，无业务pass。
- repair1的Web、typecheck、Web／微信／抖音build及release相关受影响检查通过；移动home仍有2个expiry分类失败。native真实PG取得四kind生命周期、旧报表及project template相关pass，但HTTP观察fixture缺Projects导致panic，consumer lag fixture存在uuid／text参数推导冲突；整个native阶段不是pass。
- 隔离Linux以repair1封存source运行release与bootstrap；首次source projection漏带已有main消费者造成失败，补齐同source后重跑release通过，原失败保留。隔离PG18在随机58765端口完成实际目的地核验并cleanup；不是完整full CI、broker／systemd隔离或模型验收。
- repair2只修移动expiry终态原因、HTTP测试完整Projects fixture及consumer lag fixture显式uuid。受影响客户端／native观察复验与新包构建未收齐；不据单步通知提前写最终总数、产物身份或部署结果。

## 5. 首批partial及后续依赖

| OPT范围 | 本轮诚实处置 |
| --- | --- |
| 01–08、12、14、17、25、27、30–31、33–34 | 有本轮限定源码／fixture／工具，不代表每项原建议全部落地；07不分解纯服务端SQL／lock，12无生产采集告警，25无实际加载闭包，27无任意组件DAG，33无完整正式四端矩阵，34无公司验收 |
| 09、10、11、13 | measurement gate：页内集合／CSV重建／调度与lease／PG参数需固定合成数据、control与可重复对照；不是已实现仅待验收，不凭空增索引、缓存、pool或worker |
| 15–16、18–20、24、26、29、32 | 下一完整源码波：导航／读状态、人用能力、AI结果／草稿阶段解释、生命周期导航、owned续接、普通服务诊断及未来证据索引未在本首批全部实现 |
| 21–23、28 | 外部决定或后续完整波：真实provider／Skill安装、Office样本、公司模板／政策采纳、未来CF origin配置；不虚构资料，不盲加proxy header |

23个正式包仍open：GAP-01–13、15、16、18–20、23–26、28；八个源Skill仍draft。GAP-14、17、21、22、27维持原excluded，取消范围不是测试通过，不重加真机／实网120GB／历史迁移容灾／AI费用控制门槛。Android JS／新APK继续延期，九个freeze及APK164业务163／schema129不变。

## 6. 参数、测量及生产约束

[目标只读基线](<../quality/evidence/batch-round-171/target-readonly-baseline.json>)是169低流量时点：4个idle业务连接加1个观察连接、jobs空、deadlocks／temp为0；不是压测，不给业务p95、容量或优化增益。累计rollback包含空轮询，不能直接当业务错误率；published_at为空也不能代替各consumer的processed状态。

池默认每进程max10／min1、30分钟lifetime、statement／idle transaction各15秒不变；现有四普通进程上限合计40仅是配置上限，不是实际利用率。PG max_connections80／shared_buffers128MB不改，不因8CPU／约60GB主机直接加参，不产生无证据的性能收益结论。

仍用已批准内网HTTP，不改TLS／HTTPS／CA，不改既有路径权限，不动旧PG14、80／443及无关服务，不重bootstrap既有DB。169原服务与参数保持；未来171仅能在准确产物／配置／operation独立核验后受控启用，不能由本稿提前宣布。systemd249不启要求255的broker，未配置cloud／TG／model保持未启用，真实公司制度与正式业务验收另行开放。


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
