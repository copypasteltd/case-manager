# CopyPaste Case Manager · 企业内部管理平台

## 185：只读检查影响计划 / Read-only CI impact planning

新增显式SHA固定的source-freeze比较与19项检查义务目录：added／modified／deleted路径给出准确理由，未知／删除／manifest／整批plan变化保守全选，共享契约覆盖Web／微信／抖音／Android及运行器。affected与full分开；计划均not_run／not_assessed，不自动裁剪既有执行或复用历史失败／skip，不把portable检查冒Linux5必测或systemd现场证明。Wave入口另核对完整当前after源码。

整批3060源码先齐后封存。初始27工具组588发现，新增影响组47用例有3条Windows元数据读取失败，实际CLI首个拒绝2，原记录保留。集中repair1只修路径ctime与句柄ctime跨API语义，保留共同身份＋birthtime和各API完整前后检查；影响组49条通过，最新27组覆盖590＝586pass＋4Linux-onlyskip，**非全590一次新执行**。8项实际普通Python CLI探针通过、应用／缓存无写；7份stdout计划独立重算digest，不代表目录中测试已执行。

The new advisory planner compares two explicitly pinned source seals and explains conservative check obligations. Unknown or deleted inputs select the full catalog; shared contracts retain all four-client obligations. It never runs checks, automatically reuses evidence, or promotes a plan to native proof. The current Wave CLI separately validates the complete after-source. Initial Windows metadata failures are retained, and the repaired reader keeps full same-API identity checks. Tool execution, plan examples, retained application proofs and deferred platform work remain distinct.

[185实现范围](<docs/development/185-batch-functional-closure.md>) · [准确验证](<docs/quality/185-batch-functional-verification.md>) · [使用说明](<docs/operations/20-readonly-ci-impact185.md>) · [实际计划示例（非执行结果）](<docs/quality/evidence/batch-round-185/185-plan-184actual-six-client-files.json>)。应用／schema137与184逐字节相同，无新服务器／四端包或部署；183服务器包／184Web包身份、184小程序限时失败与原生SSH未执行保持，当前181／观测off不变。32partial／2pending OPT13,28／23formalopen／8draft/noTLS／既有权限／PGpoolworker参数不变，禁Docker／WSL／VM／emulator。

## 184：当前运行配置与准确原请求 / Current runtime reads and original intent

统一能力摘要与实际任务选择／计划引用／发送／TG入口：只使用当前已校验RuntimeOptions，读取中、失权、错误或不完整返回隐藏旧可选项，迟到回调在调用时检查完整公开Me／会话／epoch与读取generation。既有五层说明保留，新增固定安全下一步，不推断MFA、安装成功或Provider健康，不自动启用／代选／重发POST。

集中修复TG旧意图关联：提交A后父输入改B或A→B→A，A回执不能锁定或修改B。原body／key不替换，已核验原run／client-message编号只供显式只读核对，不授予当前输入执行权限。原待核对请求payload、消息编号、幂等键和结果查阅入口保留。

3056源码整批封存。首轮Web793pass／1fail、其他客户端与26工具组533pass／4Linux-onlyskip保留；repair1类型、移动实际适配17、新Web回归及Web构建通过。并行Web797pass／2条未改动API计时失败保持，单独API文件7条复验通过，形成799覆盖，**不称全799重新执行通过**。实际本机合成界面0业务写入，自有页面／服务／本次daemon均关闭；不冒真实模型／TG／读屏／平台签署。

准确本机Web构建包82文件已封装校验，**不是新Linux服务器包**。Windows WeChat／Douyin构建均触发600秒限时并停止自有进程树，未完成、不采用旧dist；实际回执保留。凭据库锁定使原生SSH验证在凭据返回前停止、未连接服务器；原生服务器构建／独立验包未执行，183准确包保持原身份，不能重标184。当前[HTTP部署](<http://192.168.196.204:18480>)仍181／local-server-181／观测off。

The summary and every profile-driven consumer now share validated current options and read identity. Fixed next steps describe only the response’s authority; they do not diagnose installation, provider health or MFA. A late grant receipt is fenced to its exact original intent and kept separately for read-only reconciliation, never attached to edited input. Local tests, retained failures and selected rechecks remain distinct; native SSH validation and server-package inspection are deferred because the credential vault is locked. The current181 deployment and prior183 server artifact are unchanged.

[184实现范围](<docs/development/184-batch-functional-closure.md>) · [验证来源](<docs/quality/184-batch-functional-verification.md>) · [使用与交付](<docs/operations/19-current-runtime-guidance184.md>)。32partial／2pending OPT13,28／23formalopen／8draft保持；noTLS／既有权限／PGpoolworker变更，无Docker／WSL／VM／emulator；AndroidJSAPK、真实公司／外部／平台签署继续开放。

## 183：准确组件计划与按需编译 / Exact matching-component builds

新增只读组件计划和显式matching构建，先完整校验独立pin的旧包／source／ownkey／manifest／输出，再准确复用匹配叶子、编译变化叶子。旧strict五组件全匹配契约不变，COMMON recipe／scope／工具／依赖键不放宽，损坏旧包整体拒绝，不以fresh兜底。183改变构建recipe，实测对182旧包五组件必须全部fresh。

实际原生对照：准确183fresh5命令；未变matching0命令同包；隔离Web单文件注释候选 **1次编译＋4组件复用**，与同候选fresh5命令的manifest／archive／全部组件输出完全一致。候选仅实验，恢复后源码匹配封存；正式交付为 **r-34016da32f7cb910afa7cac8／887文件／schema137**，独立原生验包通过，**未部署**。单次命令wall不是CPU／p95或端到端性能，Web单命令并未更快，不夸大收益。

initial3046／final3047源码整批封存；原生最终117条0fail/skip，Windowslatest26组533发现＝529pass＋4Linux-onlyskip，准确initial＋affected复验而非全量重跑。npm双空配置、CLI参数形式和isolated runner入口失败及修复全部保留。应用182业务源码／API／后端不变，旧业务与界面证据保留，不冒183新回归。

The explicit matching mode validates the entire pinned prior before deciding reuse per component; corruption is fatal, never a silent fresh-build fallback. A real native experiment records5/0/1/5 compiler commands and exact same-candidate artifact equality. The canonical fresh183 baseline—not the synthetic Web candidate—is the delivered package. Source/tool/dependency closures and legacy strict reuse remain conservative. This is compile avoidance evidence, not production latency or full business acceptance.

[183最终回执](<docs/quality/evidence/batch-round-183/183-final-verification.json>) · [原生实际对照](<docs/quality/evidence/batch-round-183/183-native-component-experiment-repair3.json>) · [操作指南](<docs/operations/18-matching-component-build183.md>) · [实现范围](<docs/development/183-batch-functional-closure.md>) · [验证来源](<docs/quality/183-batch-functional-verification.md>)。当前[HTTP部署](<http://192.168.196.204:18480>)仍181／local-server-181／观测off；32partial／2pending、23formalopen／8draft保持，noTLS／既有权限／PGpoolworker变更，无Docker／WSL／VM／emulator。

## 182：当前读取反馈与导出说明 / Current-read feedback and export explanations

完整待办明确初载、后续页、重新核对和当前已列数量；报表导出保留既有七种中文标签，新增闭集状态说明，**已生成不等于业务审核通过**。读取中或当前失权继续隐藏旧资料，下载／取消仍按服务端当前能力与fresh detail／hash核验，不从说明授予权限。移动Busy／Notice补齐H5／mini／RN语义，RN status只转live-region，移动报表来源变更前effect即隐藏旧观察。

3039源码整批封存后统一验证，集中repair1保留首轮类型／Web构建失败与小程序中止。repair1类型、Web773／mobile558与Web构建通过；原native适配8、优化92、导航30、home53、初始化14及21工具组准确保留，原生工具42条通过0skip。本机实际组件合成ready／recheck／error／empty核验0业务写入，自有页面／服务／daemon均关闭；不冒四端读屏／业务验收。Windows微信／抖音构建超时原样保留；相同repair1源码在隔离原生Linux构建微信80文件／抖音77文件通过，loopback-local profile不是正式平台发布。五组件fresh服务包 **r-eb69ecaec1d10b951a50dbc0／887文件／schema137** 独立原生验包通过，未部署。[182最终回执](<docs/quality/evidence/batch-round-182/182-final-verification.json>)记录准确来源。

**当前部署仍为181**：[内网HTTP](<http://192.168.196.204:18480>) `r-bb05ec0a483ec096175bf0ec`／`local-server-181`／schema137，观测off。182没有修改backend／API／schema／下载协议、数据库或权限；新包不是新部署。

The existing seven export labels are retained. New state-only explanations and precise read feedback never grant actions or business acceptance. Web and shared-mobile reads suppress stale observations while rechecking or after an authority error; the mobile resource also hides an old basis before effects run. Native feedback mapping is source/adapter verified, not Android TalkBack or mini-program platform signoff. Initial failures, retained tests and fresh affected rechecks are recorded separately. The current181 HTTP deployment and observation-off configuration are unchanged.

[182实现及来源](<docs/development/182-batch-functional-closure.md>) · [验证边界](<docs/quality/182-batch-functional-verification.md>) · [使用与交付](<docs/operations/17-read-feedback-release182.md>)。32partial／2pending、23formalopen／8draft保持；noTLS／既有权限／PGpoolworker变更，无Docker／WSL／VM／emulator；Android新JS／APK及真实外部／公司验收仍开放。

## 181：180优化组件已兼容部署 / Exact compatible delivery completed

当前[内网HTTP](<http://192.168.196.204:18480>)运行 **r-bb05ec0a483ec096175bf0ec / local-server-181 / 888文件 / schema137**。操作bb4daf7aac674206ab0bb67a3eaf7a3b已committed，独立只读后验及随后复观测均通过，无pending／maintenance gate，双指针一致。

181准确复用180五组件输出，**零编译**；四unit采用current177准确字节，追加兼容metadata生成新manifest，不改旧包、不替换installed172工具／unit／site、不daemon-reload。旧7配置只有新克隆API两条发布identity变化，75个原running service全部保留，DB PID899938未变；旧mode／owner／xattr及root0777保持，无数据库重启或迁移。

Web／匿名API no-store、internal /health/ready、externalhealth404、三静态原文／gzip SHA及解压／旧一年缓存、PG18.6／双非提升角色／137项schema hash／80conn128MB／durability三项on和新发布identity日志均通过。**179观测支持已安装但consumer及DB开关仍关闭**，不把snapshot当heartbeat或送达保证。

3033源码先齐后封存，21组Windows工具检查通过（release4项Linux-only skip保留），原生Python80条通过0skip。180的387selected native结果／13测量和列表SQL25／105→6是准确保留证据，**不是181重新执行业务测试或在线p95承诺**。实际故障rollback、真实公司／云／模型／TG／平台验收未因此签署。

The exact180 application components are now delivered through a new181 compatibility manifest. Existing units, installed helpers, site, old configuration metadata and database process remain unchanged. One plan-bound activation committed and independent read-only checks confirm the deployed identity and preservation facts. Observation support is installed but disabled; retained180 measurements remain distinct from this wave’s fresh delivery/tool evidence.

[181最终回执](<docs/quality/evidence/batch-round-181/181-final-verification.json>) · [独立目标核验](<docs/quality/evidence/batch-round-181/181-deployment-verification-initial.json>) · [实现及来源](<docs/development/181-batch-functional-closure.md>) · [运行记录](<docs/operations/16-compatible-http-release181.md>) · [验证说明](<docs/quality/181-batch-functional-verification.md>)。

32partial／2pending（OPT13无调参收益、OPT28未知CF域名）、23formalopen／8draft保持；noTLS／HTTPS／CA／既有权限／PGpoolworker参数变更，无Docker／WSL／VM／emulator。Android新JS／APK和真实外部／公司验收继续开放。以下180及更早段落保留各自当时状态，不覆盖当前181目标。

## 180：导出元数据有界批量读取 / Measured bounded export metadata projection

依据179实测，只把授权ID页后的N次metadata读取改为最多100条一次ordinal投影；原授权筛选／reportIdentity／repeatable-read／cursor不变，不缓存权限。完整20／100条页客户端SQL **25／105→6**（减少76%／约94.3%，含BEGIN／COMMIT）；尾页1条仍6次。原14字段seed/detail、完整101合法导出、当前权限／分页和新增合法expiry例外通过。

整批3026源码封存后验证：原生**387结果通过、0fail/skip，13测量**，原生Python工具43条通过；18组Windows工具通过（release4项Linux-only skip保留）。原179基线fixture在180重执行，日志准确标producer179/execution180。3次wall小样本不能代替CPU/p95或生产延迟，部分next／尾页单次更慢已披露。

五组件fresh构建并独立Linux验包通过：**r-4160aff2d7c48168c64d0cc3／887文件／schema137**，**未部署**。当前[内网HTTP](<http://192.168.196.204:18480>)仍177 r-cd0058a1f2acbd84cfb6e0ca/configlocal-server177，179观测off未启用。新包future unit模板不冒旧177兼容部署清单。

The measured export-list metadata loop is replaced with one bounded ordinal projection after the unchanged authorized-ID page. Full20/100-row pages use6 client SQL calls instead of25/105, with the original14-field independent seed/detail, current-authority and cursor oracles retained. Expiry still uses the database clock per row; batch timing is not promised identical to the old sequence at a concurrent boundary. Fresh artifact inspection is separate from deployment, and no production service or parameter changed.

[180最终回执](<docs/quality/evidence/batch-round-180/180-final-verification.json>) · [精确实测对比](<docs/quality/evidence/batch-round-180/180-measurement-comparison.json>) · [实现范围](<docs/development/180-batch-functional-closure.md>) · [来源与限制](<docs/quality/180-batch-functional-verification.md>)。

32partial／2pending、23formalopen／8draft和CF／PG收益调优／AndroidJSAPK／真实公司云模型TG平台验收保持开放；noTLS／既有权限／PGpoolworker参数变更，无Docker／WSL／VM／emulator。

## 179：实际consumer观测、导出列表基线与准确构建 / Consumer snapshots and measured list baseline

新增默认关闭的通知consumer观测：仅真实notification descriptor，每分钟最多一次、reader≤1秒、固定聚合字段、unknown/error分开，无SQL／payload／用户组织标识；不把snapshot当heartbeat或送达保证。默认off时0查询／0日志，**当前177未安装或启用179观测**。

原生当前覆盖为**10条未受影响保留+1条list定向fresh=11**（非整批重跑），15条测量；最终原生Python契约43条通过。101个普通API/正常worker合法导出形成完整20／100页，客户端SQL实测25／105次（含BEGIN／COMMIT），100next尾1条6次；14字段seed/detail、cursor与完整101项核对通过。列表生产代码未改，下一批优化必须据此基线，不冒CPU/p95收益。

五组件fresh准确构建 **r-7110186176c91f944d48ef20／887文件／schema137**，独立原生Linux验包通过，**未部署**。本机初始迁移超时、repair1 seed表名失败及传输拒绝均保留；修复与复验来源分开，所有自有PG已停止，不改旧回执或历史迁移。

The new opt-in observer reports a bounded snapshot for the actual notification consumer only. It is not a heartbeat, delivery SLO or public metrics API, and remains off by default. Source-pinned evidence covers10 retained consumer/caller outcomes plus1 fresh list recheck, not a full11-case rerun. The unchanged export list now has a measured N+5 client-SQL baseline with independent metadata oracles. All five components were freshly built and independently inspected; the new artifact is not installed.

[179最终回执](<docs/quality/evidence/batch-round-179/179-final-verification.json>) · [基线测量](<docs/quality/evidence/batch-round-179/native-repair2.json>) · [实现及边界](<docs/development/179-batch-functional-closure.md>) · [验证来源](<docs/quality/179-batch-functional-verification.md>)。

当前[内网HTTP](<http://192.168.196.204:18480>)仍为177 r-cd0058a1f2acbd84cfb6e0ca/configlocal-server177；32partial／2pending、23formalopen／8draft和真实外部／公司／Android／CF／PG收益调优保持开放。无TLS／既有权限／PGpoolworker参数变更，无Docker／WSL／VM／emulator。

## 178：补齐HTTP／连接池验证并纠正当前证据投影 / Guard validation, no new deployment

在未改生产handler/cache/schema的前提下，新增隔离原生验证：**16条测试通过、14条测量**。真实173115字节HTTP导出，来源／会话失权在原2秒周期校验处中断，客户端仅收到准确65536字节前缀并报unexpected EOF；正向完整SHA、取消后gate释放和独立新合法请求通过。两个真实独立数据库同export ID、不同内容的私有Service无混用，**组织ID未碰撞，不冒full-key碰撞**。

默认pool10/1/15s饱和100／200ms超时、显式取消、释放成功、SQL／锁等待取消、事务提交／回滚和连接恢复都取得实际记录，不据人工压力调大生产参数。正常11字节重启探针通过仅说明probe持久性，隔离PG已停止。工具首轮2处Windows路径fixture失败保留；集中repair1只修纯用例，12条定向通过；原生Python工具41条通过，数据库场景未重跑。

当前台账现将177目标单列为严格receipt-bound字段，与169历史baseline分开；同时恢复原170OPT编号语义，不再把177兼容发布放进生命周期OPT24，或组件reuse放进ownedresume OPT26。五组件reuse事实归OPT27，旧177/170回执与计划不改。

This test-only wave adds real loopback HTTP interruption and isolated default-pool boundary evidence. The original2-second authorization refresh remains periodic, not instantaneous zero buffered bytes. Two separate databases collide on export ID only, not the full content token. Current target identities now require exact immutable receipt refs and are rendered separately from historical169 facts. Misplaced177 scope descriptions are corrected only in the current projection; no historical receipt is rewritten and no additional optimization or acceptance credit is invented.

[178最终回执](<docs/quality/evidence/batch-round-178/178-final-verification.json>) · [实际原生结果](<docs/quality/evidence/batch-round-178/native-initial.json>) · [实现及范围](<docs/development/178-batch-functional-closure.md>) · [来源分层](<docs/quality/178-batch-functional-verification.md>)。

当前[服务](<http://192.168.196.204:18480>)仍为177 release r-cd0058a1f2acbd84cfb6e0ca/configlocal-server-177/schema137，**178没有新server包或部署**。32partial／2pending、23formalopen／8draft及CF域名/PG收益调优/AndroidJSAPK/真实外部与公司验收保持开放；noTLS／既有权限／poolPGworker变更，无Docker／WSL／VM／emulator。

## 177：176优化组件已兼容部署 / Verified compatible deployment

当前服务：**[内网HTTP入口](<http://192.168.196.204:18480>)**，release **r-cd0058a1f2acbd84cfb6e0ca**，configuration **local-server-177**，888文件／schema137。受控操作675f8701415e4cb292041e73a1adad55已committed，无pending／maintenance gate，双指针吻合。

177复用176已独立构建、测试和测量的五组件精确字节，不新增编译；仅采用172现有四unit字节、补兼容来源metadata，生成新manifest，而非修改176旧包。原已安装工具／unit／Nginx site未替换、不daemon-reload，不迁移或重启数据库。原75个运行服务全部保留；DB PID899938未变。旧配置7文件、既有模式／owner／扩展属性前后核对通过，root0777保持。

Web／匿名API／内部ready、外部health隐藏、3个静态资源原文与gzip摘要及解压、双数据库低权限角色与137项schema hash、PG18.6／80连接／128MB／三项durability on、发布身份结构化日志均独立只读核对通过。保留旧site的一年缓存，不虚构它原来没有的immutable指令。

所有177应用／调用方／用例／工具先齐并各attempt封存3006份源码，再统一检查。原生repair2工具65通过、0skip；观察器定向repair4为10通过，latest coverage57未受影响+10fresh=67，**不是67条整批重跑**。Windows换行／只读open与Python enterContext便携fixture失败、首次postverify缓存指令／inet文本规范差异均保留。产物来源repair2，最终只读观察器来源repair4；修观察器后未重组装或重放激活。

The exact176 file-page, immutable-CSV-byte reuse and scheduler components are now installed through a new177 compatibility manifest. The five component outputs are reused byte-for-byte; no compiler ran. Existing172 units, installed helpers, site, database process and permissions remain unchanged, all75 prior running services are preserved, and independent read-only checks confirm the exact release/configuration, schema, roles, static gzip and readiness. Artifact repair2 and observer repair4 are deliberately separate evidence layers; all failed attempts remain. Anonymous browser capture could not start because of a Windows daemon Job Object restriction, so no new screenshot or visual/business acceptance is claimed.

[最终部署回执](<docs/quality/evidence/batch-round-177/177-final-verification.json>) · [独立目标核验](<docs/quality/evidence/batch-round-177/177-deployment-verification-repair4.json>) · [实现与来源](<docs/development/177-batch-functional-closure.md>) · [运行边界](<docs/operations/15-compatible-http-release177.md>) · [验证记录](<docs/quality/177-batch-functional-verification.md>)。

32partial／2pending（OPT13无调参证据、OPT28未知CF域名），23formalopen／8Skillsdraft；noTLS／HTTPS／CA、noexistingmodechange、noDocker／WSL／VM／emulator。Android新JS/APK、实际慢速HTTP中断、真实公司／云／模型／TG／平台正式验收保持开放。以下176及更早记录保留各自当时边界。

## 176：按实测基线完成代码减量 / Measured code optimizations — not deployed

完整四任务应用／HTTP／用例／工具批次先实现，initial和repair1各封存2999份源码再统一验证。文件当前页采用一次集合能力投影；CSV只复用已核验不可变字节、每次保当前会话／权限／来源／过期／快照完整性；调度首查询投影org/control，保逐项DB clock、独立事务、去重与worker fence。

| 隔离合成场景 | 175基线 | 176实测 |
| --- | ---: | ---: |
| 公司100条文件页 | 561次SQL／中位78.60ms | 2次SQL／中位18.15ms |
| 项目100条文件页 | 661次SQL／中位94.20ms | 2次SQL／中位22.18ms |
| 1000订阅首次调度 | 5001次SQL／833.73ms | 4001次SQL／666.95ms |
| 16MiB CSV按64KiB分块完整下载 | 256次render／56.42s／20632.38MiB累计分配 | cold1次／35.30s／10325.86MiB；warm0次／35.70s／10309.46MiB |

3次文件页wall中位和1次CSV基准不是线上p95、CPU时间或峰值RSS。CSV完整cold本次216.11ms，比原196.48ms略慢；warm157.50ms，不能宣所有路径更快。每段仍完整raw hash/decode，不是O(chunk)。有限singleton三时区不是多组织或持续新到达公平性证明。

首轮170pass/2fail/0skip，170条测量和18组benchmark保存；失败为新fixture误用未安装的digest函数及父测试helper归属。集中repair1只修该用例，10条定向通过；latest coverage为164条未受影响首轮结果+10条fresh复验=174，**不是174条整批重跑**，原失败不改。

最终五组件fresh构建并在non-root原生Linux独立验包：release r-1ea6be6aa50d571ed50df482，887文件／schema137；归档SHA c60721852bb96924c53e21486c2ae37b8a56e5b6cb3a0c33689def907ac63f38。全部自建测量PG已停止、目录保留；PG80／128MB、pool10/1/15s及三项durability保持，无TLS／HTTPS／CA、既有权限或worker参数变化。

The complete source/consumer/fixture/tool wave is implemented and measured against exact175 baseline. File-page client SQL is now bounded at2 for a non-empty page; scheduler removes one query per candidate. Immutable CSV bytes are reused, never authorization: every request still checks current identity, source readability, expiry and full raw-snapshot integrity. Initial failures remain; only the affected export fixture was rerun. Final coverage is164 retained unaffected outcomes plus10 fresh outcomes, not a full174-case rerun. Cold full-export wall time was slightly worse; report gains and limitations together. Five fresh component builds and independent native archive inspection pass, **but176 is not deployed**.

[最终回执](<docs/quality/evidence/batch-round-176/176-final-verification.json>) · [实测比较](<docs/quality/evidence/batch-round-176/176-measurement-comparison-final-covered.json>) · [实现说明](<docs/development/176-batch-functional-closure.md>) · [运行边界](<docs/operations/14-bounded-performance176.md>) · [验证及初失败](<docs/quality/176-batch-functional-verification.md>)。

32partial／2pending（OPT13／28），23formalopen／8Skillsdraft。当前目标仍172，173–176工具／unit未安装；实际慢速HTTP中断及真实跨DB碰撞ID未单独执行。Android新JS/APK、公司／云／模型／TG／平台正式验收保持开放。以下175及更早说明保留当时边界。

## 175原样性能基线已测／Measured baseline only — no production tuning

五任务测量source／fixture／native lifecycle／parser工具先封存2987份源码再统一执行。选定原生测试81条通过、0失败／skip；原始日志70条测量、24组CSV基准，首次collector漏Go文件行号前缀而整体failed记录不改，集中repair1仅修collector＋错误no-PID工具fixture。修后13工具契约通过，对同SHA原始日志离线重解析通过，数据库场景未重跑。

实际文件页（混hold/head）公司20／100条为113／561次sql_client调用，同项目为133／661，原detail六能力与种子oracle一致。CSV16MiB一次full重建约196.48ms／80.60MiB分配；64KiB分块完整下载256次重建约56.42s／20632.38MiB分配，512KiB分块32次重建约7.13s／2579.06MiB分配。均是原样基线、1次benchmark elapsed/allocated totals，不是CPU时间、p95或已实现收益。

订阅1000条首次5001次SQLclient／约0.77–0.83s；1500有限种子首次1000、第二次500，去重正确、尾部完成。但schema singleton只允许1组织，3时区不是3组织，未验证持续新到达公平性。独立PG18.6保持80连接／128MB及fsync、full_page_writes、synchronous_commit均on；11字节已提交探针正常stop/start前后相同、rollback行不存在。stop/start/reconnect约0.268／0.119／0.103s，仅正常探针持久性，不是业务job恢复、断电或灾备。所属PID已停止、原目录保留。

The175wave measures the unchanged application before optimization. Native81 selected outcomes pass with70 original metric records and24CSV benchmarks. Initial collector/fixture failures remain; repair1 changes only collection and its contract, then reprocesses the exact original log bytes without rerunning database measurements. Files show page-length-dependent client SQL calls; chunked CSV rebuilds show repeated full processing. Singleton-org finite timezone progress is not multi-tenant or continuous-load fairness. Durability remains enabled; normal restart proves only an11-byte synthetic committed/rolled-back sentinel. **No production optimization, PG/pool/worker parameter increase, new175server package or target activation is claimed.**

[准确最终回执](<docs/quality/evidence/batch-round-175/175-final-verification.json>) · [实际基线分析](<docs/quality/evidence/batch-round-175/175-measurement-analysis-repair1-reparsed.json>) · [测量合同](<docs/development/175-measurement-contract.md>) · [运行边界](<docs/operations/13-isolated-measurement175.md>) · [验证与初失败](<docs/quality/175-measurement-verification.md>)。29partial／5pending保持，OPT09／10／11／13只记baseline recorded，生产性能仍未优化；23formalopen／8draft。当前线上仍172，173–175未来工具／unit未安装；174独立构建不改名175。noTLS／HTTPS／CA、noexistingmodechange、noDocker/WSL/VM/emulator，Android新JS/APK及真实外部验收分别开放。

### 以下174及更早保留当时执行边界；测量不是优化完成或正式验收

## 174有限导航与未来证据已验证／Navigation and future evidence verified (partial, local delivery)

完整六任务source／四端消费者／fixture／tool先封存2981source，再统一检查；保留所有初失败，集中repair1仅改四项工具source／case。项目／申请URL只保存白名单state，搜索及业务资料不持久化；同一活session仅存kind/state/数字depth/scroll，返回fresh/me＋list后才恢复位置。共享移动导航固定失败反馈、pending防重、hide清理；普通加载更多行为不缩小，只有自动返回重读最多5页。

future_attempt显式futureopt-in>=175，完整manifest＋原字节SHA对象、准确verify／checkout外新目录restore，不改169–174原ZIP／旧receipt／九freeze／APK／tag；evidence_history仅显式publicJSON来源SHA＋pointer，冲突并列，缺local记unavailable_local，不推remote不存在、不晋升current-state。

实际Web724／mobile554＋旧六模块92＋navigation30＋nativeadapterAST3＋home53＋initialization14、runtime77；types及Web／微信／抖音build通过。Windowsrelease108含4Linuxskip、bootstrap55、runner15／PGCI20／state22／static10／components13／wave7通过；repair1future20／history17通过。Linux隔离future20／history17／runner15／state22／wave7均通过0skip。Windowspath/handlectime差异初失败保留，修复保留各自完整前后identity及共同字段跨API绑定，不删hash／source二次读取。

新包r-b60f2f92b885f09d4d382efd／schema137／887files，fresh5componentcommands全部通过；同archive原生Linux独立验包通过，本机540秒超时与wrapper错误断言原记录保留。实际合成CLI逐字节还原5文件并拒绝覆盖；只读history5来源验证，合成页面stateURL、20→40分页、详情safe返回与读取失败零旧行均单列记录。真实pointerquads失效后使用guardedDOMscripts，首次rAFtimeout未重放；不是production业务／native平台验收。自有页面及temporaryservers均关闭。

The complete174six-task source/consumer/fixture/tool wave is sealed before unified checks. Fresh Web724, mobile554+92+navigation30+native adapter source-contract3+home53+initialization14, runtime77 and client builds pass. Native Linux20future/17history/15runner/22state/7wave pass; Windows retains four Linux-only release skips. Byte-exact synthetic CLI restoration, pinned read-only history and bounded actual-source browser views are verified separately from real business acceptance. Fresh five-component package passes native independent inspection; initial Windows identity failures, wrapper/request refusals and local inspection timeout remain. **174 is not deployed; current172deployment is unchanged, and173/174futureunit/toolbytes are not installed.**

[最终回执](<docs/quality/evidence/batch-round-174/174-final-verification.json>) · [准确验证与失败](<docs/quality/174-batch-functional-verification.md>) · [使用说明](<docs/operations/12-navigation-evidence174.md>) · [进度台账](<docs/delivery/06-optimization-progress-171.md>)。29partial／5pending，23formalopen／8Skillsdraft，Android新JS／APK、复杂Office／公司规则／model/cloud/TG/platform验收继续开放；noTLS／HTTPS／CA／既有mode变更，pool／PG默认参数不提高。

### 以下173及更早保留当时事实；本地174和当前线上172分开

## 173 Owned运维源码已验证／Owned operations verified (partial, not installed)

五项完整source／CLI／fixture／tool任务已封存2963source后统一检查。新增futurefreshHTTPowned操作begin-plan／begin-owned／inspect-failure／resume-plan／exact-step-apply：五账号分别checkpoint，固定六阶段，source／native-tool／library／group／parentpins和receipt锚链；未知started副作用拒绝重放，真实169旧receipt不adopt。四普通服务DB依赖只在futurepackage；diagnose有总deadline、selectedmanifest／NeedDaemonReload／DBAPI／前后identity，只读无lock／restart／repair。

实际nativeLinuxrelease108／bootstrap55通过且0skip，runner12／state21／wave7通过；Windowsrelease108发现4Linuxskip、bootstrap55与tool12／PGCI20／state21／static10／components13／wave7通过。首次Bootstrap3个失败／错误保留：missingmetadata固定拒绝、initdbfixture误打--version探测修正；独立P2补NeedDaemonReload后集中repair1再seal。应用源码无改，Web701／mobile554＋92＋53＋14／runtime77／native164是准确旧输入复用，不冒本批重跑。

新包r-c04af28c665ade8715417b65／schema137／887files已组装并独立验包；精确pin172五component实际commands=[]／compiled=false。它包含未来unit/tool字节，不等于线上已安装。当前HTTP仍172r-d941ed5727b0809c57dffe50／configlocal-server-172。隔离173source实际只读观察DB／APIready、四unitmatch；DBunitbasisunknown故总体unknown，选定目标文件前后不变。补充legacyobserverSSHtimeout保留无结果，未重复Bootstrap动作。

The complete173operations source/CLI/fixture/tool wave is source-sealed before unified checks. Native Linux108release+55bootstrap pass with no skips; Windows keeps four Linux-only skips explicit. Exact172application/runtime evidence is reused, not relabelled fresh. New package uses all five pinned components with zero compiler commands, and passes independent inspection. **173tools and newunits are not installed; current172deployment stays unchanged.** Actual read-only observation keeps unknown DB unit authority explicit; no service restart, legacy adoption, TLS/CA, existing-mode or pool/PG parameter changes.

[当前回执](<docs/quality/evidence/batch-round-173/173-final-verification.json>) · [使用步骤](<docs/operations/11-owned-operations173.md>) · [验证与失败](<docs/quality/173-batch-functional-verification.md>) · [进度台账](<docs/delivery/06-optimization-progress-171.md>)。27partial／7pending、23formalopen／8draft；真实复杂Office／公司规则／model/cloud/TG/platform与Android新JS/APK仍开放。

### 以下172及更早保留原执行时点；当前线上172与本地173软件范围须分开

## 172部署续接已完成／Exact172deployment verified (partial)

172已在密码库解锁后准确部署：release r-d941ed5727b0809c57dffe50／schema137／887files，configlocal-server-172／sha71a98e7f37056039ae2811794e28ed43c6af61f55d4d04779eb7818d2a950699，operation128ef452b2154df5854608b329e819b4committed，无pending／maintenance。五普通服务active-enabled，75原运行服务保留；137migration摘要及runtime/migrator低权身份、HTTP200/internalready、公有health404、gzip/hash/Vary/cache核验。release-tools/site/units/priorconfig字节未改，新增独立config仅更新release/configlabels；零TLS/HTTPS/CA、零既有权限或poolPG默认变更。

The exact172artifact is now committed and verified on the approved intranet HTTP origin. All75previously running services remain, with unchanged137schema digests, dedicated non-elevated roles, gzip/cache behavior and existing modes. No TLS/CA, unit/site/tool replacement or parameter increase. The earlier vault-lock/local-only receipts remain immutable historical facts, not a current deployment blocker.

[准确部署回执](<docs/quality/evidence/batch-round-172/172-http-deployment.json>) · [后验核对](<docs/quality/evidence/batch-round-172/172-http-verification.json>) · [当前最终回执](<docs/quality/evidence/batch-round-172/172-final-verification.json>)。25partial/9pending、23formalopen/eightdraft以及真实业务/model/platform/companypolicy验收继续开放。

### 以下本地交付及171/169说明保留其当时时点，当前目标以本节为准

## 当前线上171：首批优化已部署／Current target171: first optimization wave deployed (partial)

[内网入口](<http://192.168.196.204:18480>)：当前r-c1d3e58479d3c1880690524a，schema137／887文件，配置local-server-171。首批10任务在完整盘点34OPT／23有效GAP后整批封存2924source，统一检查、集中修复并仅复测受影响输入；全部原失败保留。六项确定性修复、Web20s／refresh10s功能deadline、默认关闭DB观察、默认不变的连接池、只读consumer lag、六原生发布工具、确定性gzip、实际依赖绑定组件组装与证据台账已按限定范围交付。**不是34项全完成或23项正式验收关闭。**

实际：Web602、移动原有554＋首页53＋初始化14、运行器77；原生latest 164条全部通过（含子测试，来源混合fresh/reused，不是全仓重跑）。Windows release90pass／4Linux skip；独立Linuxrelease94全部pass、bootstrap38pass与实际隔离PG18目的地及cleanup已核对。类型与Web／微信／抖音构建通过。五组件显式pin复用commands=[]、compiled=false，manifest和归档与fresh字节一致；静态文本1766909→526084字节，实际HTTPgzip／Vary／缓存和精确hash核对。单次响应不作为p95／页面速度／容量结论。

Current release r-c1d3e58479d3c1880690524a, schema137/887files, configuration local-server-171. The declared ten-task source/consumer/fixture/tool wave is sealed before unified verification; all failures and affected-only rechecks remain preserved. Actual Web602, mobile554+home53+initialization14, runtime77, and 164 latest native outcomes pass, with explicit mixed provenance. All five components can assemble with no compiler commands and byte-identical package identity. Deterministic static compression is checked on the real HTTP origin. This is **partial optimization delivery, not complete34-item or23-package acceptance**.

PG18.6仍loopback18432／SSL-off／SCRAM，runtime／migrator无高权，137迁移hash不变。五个普通服务active-enabled，旧服务保留；root0777／旧PG0700及既有路径权限保持，零TLS／HTTPS／CA，未提高pool／PG／worker参数。broker249不启用、未配置cloud／TG／model仍关闭、8源Skills draft、Android JS／新APK延期。Current HTTP has no transport confidentiality; user-managed CF/origin changes remain separate. No new administrator/MFA enrollment, company policy or real-model/cloud acceptance is invented.

[当前分层台账](<docs/delivery/06-optimization-progress-171.md>) · [源码与使用](<docs/development/171-batch-functional-closure.md>) · [运行指南](<docs/operations/09-optimization-runtime171.md>) · [完整验证与失败](<docs/quality/171-batch-functional-verification.md>) · [最终准确回执](<docs/quality/evidence/batch-round-171/171-final-verification.json>)。

## 172本地交付已验证，未部署／172 locally verified delivery, not deployed

六任务／六共享模块完整源码按initial、repair1、mapping-amendment封存，最终2961source。实际Web701、移动原有554＋新六模块92＋home53＋initialization14，类型及Web／微信／抖音构建通过；manifest工具9／state20／wave6通过。后台、runtime、Skills及release输入954＋非包35按full-freeze准确核对，复用171native164／runtime77，**未重跑，不并入172新鲜通过数**。

新包r-d941ed5727b0809c57dffe50（887文件／schema137）已构建并独立验包。[172本地最终回执](<docs/quality/evidence/batch-round-172/172-local-final-verification.json>) · [部署前交付核对](<docs/quality/evidence/batch-round-172/172-predeployment-verification.json>) · [独立验包](<docs/quality/evidence/batch-round-172/172-independent-inspection.json>)。vault读取在SSH前锁定，**无172上传／activation，线上仍r-c1d3e58479d3c1880690524a／local-server-171**；既有fresh只读baseline记录75运行服务、无target write。此前JobObject失败后按文档恢复受管foreground浏览器，仅保留171匿名登录和隔离合成组件四截图，**不是生产业务旅程**；一次click报临时input-state恢复失败，后sync确认已隐藏旧profile，未重放，owned会话／loopback／daemon均已关闭。

The complete six-task wave is sealed at2961 sources; actual local checks are Web701, mobile554+new-six-module92+home53+initialization14, types and Web/WeChat/Douyin builds, plus tool9/state20/wave6. Exact954 package inputs and35 non-package full-freeze inputs support reuse of171 native164/runtime77, not fresh172 execution. Package r-d941ed5727b0809c57dffe50 passes build and independent inspection. **172 is not deployed: vault access locked before SSH; no upload or activation was attempted. The target stays171/local-server-171.** Four screenshots cover its anonymous login and isolated synthetic source components, not a production business journey.

[开发收口](<docs/development/172-batch-functional-closure.md>) · [使用边界](<docs/operations/10-read-capability-evidence172.md>) · [准确结果／失败／媒体](<docs/quality/172-batch-functional-verification.md>)。当前[source台账](<docs/delivery/current-state.json>)为172 verified_partial／25partial＋9pending，deployed层不提升；全部23formal open、8Skills draft，Android新JS／APK、broker249启用、cloud／TG／model、复杂Office与company policy仍开放。[173 owned operations](<docs/development/173-owned-operations-wave-design.md>)仅设计，未implemented；零TLS／HTTPS／CA及既有权限变更。

### 以下169及更早记录是保留历史，当前线上身份以上述171回执为准／Retained history below

## 当前交付：Local-server内网HTTP已部署，正式验收仍partial

入口：[http://192.168.196.204:18480](<http://192.168.196.204:18480>)。当前release为r-f1bca0c9715d9930cd4953d6（schema137／806文件），配置local-server-169；操作817256b1e3844fc89e5d229e63d3201a已committed，无pending／维护gate。独立DB和api／notification／subscription／report-export共五个服务active且enabled；Web／API／内部ready为200，公网health为404。部署前68个运行服务全部保留，之后为73个；服务器外客户端Node读取HTTP200并确认实际HTML。实际来源见[HTTP部署回执](<docs/quality/evidence/batch-round-169/169-http-deployment.json>)及[HTTP验证回执](<docs/quality/evidence/batch-round-169/169-http-verification.json>)。

PG18.6位于loopback18432，ssl-off／SCRAM，普通runtime与migrator独立且无高权；137项迁移name／hash全部吻合，pg_trgm可用。管理员已创建并验证密码，下一步为**mfa_enroll，尚未完成MFA绑定**；密码未打印、不使用dev-seed，仅保留root私有密码文件供批准渠道读取。

repair9先封存2878源码，发布88通过／4原生Linux跳过、bootstrap38通过及platform检查通过；repair8包的三个Go程序／Web／runtime构建通过，包输入未漂移。首次bootstrap在只创建五个OS用户、尚未建DB时因误载PG lib14失败；之后新增独立lib18工具副本与owned psql launcher，保留原二进制／权限并按准确阶段人工续接，不冒称首次apply一遍成功。

遵照用户要求，**零TLS／CA／HTTPS，未修改任何既有路径权限**；根0777与旧PG工具0700保持，旧PG14、80／443和无关服务保留。HTTP仅限批准内网、没有传输加密；CF由用户后配，须明确调整public origin和allowed origins，不能盲信代理头。23正式包仍open、八源码Skill仍draft、broker249不启用、cloud／TG／model未配置仍停用、Android延期；实现及实际部署回执已提交并推送为`d2a6f6f`（作者为用户指定的carzygod）；这不等于完整业务验收。见[使用及续接边界](<docs/operations/08-http-local-server.md>)。

### 以下为部署前各批次／旧HTTPS设计的历史记录（当前状态以上述回执为准）

## Current delivery: Local-server intranet HTTP deployed; formal acceptance remains partial

Open [http://192.168.196.204:18480](<http://192.168.196.204:18480>). Release r-f1bca0c9715d9930cd4953d6, schema137/806files, configuration local-server-169; operation817256b1e3844fc89e5d229e63d3201a is committed with no pending/maintenance gate. DB plus API/notification/subscription/report-export are active and enabled; Web/API/internal-ready return200 and public health404. All68 preexisting running services are preserved, with73 running afterward; an outside-server Node client received HTTP200 and actual HTML. See [deployment receipt](<docs/quality/evidence/batch-round-169/169-http-deployment.json>) and [verification receipt](<docs/quality/evidence/batch-round-169/169-http-verification.json>).

PG18.6 uses loopback18432, SSL off and SCRAM; separate runtime/migrator identities have no elevated privileges, all137 migration names/hashes match and pg_trgm is available. Administrator creation/password validation succeeded; next is **mfa_enroll, not enrolled yet**. No password was printed and no production dev-seed was used.

Repair9 seals2878 sources: release88pass/4native-Linux skips, bootstrap38pass and platform checks pass. Repair8's three Go binaries/Web/runtime build inputs remain unchanged. The first bootstrap failed on an incorrectly loaded PG lib14 after creating five OS users but before DB initialization. A new isolated lib18 tool copy and owned psql launcher preserved original binaries/modes, followed by an exact manually reviewed phase continuation; this was not one successful first apply.

No TLS/CA/HTTPS and no existing-path permission changes: root0777, old PG tools0700, PG14/80/443/unrelated services remain. HTTP has no transport confidentiality; user-configured CF later must explicitly update public/allowed origins, not blindly trust proxy headers. All23 formal packages remain open/eight source Skills draft, broker off on249, unconfigured cloud/TG/model off, Android deferred. Implementation and actual deployment evidence are committed and pushed as `d2a6f6f` with the user-authorized carzygod identity; full business acceptance is not claimed. [HTTP runbook](<docs/operations/08-http-local-server.md>).

### 170优化评估／Optimization proposal（未实施）

已基于当前源码、四个领域独立只读审查及9次有界匿名HTTP观察形成[全面优化方案](<docs/development/170-comprehensive-optimization-plan.md>)和[34项结构化清单](<docs/development/170-optimization-backlog.json>)，覆盖全部23有效GAP；建议先修6项确定性问题，再建立观测、正规化交付并按实验调优。99处证据引用、依赖DAG与正反GAP映射已核对。本轮只交付方案，未改应用／线上参数、未实测业务p95，不改变169已部署版本。

The [optimization proposal](<docs/development/170-comprehensive-optimization-plan.md>) contains34 evidence-linked items,23 active-gap mappings, six first-batch fixes and five delivery waves. This is a reviewed plan, not implemented optimization or a new application release; production settings and169 artifacts are unchanged.

### Earlier pre-deployment waves and HTTPS designs below are historical


> **补充C169-07已完成本机验证：** repair6封存2876份源码，六个受影响原生PG18.6顶层组／30条结果通过，隔离集群已关闭。准确批准session只用于模板初始化，保留AI审计、后续run和旧无files／人工行为。当前包`r-e83b85516908089bd0c654a9`（137迁移／806文件）已构建验包；下文repair5统计与包保留历史口径，见[补充记录](<docs/development/169-project-plan-followup.md>)。部署、提交和推送仍未完成。

## 增量169：确认源码本机验证，部署暂停（partial）

六类确认代码／消费者／夹具／工具已补齐：项目模板有界TXT／Markdown与四端初始化、受签批独立Skill候选、可信broker受管路径／五工具闭包、IP-SAN HTTPS高端口／前向修复、root首装及文档漂移。2873份源码按initial／repair1–5封存后统一检查、集中修复，仅复测受影响输入。

实际本机：Web **552**、移动 **554＋新增14**、运行器 **77**／Skill packing **8**；类型及Web／微信／抖音构建通过。Windows真实隔离PG18.6的HTTP85＋unit14合并latest **99**全通过（非全部重跑）；发布 **69pass／4原生Linux跳过**、bootstrap24、wave6、runner8。最终服务器包构建及独立验包通过：schema137／806文件、r-c2f2fccde9c6468ba419fe26；[最终回执](<docs/quality/evidence/batch-round-169/169-final-verification.json>)给出准确来源／摘要及限制。

**Local-server未启应用、未初始化数据库或CA。** 仅安装Node22.23.4／Go1.27.3／PG18.6，pg_trgm未确认；本机.ops/private的OS ACL拒绝导致部署暂停，须用户恢复权限，不绕过。旧PG14／80／443不动；broker最低255不放宽，systemd249及无配置cloud／TG／model不启用。浏览器daemon受JobObject限制未启动，**无截图／录屏／GIF**；合成组件SSR不是交互业务证据。

[设计与使用](<docs/development/169-batch-functional-closure.md>) · [23项审查](<docs/development/169-audit/README.md>) · [正式余项](<docs/delivery/05-functional-closure-169.md>) · [本机结果／失败／阻断](<docs/quality/169-batch-functional-verification.md>)。23正式包仍open、八源码Skill仍draft；Android JS／新APK延期，九冻结／APK164固定163／129，PG100／原API及五项exclude不变。任意Office编辑和未知对象猜删不新增。

## Increment169: local verification complete for confirmed code; deployment paused (partial)

The six confirmed application/consumer/fixture/tool classes are implemented, with2873 sources sealed before unified checks and separate initial/repair1–5 failure/repair waves. Bounded TXT/Markdown project templates, four-client initialization, signed independent Skill artifacts, trusted broker paths/five release tools, IP-SAN HTTPS/high ports/forward repair and root infrastructure preparation retain ordinary authorization.

Actual local results: Web **552**, shared mobile **554＋14**, runtime **77**, Skill packing **8**; workspace types and Web/WeChat/Douyin builds pass. Windows nativePG18.6 HTTP85＋unit14 gives **99 latest all-pass records**, not an all-tests replay. Release **69pass／4native-Linux skips**, bootstrap24, wave6, runner8. Final build and independent inspection pass: schema137／806files, r-c2f2fccde9c6468ba419fe26; [exact final receipt](<docs/quality/evidence/batch-round-169/169-final-verification.json>).

**Local-server has no new application startup, DB initialization or CA preparation.** Only Node22.23.4/Go1.27.3/PG18.6 tools were installed; pg_trgm is unconfirmed. OS ACL denial on local .ops/private credential staging pauses deployment until user permission restoration; no bypass. ExistingPG14/80/443 remain unchanged; broker>=255 stays disabled on249 and unconfigured cloud/TG/model services remain off. Agent Window failed under JobObject before tabs or media: **no screenshots/recordings/GIFs**; synthetic SSR is not interactive acceptance.

[Design](<docs/development/169-batch-functional-closure.md>) · [All23 audits](<docs/development/169-audit/README.md>) · [Remaining formal packages](<docs/delivery/05-functional-closure-169.md>) · [Results/failures/limits](<docs/quality/169-batch-functional-verification.md>). All23 formal packages stay open, eight source Skills draft; Android JS/newAPK deferred, nine freezes/APK164 retained163/129, PG100/originalAPI and five exclusions unchanged.


### 上轮168实际结果（历史保留，非169重跑） / Retained168 results, not169 execution

本轮统一检查已通过：原生 **13组／79记录**、Web **534**、共享移动端 **559**、运行器 **66**、批次门禁 **6**、受控发布 **45**、来源核对 **16**；Web／微信／抖音构建及Web 5项／H5 6项实际页面通过。已补 **9张截图、2段录屏、4个GIF**；当前服务器包schema136／803文件。JVM167、九个冻结版本及APK164明确复用。

## 增量168 / Increment168 — 全编号代码批次与功能闭环

已对全部23个有效编号逐项审查并完成9份独立反证；12项确认代码任务及初始计划中的相关调用方、前置用例和采集工具完成后，才封存首批2843份源码并统一检查。后续按批次收集失败、集中修复，仅复测受影响输入。[每轮开发约定](docs/development/00-batch-development-policy.md)已固定这一顺序。

新增共享移动端任务看板／基本时间线；合同准确履约节点的任务关联、跨范围人工确认和不可变撤销历史；重发邀请后停用、角色决策及通知／秘书／状态读取的原会话检查；微信普通附件／照片和抖音照片的有界上传来源，复用完整上传、扫描、提升及人工提交；部署专用的首次双存储初始化、秘书配置安装，以及版本化外部评测资料的登记与查阅。

使用：项目任务列表切换“任务呈现方式”；合同节点展开关联任务后选择准确当前任务，核对范围差异并以最近本人MFA提交；小程序上传工作区选择不超过20 MiB的普通来源，大文件仍由Web／Android承担；管理员在秘书运行配置中读取准确发布台账，分别核对真实运行与外部评测。首次存储及秘书安装遵守[部署操作指南](docs/operations/05-initial-storage-and-agent-install.md)，由迁移身份读取私有配置，普通应用账号无权初始化。

[开发与使用细节](docs/development/168-batch-functional-closure.md) · [23编号未完成表](docs/delivery/05-functional-closure-168.md) · [统一检查与边界](docs/quality/168-batch-functional-verification.md) · [截图、录屏和GIF](docs/media/batch-round-168/README.md)。源码升级至schema136；开发PG100/API保持原样，九个冻结版本及APK164仍固定业务163/schema129。Android JS／新APK延期；全部23项正式工作包和8项draft Skill保持开放，真实配置由用户后续提供。

## Increment168 — complete numbered code wave and functional closure

Review all23 active packages, retain nine independent refutations, then finish all12 confirmed application/consumer/fixture/tool tasks before freezing the first2843 raw source files and starting unified checks. Collect each batch's failures before a combined repair; replay only affected consumers. The [development agreement](docs/development/00-batch-development-policy.md) makes this order permanent.

Add shared mobile task boards/basic timelines; exact contract-milestone task links with human cross-scope review and immutable revocation history; original-session checks for role decisions, notification/secretary/status reads and disabling a user after invitation reissue; bounded ordinary miniapp upload sources; deployment-only initial dual-storage provisioning/profile installation; and separately versioned external assessment evidence.

Use the task-list view selector; expand a contract milestone's task links and confirm the exact current task/scope with recent personal MFA; select ordinary sources up to20 MiB in the miniapp upload workspace; inspect versioned assessment results in the secretary runtime release ledger. WeChat offers ordinary message files/photos, Douyin photos; Web/Android retain large-file handling. Uploads still require scanning, promotion and explicit human commit. Operators use the [private deployment guide](docs/operations/05-initial-storage-and-agent-install.md); ordinary application accounts cannot initialize storage or install profiles.

[Implementation and usage](docs/development/168-batch-functional-closure.md) · [All23 remaining packages](docs/delivery/05-functional-closure-168.md) · [Unified verification and limits](docs/quality/168-batch-functional-verification.md) · [Screenshots, recordings and GIFs](docs/media/batch-round-168/README.md). Source schema136 follows nine unchanged freezes; developmentPG100/API and APK164/business163/schema129 remain retained. Android JS/newAPK stay deferred. All23 formal packages and eight draft Skills remain open; the user will provide real configuration later.

增量167当时结果：Web **531**、共享移动端 **555**、原生HTTP/PG **5组/21记录**、受控发布 **45**、纯JVM **8**，选定构建及Web/H5操作通过；首次失败与精确修复均保留。[验证与边界](docs/quality/167-batch-functional-verification.md)。

## 增量167 / Increment167 — 整批邀请、上传与部署闭环

本轮先盘点全部23个编号及未定事项，完成5处确认的代码缺口、四端相关消费端、前置用例与验证工具后，再整批封存、统一测试和集中修复。新增同一成员的过期邀请重发和原会话复核；Web/Android改用有界流式全文件来源摘要，服务器终验与原件绑定；受控发布补齐原件清理服务及独立控制器的全部四个Python依赖。

使用：Web「成员与授权 → 查看邀请 → 重新签发邀请」；共享移动端「我的工作空间 → 管理成员与邀请」。邀请码默认隐藏，管理员核对当前版本、原因和最近MFA后重发，旧码立即失效。旧抽样上传需取消后重新创建完整校验上传。普通部署升级至schema133；开发PG100/API保持原样。新Android JS/APK延期，APK164与九个冻结版本仍固定业务163/schema129。

[设计和使用](docs/development/167-batch-functional-closure.md) · [23编号当前余项](docs/delivery/05-functional-closure-167.md) · [验证结果](docs/quality/167-batch-functional-verification.md) · [媒体](docs/media/batch-round-167/README.md)。真实配置由用户后续提供；八项Skill仍draft，23项正式工作包开放。本文段的执行结果以链接记录为准，尚未执行不写为通过。

This round completes the whole declared application, consumer, fixture and tool wave before validation. It adds same-user invitation reissue with current-session checks, streaming full-source upload identity on Web/Android plus independent server verification, and the missing controlled cleanup service / installed Python dependency closure. Review the [design](docs/development/167-batch-functional-closure.md), [remaining23 packages](docs/delivery/05-functional-closure-167.md), [actual checks](docs/quality/167-batch-functional-verification.md) and [media](docs/media/batch-round-167/README.md). Schema133 is post-freeze development; nine frozen releases/APK164 remain163/129. Actual configuration, formal acceptance and all eight draft Skills stay open.

## 增量166 / Increment166 — complete code wave

本轮按“全部代码、用例和工具完成→整轮封存→统一测试→集中修复”推进。新增订阅当地日期结项核查、TG预授权任务完整通知及授权失效停止、独立原生监控工程、个人TG受控发布与私密配置文件。实际验证结果见[整轮说明](docs/development/166-batch-functional-closure.md)、[验证记录](docs/quality/166-batch-functional-verification.md)；[独立监控](docs/operations/26-independent-monitoring.md)、[TG部署](docs/operations/27-telegram-controlled-release.md)说明配置与使用逻辑。

All seven declared code/fixture/tool tasks precede unified checks. Subscription-local closeout, exact authorized TG grant notices, independent monitoring and private Telegram service credentials are one complete source wave. All23 formal packages remain open; nine freezes and APK164/business163/schema129 are retained. Actual server/cloud/model/Bot/platform/signing configuration remains deferred.


**当前main165整批代码 / 所选统一检查通过**

订阅提醒使用账期固定规则，重估后立即排队新版本任务；Web／共享移动提醒历史显示准确版本，移动补充协议提供主合同阅读入口。每轮先完成全部声明代码与前置用例，再统一测试、集中修复。

使用入口：**订阅 → 提醒与投递记录**；**补充协议 → 查看主合同**。部署main165时须普通升级至schema130；开发PG100/API保持原样。已冻结rc.9／APK164仍是业务163/schema129，不包含本轮代码；23项正式工作包、八项draft Skills继续开放。

[整批设计](docs/development/165-batch-functional-closure.md) · [23项编号处置](docs/delivery/05-functional-closure-165.md) · [统一检查](docs/quality/165-batch-functional-verification.md) · [截图／MP4／GIF](docs/media/batch-round-165/README.md)

统一结果：原生三个业务族36条结果、Web527、共享移动553、类型及Web／微信／抖音构建通过；当前Web／H5实际页面各两项检查通过，已补截图、MP4和GIF。运行时66项为163原证据，本轮没有重跑或新Android构建。 两项采集后交付工具修正及原失败另列于统一检查，应用和媒体字节保持匹配。

Main165 fixes pinned reminder rules, version-aware immediate queueing and mobile parent navigation. The whole code wave preceded unified checks: native3/36, Web527, shared mobile553, Web/WeChat/Douyin builds and both actual UI/API captures pass. Runtime66 is retained; rc.9/APK164 remains business163/schema129.

**当前冻结 v0.1.0-rc.9 / Matching release164**

当前同版包含业务155–163，固定源码`c727398`、schema129；服务器／Web／秘书运行时、微信／抖音和新Android开发APK均已构建。完整源码、全部历史媒体两分卷、SHA256和重组工具一并交付；八个旧冻结保持不变。

[下载、校验与使用](docs/releases/v0.1.0-rc.9/README.md) · [发版设计](docs/development/164-frozen-release-delivery.md) · [实际检查／保留失败](docs/quality/164-frozen-release-verification.md) · [23项编号处置](docs/delivery/05-functional-closure-163.md) · [本版业务源码对应截图／MP4／GIF](docs/media/batch-round-163/README.md)

本次新产物检查与163业务证据保留明确分开；Android实际打包为开发签名，28 JVM XML为真实UP-TO-DATE结果。首个过时20页面断言保留，修正后21页面全在实际图中。真实配置仍按用户要求后续提供，开发PG100／API不变，全部23正式包与八项draft Skills保持开放。

后续每轮固定执行：全部编号代码／接口／四端消费者／用例先完成并封存 → 统一检查 → 汇总失败并集中修复 → 仅重跑受影响检查 → 文档与Git同步。未提供的配置／制度单列，不虚构规则或验收通过；不重启逐模块调测发版循环。

前一业务轮次 / Previous business wave

**当前增量163 / Current increment163**

本轮C01–C07代码先全部完成并封存，再统一检查、汇总失败并集中修复。全部23项正式工作包仍开放（14P0／9P1），八项Skill仍draft；配置与公司制度待提供的部分继续明确列出。

| 编号 | 本轮功能 |
| --- | --- |
| C01–C02 | 秘书文件新建／修改与异步上传、扫描、晋级绑定原登录；退出／到期后停止，另一登录只能读取历史或明确新建恢复。四端显示准确授权状态，L1不新增MFA。 |
| C03 | 固定执行、目录整理和通知结果使用准确运行、意图摘要与普通回执入口；转移后的旧范围仅保留最小身份。 |
| C04 | 归档附件固定文件版本；复制运维入口固定文件／版本／副本，修复移动地址。 |
| C05–C07 | 前置用例、统一检查、媒体记录、全部编号处置及当前同版冻结164工程。 |

使用时在本人秘书会话明确选择文件或目录；原登录失效后不要继续旧任务，按准确草稿明确发起新恢复。普通归档与副本入口仍核对当前权限，不回落到最新版本。详见[实现和使用](docs/development/163-batch-functional-closure.md)、[23项编号](docs/delivery/05-functional-closure-163.md)、[实际验证](docs/quality/163-batch-functional-verification.md)。

163为冻结后源码，schema129；同版rc.9由[164交付流程](docs/development/164-frozen-release-delivery.md)在验证后构建。此前rc.8／APK154仍business153／schema113，八个旧冻结保持不变。真实配置后续提供，开发PG100／现有API不升级；不新增真机、网络性能、历史迁移／容灾或AI费用控制门槛。

本轮实际检查 / Executed: Web527 · shared mobile553 · runtime66 · native10 test entries +1 package; [screenshots / MP4 / GIF](docs/media/batch-round-163/README.md)。完整回归、真实接入和正式签名验收保持开放。

此前增量记录 / Earlier increments

**当前开发增量162 / Current development increment162**

本轮先完成C01–C06全部声明源码、接口、迁移、四端入口、运行器与用例，再统一检查和集中修复。全部23项正式工作包仍开放（14P0／9P1），八项Skill仍draft。详见[整轮实现与使用](docs/development/162-batch-functional-closure.md)、[23项编号清单](docs/delivery/05-functional-closure-162.md)和[本轮证据](docs/quality/162-batch-functional-verification.md)。

| 编号 / ID | 具体能力 / Capability |
|---|---|
| C01 | 全部16项既有准确项目操作的一次性TG预授权 / All16 existing exact project mutations |
| C02 | 本人完整分页清单、准确依据失效与普通取消 / Owner inventory, invalidation and cancellation |
| C03 | MCP／运行器／原生配置目录及接口同步 / Consistent controlled tool catalogs and contracts |
| C04 | Web、微信、抖音、Android共享入口与准确结果导航 / Four-client grant and result entry |
| C05 | 原生HTTP／PG、客户端与运行器用例及真实像素留证 / Source-bound checks and synthetic media |
| C06 | 全23编号处置、旧冻结／证据保留及双语说明 / Complete register and delivery boundaries |

使用：在本人项目秘书会话核对一项完整指令 → 选择准确原群／话题／绑定并确认近期MFA → 建立一次性授权 → 本人在原群发送固定触发 → 独立查阅实际业务回执。TG页面的“我的固定预授权”可分页查阅、确认失效、取消未触发执行及查看准确结果。查询不触发执行；触发已使用、业务完成与原群结果披露分别呈现。

Create a grant only after reviewing one complete project instruction, its exact group/topic, own binding and recent MFA. The original employee triggers it in that group; each tool call rechecks the fixed input and current authority. The personal TG inventory provides complete pagination, invalidation, ordinary cancellation and exact result links. Deliverable submission still requires independent human acceptance; other seven Skills keep the existing owner portal handoff. Group disclosure remains a separate review.

本轮统一检查：原生31测试结果、Web522、共享移动550（240＋308＋2）、运行器66及八包目录均通过；类型、Web和两小程序构建通过。增量161的4项附加移动契约结果保留、未重跑。Web／H5媒体仅证明所录合成流程。

页面复核后补齐Web香港到期时分秒，仅重跑类型／Web构建和受影响录制；其余结果保留准确原输入。[当前截图／MP4／GIF与保留首录](docs/media/batch-round-162/README.md)。

Current media: [Web recording](docs/media/batch-round-162/batch-round-162-functional-wave-web-time/screen-recording.mp4), [Web interaction GIF](docs/media/batch-round-162/batch-round-162-functional-wave-web-time/interaction.gif), [shared-mobile recording](docs/media/batch-round-162/batch-round-162-functional-wave-mobile-initial/screen-recording.mp4) and [mobile interaction GIF](docs/media/batch-round-162/batch-round-162-functional-wave-mobile-initial/interaction.gif). The late timestamp repair repeats only affected Web checks; unaffected results remain source-bound retained evidence.

普通升级追加128；部署配置须核对新TG工具目录与全部八包摘要，现有配置不会自动启用。保留八个冻结版本；**rc.8／APK154仍为业务153／schema113**，不含155–162。真实服务器／云／模型／Bot／平台资料由用户后续提供，正式接入与发布验收继续开放。本轮无新APK、无正式签名或实际Linux部署认定。

Normal schema128 is an append-only source upgrade. All eight frozen releases and prior proof/media bytes remain immutable. This source increment does not establish real model/Bot/cloud/platform/production acceptance. [Usage and evidence limits](docs/development/162-batch-functional-closure.md).


**保留增量161 / Retained increment161**

已将“全部代码先完成，再统一测试、集中修复”写入仓库约束。本轮C01–C08的应用、接口、升级、四端调用、运行器、Skill及用例均先整批完成并记录，再开始统一检查。后续每轮同样执行；不能将逐模块调测或单模块发布作为一轮交付。

| 编号 / ID | 新增能力 / Added capability |
|---|---|
| C01 | 任务参与人、完成／受阻资料及四组完整任务队列 / Participants, completion/block metadata and four complete task inventories |
| C02 | Web父任务、里程碑及前置任务完整分页选择 / Complete paginated Web task associations |
| C03 | 共享移动端历史内容恢复、Android扫描操作及独立例外复核 / Shared-mobile history restore, Android scan commands and independent waiver review |
| C04 | 仓库外私有正式Android签名、递增版本、APK+AAB核对入口 / Private formal-signing, increasing-version and APK+AAB inspection entry |
| C05 | 本人一次性固定TG任务字段更新授权 / Owner-bound one-use fixed TG task update |
| C06 | 秘书执行已由人工核对的普通文件范围计划 / Secretary execution of an exact human-reviewed ordinary file-scope plan |
| C07 | 本人选定已完成结果片段的原群通知队列 / Original-group queueing of an explicitly selected completed-result fragment |
| C08 | 普通约束、接口、运行器及八项draft Skill同步 / Matching contracts, constraints, runtime and eight draft Skills |

使用：从工作台选择任务完整队列，进入准确业务核对版本后明确提交。恢复历史内容须先复制与校验，再由本人提交新版本。TG写授权在本人私人会话核对固定`update_task`内容及群／绑定版本，近期MFA确认后，使用生成的原群指令触发；其他七类仍走人工入口。范围转移先由人工建立普通计划，秘书只能执行该固定计划，执行即使旧授权失效。原群通知须明确选定结果片段；入队不代表送达。

本轮单测证据：Web520、移动端548＋4＝552、运行器66；已执行与保留复用分别记录。 Selected unit evidence: Web520, mobile548+4=552, runtime66; execution and retained reuse remain separate.

The complete C01–C08 application, contracts, migrations, clients, runtime, Skills and fixture wave is recorded before any test. Unified checks preserve initial failures; grouped repairs repeat only affected checks. Tasks use ordinary current-version commands. Historical restoration copies and verifies before a separate human commit. Direct TG writes currently support one fixed `update_task`, triggered by the original bound person in the exact original group after a recent-MFA portal authorization. Scope transfers use an existing reviewed ordinary plan and immediately invalidate old authority. A fixed original-group disclosure queues a selected completed-result fragment; its queue receipt does not claim delivery.

当前源码目标schema127，新增普通升级124–127。schema123后执行124–127；冻结schema113后执行114–127；schema100后执行101–127。DevelopmentPG100及原API保持原状。八个历史冻结标签及其产物保持不可变；rc.8／APK154仍为business153/schema113，不含155–161。本轮不新建APK、不重试Android JS构建；正式签名入口不代表已有签名密钥或正式产物。

Current source targets schema127. Apply124–127 after schema123,114–127 after frozen113, or101–127 after100 before running this server. DevelopmentPG100/API and all eight frozen releases remain unchanged. rc.8/APK154 remain business153/schema113 and exclude155–161. No new APK or Android JS build is claimed. All23 work packages and eight draft Skills remain open; company decisions, unsupported wider features and real server/cloud/model/Bot/platform/signing configuration remain explicit.

[本轮完整设计与使用 / Design and usage](docs/development/161-batch-functional-closure.md) · [23项编号清单 /23 numbered packages](docs/delivery/05-functional-closure-161.md) · [验证与保留失败 / Checks and retained failures](docs/quality/161-batch-functional-verification.md) · [实际截图／录屏／GIF / Actual media](docs/media/batch-round-161/README.md)

---

**历史增量160 / Historical increment160**

本轮C01–C06代码及用例先整批完成，再统一检查与集中修复。新增外币退款原本金结项、已知终态上传的独立元数据观察、九类完整待办分页、共享移动端人工资料整理，以及合同签署／生效／结项、采购订单／验收／退货／差异重审／完成、报销实际结清与商业历史入口。

使用：从工作台打开“完整列表”查阅所有当前授权事项 → 进入对应业务 → 核对准确修订及完整依据 → 本人验证并明确提交 → 查阅不可变业务回执。采购差异获批后仍须另行启用；费用、实际现金和审批各自记录。文件观察只读已知位置，全部来源核实后重新起算保留期，清理仍独立批准。

The entire C01–C06 implementation and fixture wave precedes unified checks and concentrated repairs. This increment adds original-principal refund closeout, exact known-terminal-upload observations, nine complete authorized work inventories, shared-mobile organization planning, and ordinary contract/purchase execution with claim settlement/history. Fixed revisions, human MFA, independent approvals and immutable receipts apply; reading work does not complete it. An observed object is not proof of byte validation or permission to delete.

Current source targets schema123. This increment adds migrations122–123. Apply122–123 after schema121,114–123 after frozen schema113, or101–123 after schema100; do not point the new server at an unupgraded database. DevelopmentPG100/API stay unchanged; all8 frozen releases remain fixed at their original sources. rc.8/APK154 stay business153/schema113 and exclude155–160. No new APK or Android JS retry.23 packages and8 draft Skills remain open; real cloud/model/TG/platform/server configuration remains deferred.

详见 / See [方案与使用流程](docs/development/160-batch-functional-closure.md), [全部23项编号](docs/delivery/05-functional-closure-160.md), [本轮实际验证](docs/quality/160-batch-functional-verification.md), [截图／录屏／GIF](docs/media/batch-round-160/README.md).

本轮实际检查：Web **520**、共享移动 **548＋18＝566**；Web／微信／抖音构建通过。后端保留10套不受第二批SQL修复影响的85条通过记录，受影响HEAD套件当前5条结果全部通过；运行器64及8包目录检查从本轮首批明确复用。实际Web2项／移动H5 4项检查与6张截图、2段录屏及对应GIF见本轮素材。

Current evidence: Web **520**, shared mobile **566** and Web/WeChat/Douyin builds pass. Preserve85 unaffected native test records with exact source reconstruction; the affected current HEAD suite has5 passing result records. Runtime64/catalog results remain explicitly retained from the initial attempt. Actual Web2/H5 4 navigation/form checks, six screenshots and two recordings/GIF sets are source-bound; no new APK or full-goal acceptance.


![本轮完整待办演示 / Current authorized inventory](docs/media/batch-round-160/batch-round-160-functional-wave-web-capture-2/interaction.gif)

**增量159历史说明 / Retained increment159 notes**

先完成整批C01–C06代码和用例，再统一测试、集中修复。新增四类业务完整表单准备，以及秘书按本人固定的原版本、全部商业资料和附件引用修订合同／采购／报销／订阅草稿。跨项目或分类须独立确认目标范围；执行核对原会话近期MFA和当前权限。预览不保存业务，成功须有普通原子新修订回执；审批、生效和资金动作独立办理。

使用：私人会话选择OA助手 → 整理完整新建或选择现有草稿 → 核对全部规范化资料／前后变化 → 明确加入请求 → 本人发送授权 → 核对真实业务新修订并继续办理。Web和微信／抖音／Android共享源码同步，目标schema121；oa-assist1.6.0为L2且仍draft，全部8项Skill保持draft。

详见[设计与使用](docs/development/159-batch-functional-closure.md)、[编号23项差异](docs/delivery/05-functional-closure-159.md)、[本轮实际验证与保留失败](docs/quality/159-batch-functional-verification.md)及[本轮截图／录屏／GIF](docs/media/batch-round-159/README.md)。全部8个冻结版与旧证据保持固定；**rc.8／APK154仍153／113，不含155–159**。开发PG100和现有API不升级，无新APK；158 Android JS超时保留并延期。真实配置后续提供，23包和正式验收继续开放。

Complete the entire C01–C06 implementation/fixture wave before unified testing and batch repairs. Four complete ordinary editors now prepare fixed creation or exact existing-draft revisions, including all commercial fields and pinned evidence. Cross-project/classification changes require separate exact-scope acknowledgement; execution rechecks the original human MFA session, current authority and references. Preparation does not save business data. Only a real ordinary atomic revision receipt establishes success; approval, activation, expense and cash remain independent.

Use a private OA conversation → prepare a full new draft or select an existing one → review every normalized field/change → explicitly attach the fixed intent → authorize the run → inspect the real ordinary revision. Web and shared WeChat/Douyin/Android source target schema121. oa-assist1.6.0 is L2 and remains draft; all8 Skills and all23 acceptance packages stay open.

See [workflow and design](docs/development/159-batch-functional-closure.md), [numbered remaining work](docs/delivery/05-functional-closure-159.md), [actual evidence and retained failures](docs/quality/159-batch-functional-verification.md) and [current media](docs/media/batch-round-159/README.md). All8 freezes remain fixed; **rc.8/APK154 are still business153/schema113 and exclude155–159**. DevelopmentPG100/API stay unchanged. No new APK; the failed158 Android JS indexing attempt is retained/deferred. Real configuration remains deferred by the user.

当前统一检查：Web509、共享移动548＋14＝562、运行器64及Web／微信／抖音构建通过；后端新159夹具8条结果，另3套50条通过结果明确保留。Current checks: Web509, shared mobile562, runtime64; Web/WeChat/Douyin builds pass. Native159 has8 current result records;50 unaffected selected records are explicitly retained.

**以下为历史增量记录 / Prior increment history**

158：[6张当前截图／4段实际录屏／4个截图导览GIF · Current screenshots, recordings and tours](docs/media/batch-round-158/README.md)。

**当前开发增量158 / Current development increment158**

本轮先完成C01–C06全部代码与测试用例，再统一检查和集中调试：新增DOCX合同正文准确采纳、固定汇率版本的独立汇兑差额台账、秘书创建合同／采购／报销／订阅普通草稿，以及原件已完成历史清理后的已知文字派生资料观察与清理。Web、微信、抖音和Android共享源码同步，目标数据库结构120。

使用顺序：本人固定范围与资料 → 秘书或普通页面执行准确命令 → 核对真实业务回执 → 分别送审、履行及记账。汇兑登记、合同正文采用和资料清理均需独立人工核对与近期MFA；草稿不代表审批通过或实际付款。详见[本轮方案与使用](docs/development/158-batch-functional-closure.md)和[完整23项差异](docs/delivery/05-functional-closure-158.md)。

全部8个Skill仍为draft（file-update1.7.0／oa-assist1.5.0）；真实资料后续提供。8个旧冻结tag与全部历史证据保留；**rc.8／APK154固定业务153／结构113，不含155–158**。本轮源码／客户端构建不等于新APK或生产验收。当前验证的实际范围、失败与修复见[统一验证说明](docs/quality/158-batch-functional-verification.md)。

**Current development increment158**

The complete C01–C06 code/fixture wave precedes unified checks and batch repairs. This round adds exact DOCX contract-body adoption, independent FX-difference journals pinned to published quote versions, secretary creation of fixed ordinary contract/purchase/claim/subscription drafts, and observed cleanup of known derived DB text after historical-original purge. Web and shared WeChat/Douyin/Android sources target schema120.

Usage: select exact human scope/data → execute an ordinary command → verify its real receipt → independently review, submit, fulfill and account. FX journals, contract-body adoption and cleanup require explicit human review and recent MFA. A saved draft does not establish approval or cash. See the [implementation and workflow guide](docs/development/158-batch-functional-closure.md), [all23 remaining packages](docs/delivery/05-functional-closure-158.md) and [unified evidence/boundaries](docs/quality/158-batch-functional-verification.md).

All8 Skills remain draft, including file-update1.7.0 and oa-assist1.5.0. Real configuration remains deferred by the user. Eight frozen tags and historical evidence remain unchanged; **rc.8/APK154 is business153/schema113 and excludes155–158**. Current source/client builds are not a new APK or production acceptance.

以下157结果为保留的上轮证据 / The following157 results are retained earlier evidence.

本轮统一客户端检查：Web **494**；共享移动 **548 + 7 = 555**（常规脚本两组240／308，加本轮7项）；运行器 **60**。Web／微信／抖音构建及Windows兼容流程Android JS构建通过，后者核对194个当前应用模块；原中止构建保留为失败记录。后台、实际页面及完整边界以157核验文档为准。

**增量157 · 整批功能开发与统一调试 / Batch functional implementation**

按全部23编号先完成本轮功能代码，再统一检查和集中修复。新增准确原件Office更新／恢复、Skill发布与暂停台账、秘书草稿永久放弃恢复及已知对象清理、TG八类请求转门户本人授权，以及准确结果片段独立审核回群。Web／微信／抖音／Android共享源码同步；file-update **1.6.0 draft**，全部八项Skill仍待真实评估。

源码157目标结构117；**rc.8／开发APK154仍固定业务153／结构113，不含155–157**。八个旧冻结版不动，不将源码／JS构建视为新APK或生产发布。23个整体工作包、真实服务配置与正式验收继续开放；资料按用户答复后续提供。

English: Complete the whole declared code wave before unified checks and debugging. Exact Office edits, human Skill release decisions, stopped-draft recovery abandonment, portal-authorized TG tasks and separately reviewed original-group results share ordinary authorization and immutable receipts. All eight Skills remain drafts; source157/schema117 is separate from immutable rc.8/APK154/business153/schema113.

[方案与使用 / Design and use](docs/development/157-batch-functional-closure.md) · [本轮验证 / Checks](docs/quality/157-batch-verification.md) · [全部23项 / Remaining work](docs/delivery/05-functional-closure-157.md)

[本轮截图、无声录屏与 GIF / Screenshots, silent recordings and GIFs](docs/media/batch-round-157/README.md)

![157 实际页面截图导览 / Actual UI screenshot tour](docs/media/batch-round-157/batch-round-157-office-current-3/screenshot-tour.gif)

上图为合成数据的真实页面截图导览，每张停留2秒；连续页面采集见画廊中的 MP4。 / This GIF shows actual synthetic-data screenshots for 2 seconds each; timed screen recordings are linked in the gallery.

以下156及更早内容保留各自版本上下文。 / Earlier entries retain their original version context.


**增量156 · 秘书新建 Word／Excel／PPT / Post-freeze source update**

会话可固定目录、文件名和格式，由秘书生成真实 DOCX／XLSX／PPTX，沿用授权、草稿校验、扫描和正式第一版提交；回执直接进入准确文件版本。支持固定配方恢复，复杂既有Office更新继续待完成。Web／微信／抖音／Android共享源码同步，file-update **1.5.0 draft**；八项Skill仍未正式验收。

本轮原生38条选定结果、Web7／共享移动4、当前运行器60项与五项实际Web操作通过，类型及Web／两小程序本地构建通过。真实模型／云和生产验收仍开放，资料后续提供。**源码156不在rc.8／开发APK154内，冻结版仍固定业务153／结构113；没有新APK或新冻结版。** 23个整体工作包继续开放。

English: Exact-scope Office creation now produces real binaries through the existing authorization, scan and commit path. Exact recipe recovery and formal version links are included. All eight Skills remain drafts. Source156 is separate from frozen rc.8/APK154/business153; real Codex/cloud and full production acceptance remain open.

[设计与使用 / Design and use](docs/development/156-agent-office-creation.md) · [核验 / Checks](docs/quality/156-agent-office-creation.md) · [全部23项 / All remaining](docs/delivery/05-functional-closure-156.md) · [实际无声MP4](docs/media/videos/agent-office-create-web.mp4) · [六秒截图导览GIF](docs/media/gifs/agent-office-create-web.gif)

以下155及更早内容保留各自版本上下文。 / Earlier entries retain their original version context.


**增量155 · 首页申请与交付跟进 / Post-freeze functional update**

首页新增“我发起的待推进申请”“我负责的待提交交付”“我可核对的已提交交付”。从入口进入原有申请或准确项目交付，执行修改／提交／独立验收后刷新；首页数量随当前业务状态和权限重算，已读或打开不代表完成。Web与微信、抖音、Android共享源码同步；独立验收列表表示当前有权办理，未声明专属分派。

155是rc.8之后的源码更新，没有结构升级，目标仍113；**rc.8与Android开发APK154继续固定业务153，不包含155新首页**。八个既有冻结版及旧证据／媒体保持不变。本轮选定原生11场景＋套件、Web4／共享移动4、实际Web4项通过；扩大回归、移动UI和新APK延期。服务器及外部资料按用户答复后续提供，23个整体工作包仍开放。

English: Three personal followup groups connect the home desk to ordinary OA and exact project-delivery workflows. Complete authorized counts, capped samples and fresh permissions drive visibility; independent acceptance remains a separate human action. Source155 passes focused native/client/Web checks and local Web/miniapp builds. Frozen rc.8/APK154 remain business153/schema113; no new APK, full regression or production acceptance is claimed.

[开发与使用 / Design and use](docs/development/155-business-followups.md) · [核验与延期 / Verification](docs/quality/155-business-followups.md) · [全部23项 / All remaining work](docs/delivery/05-functional-closure-155.md) · [实际演示 GIF](docs/media/gifs/business-followups-web.gif) · [无声录屏 MP4](docs/media/videos/business-followups-web.mp4)

以下154及更早段落保留为各增量历史记录；其中“当前／最新”以当时版本为界。 / Earlier entries retain their original version context.


**增量154 · 同版冻结交付 / Matching frozen delivery · v0.1.0-rc.8**

业务153／结构113已固定，服务器、Web、秘书运行器、微信、抖音和Android开发包使用同一源码；包含本人TG提醒与既有主要业务。五项下载另含完整应用源码／文档及全部演示媒体。七个旧冻结版本、原PG100与API、既有证据和媒体保持不动。

Matching server/Web/runtime, WeChat, Douyin and development Android artifacts now bind business153/schema113, including personal TG notices. Complete application source/docs and all public media are separately downloadable. This internal candidate preserves seven earlier freezes; formal signing, real providers and production acceptance remain open.

[固定下载与使用 / Downloads and use](docs/releases/v0.1.0-rc.8/README.md) · [方案与操作 / Delivery design](docs/development/154-frozen-release-delivery.md) · [核验边界 / Verification](docs/quality/154-frozen-release-verification.md) · [全部23项未完成 / All remaining work](docs/delivery/05-functional-closure-154.md)

先核对SHA256与固定清单，再按原生Linux／持久PG／HTTPS手册正常升级到113。移动包为本地API构建，连接实际服务器前配置真实身份／域名并重建；APK为开发包。真实服务器、云、Codex、TG及平台资料按用户答复后续提供。GitHub Releases网页原API403，当前通过授权SSH源码标签／产物分支交付。

Verify checksums before use. Upgrade normally to113 and rebuild clients with the actual HTTPS API/platform identities. Android signing and actual deployment remain separate. Selected153 business proof and media are retained exactly; fresh154 builds/archive checks do not imply full regression. [Actual Web video](docs/media/videos/notification-telegram-web.mp4) · [Demo GIF](docs/media/gifs/notification-telegram-web.gif).

以下增量段落保留历史来源；其“当前／最新”仅指各自当时版本。当前交付以rc.8固定清单为准。 Earlier sections retain historical provenance; their current/latest wording is scoped to that increment. rc.8 is the current delivery manifest.


**增量153 · 本人 TG 业务提醒 / Personal Telegram notices**

已接通员工主动订阅、十类站内业务通知的私聊提示、不可变回执、未知结果人工核对／重试及明确停用。四端源码同步，站外只显示登录提示；实际服务器和云／模型／TG／平台资料按用户答复后续提供。本轮按加速要求只运行集中检查，记录失败并补齐受影响的实际页面媒体。

Employees explicitly enable personal TG prompts in Notifications after two-way binding and recent MFA. New in-app notices use current recipient/business authorization, fixed external text, bounded attempts and immutable receipts. Unknown outcomes require human review. Turning this supplement off preserves in-app notifications and history. Real server/provider material will be supplied later.

当前main源码结构113，新增内容见[方案与双语使用](docs/development/153-personal-telegram-notifications.md)、[集中核验及延期](docs/quality/153-personal-telegram-notifications.md)、[全部23项剩余工作](docs/delivery/05-functional-closure-153.md)。[冻结rc.7下载](docs/releases/v0.1.0-rc.7/README.md)仍固定业务151／结构112／APK152；该冻结包不包含153，使用153须从当前源码构建并正常升级至113。七个冻结引用及既有素材保持原字节。

Current source/schema113 includes this post-freeze feature. Frozen rc.7 still binds151/schema112 and development APK152; build the current source for153. No new APK, full regression, actual TG delivery or production readiness is claimed. [Current demo GIF](docs/media/gifs/notification-telegram-web.gif) · [Actual viewport video](docs/media/videos/notification-telegram-web.mp4).

[提醒设置截图 / Settings](docs/media/screenshots/notification-telegram-web-settings.png) · [人工核对截图 / Review](docs/media/screenshots/notification-telegram-web-review.png) · [停用与回执 / Disabled and reconciled](docs/media/screenshots/notification-telegram-web-closed.png)

以下保留152及更早的冻结交付记录 / Retained frozen delivery history follows.


**增量152 · 冻结交付 / Frozen delivery · v0.1.0-rc.7**

本轮停止业务扩展，将完整业务151／结构112封为同版服务器、Web、秘书运行器、微信、抖音和Android开发包，另交付完整应用源码／文档、媒体与SHA256。包含准确授权的固定交付修订提交，保留独立人工验收和既有全部业务。六个旧冻结版本保持不动。

All application changes through151 are frozen in matching server, Web, runtime, miniapp and development Android artifacts. Five downloads include complete application source/docs, media and checksums. Selected151 business/runtime/UI proof is retained; fresh152 build/archive inspection is separate. Formal signing, actual external-service integration and production acceptance remain open.

[固定下载与使用 / Downloads and use](docs/releases/v0.1.0-rc.7/README.md) · [全部23项未完成 / All remaining work](docs/delivery/05-functional-closure-152.md) · [核验与延期 / Validation](docs/quality/152-frozen-release-verification.md)

先核对摘要和包内清单，再按原生Linux／持久PG／HTTPS手册配置；旧开发库100保持不动，正常升级目标112。移动包当前指向本地API，正式连接前配置真实身份／域名并重建。GitHub Releases网页此前API403，当前通过已授权SSH标签／产物分支交付，不声称生产已部署。

以下增量段落是历史来源；最新包／源码关系以rc.7固定清单为准。 Earlier increment sections below retain historical provenance; rc.7 is the latest delivery manifest.


**增量151 · 交付修订提交 / Exact deliverable submission**

四端源码新增“选择固定正式文件版本 → 人工逐项授权秘书 → 生成待验收修订”。仅允许固定交付版本、原修订、1–20个附件版本、说明和原因；保留完整旧修订及独立人工验收。无模型执行演示不计真实Codex验收。

Current source adds reviewed, exact deliverable submission across Web and shared mobile. The backend commits one immutable pending revision with audit and idempotent receipts; independent human acceptance remains required. Skill project-update1.9.0 remains draft.

[实现与使用 / Implementation and use](docs/development/151-agent-deliverable-submission.md) · [本轮核验 / Selected checks](docs/quality/151-agent-deliverable-submission.md) · [全部23项待办 / All remaining work](docs/delivery/05-functional-closure-151.md)

当前151／结构112；现有冻结rc.6／开发APK150仍固定149／结构111。下一冻结包在本次收口后生成；本段不声称现有包已包含新功能。

![固定交付审阅 / Fixed submission review](docs/media/screenshots/deliverable-submission-web-review.png)

[实际无声操作 / Silent recording](docs/media/videos/deliverable-submission-web.mp4) · [三张实际截图导览 / Screenshot tour GIF](docs/media/gifs/deliverable-submission-web.gif)


**增量150 · 功能冻结交付 / Frozen functional delivery**

最新冻结[`v0.1.0-rc.6`](docs/releases/v0.1.0-rc.6/README.md)固定业务149／结构111，包含复制失败→人工重试→实际校验恢复通知与准确版本入口。Linux/Web/秘书运行器、微信、抖音、Android开发包已重新构建；完整源码、媒体和校验摘要共五包固定下载。150不再新增业务；原五冻保留。

The latest freeze includes all business149 changes in matching server, Web, miniapps and development APK artifacts. Complete source/docs, media and SHA256 checks are delivered together. Packaging150 retains exact149 business/browser/media proof without replay; formal production integration and signing remain open. No GitHub Releases webpage or production deployment is claimed.

登录后按角色使用项目／OA／财务／文件／秘书／服务状态。复制通知打开准确版本，已读及排队不代表恢复。按[交付／部署](docs/releases/v0.1.0-rc.6/README.md)核对包和内层清单，准备原生Linux／PG／HTTPS；小程序和APK当前是本地API，正式连接前配置真实身份／域名并重建。开发PG100保留，新版结构111须正常升级。

[全部23项待办](docs/delivery/05-functional-closure-150.md) · [准确核验与延期](docs/quality/150-frozen-release-verification.md) · [复制通知使用](docs/development/149-replica-failure-recovery.md)

![保留149实际恢复通知截图 / Retained actual recovery notice](docs/media/screenshots/replica-notifications-web-recovery.png)

[149实际无声操作MP4 · Actual silent recording](docs/media/videos/replica-notifications-web.mp4) · [149截图导览GIF · Screenshot tour](docs/media/gifs/replica-notifications-web.gif)（150原字节复用，未重新录制）。



166验证 / Validation: 原生4族40条结果、发布42、Web527/移动553、7客户端步骤及实际Web/H5通过。All23 formal packages remain open. [Screens / 截图、MP4、GIF](docs/media/README.md) · [Evidence / 失败与源码边界](docs/quality/166-batch-functional-verification.md).

## 增量149 · 文件复制失败／恢复闭环 / Replica failure and recovery

当前源码补齐实际工作器失败→人工重试→字节校验恢复的站内通知。已读和重试排队继续保留处理义务，实际校验成功后才在原线程形成新的未读恢复通知；初次正常复制不产生恢复噪音，延迟事件与撤权继续抑制。Web／微信／抖音／Android共享源码入口可定位准确版本与副本，并按原权限安排人工重试。

Current149 source adds verified recovery deliveries to the existing failure thread and exact-version/replica navigation across Web and shared mobile. Acknowledgement or queue acceptance never proves recovery. Fresh selected checks cover actual HTTP/durablePG/worker execution,5 Web and5 mobile logic cases, current Web/WeChat/Douyin builds and3 actual Web checks with updated screenshots/video/GIF. Full regression, additional mobile UI and a fresh APK are deferred.

最新冻结rc.5／APK148仍固定业务147／结构111，不包含149新通知入口；五冻和原证明保持原字节。原开发PG100／API未动，当前源码结构仍111。真实服务接入、正式签名／平台发布、公司完整验收和八draft Skill保持开放；范围遵循[当前口径](docs/delivery/04-current-scope-and-acceptance.md)，全部23工作包继续编号跟踪。

[使用／开发 · Usage](docs/development/149-replica-failure-recovery.md) · [准确核验 · Evidence](docs/quality/149-replica-notifications-verification.md) · [全部23项 · Remaining](docs/delivery/05-functional-closure-149.md) · [当前冻结下载 · Frozen downloads](docs/releases/v0.1.0-rc.5/README.md)

![复制恢复通知 / Verified recovery notice](docs/media/screenshots/replica-notifications-web-recovery.png)

[实际无声操作MP4 · Actual silent recording](docs/media/videos/replica-notifications-web.mp4) · [三截图导览GIF · Screenshot tour](docs/media/gifs/replica-notifications-web.gif)


## 增量148 · 最新冻结 v0.1.0-rc.5 / Latest frozen delivery

当前功能冻结固定业务147 `4155ce9c19304b8c65f5636e09707a5eba1e21cd`／数据库结构111。四端包已重新构建并包含复制运维台账、详情与人工重试；提供Linux／Web／秘书运行器、两小程序、Android开发安装包、完整应用源码／文档和全部原始截图／MP4／GIF五包及SHA-256。旧四次冻结保持不变，下方旧版本段落为历史记录。

The latest frozen candidate fixes all business source through147/schema111, including the reviewed replica operations console. All current client artifacts are rebuilt. Complete application source and documentation, original demo media and fixed checksummed downloads are delivered together. Packaging148 tools/guides live on main; the source tag/ZIP fix147, and all historical evidence remains in the full Git tag.

使用顺序：核对下载摘要及内层清单，按原生手册准备Linux／持久PG／HTTPS／私有配置，正常应用结构1–111（开发PG100需101–111），激活并核对就绪。Web登录／MFA后按角色处理项目、OA、费用／现金、文件及状态；复制重试须准确依据和明确人工授权。移动端当前为本地API，真实服务使用前配置HTTPS及平台身份并重建；APK为开发签名。原开发PG／API本轮未升级或重启。

Fresh148 packaging includes793 server files,151 miniapp outputs and10 APK checks with185 selected source-map modules. Prior147 business checks/media are retained without replay;28 JVM XML outcomes are cached. Real Linux/PG/OSS＋R2/Codex/TG/platform integration, formal Android release and complete company-rule acceptance remain open in23 work packages; all eight Skills remain draft. Devices, network performance/live120GB specials, historical migration/DR and AI fee controls remain excluded under the [current scope](docs/delivery/04-current-scope-and-acceptance.md).

GitHub Releases网页仍受此前API403限制，本轮未重试；源码标签及五包通过授权SSH交付，以下为固定产物下载，不声称生产部署。

[固定下载／摘要 · Downloads](docs/releases/v0.1.0-rc.5/README.md) · [方案／使用 · Usage](docs/development/148-frozen-release-delivery.md) · [本轮核验／复用 · Checks](docs/quality/148-frozen-release-verification.md) · [全部23项 · Remaining work](docs/delivery/05-functional-closure-148.md)


## 增量146 · 冻结交付 v0.1.0-rc.4 / Frozen delivery

当前功能冻结在业务145／数据库结构110，已包含采购、报销逐明细起草和人工采用。提供重新构建的Linux服务器／Web／秘书运行器、微信／抖音小程序、Android开发APK，以及完整应用源码／文档与原始演示媒体，共五项下载，附准确SHA-256；旧三次冻结保持原样。本轮不新增业务模块。

The latest frozen candidate fixes business source `294bf0509a7c87f63d9c829d5317fe33fb76a6f3` and schema110. All four client artifacts include the current selected OA line workflow. Three selected native HTTP/PG suites pass45 subcases plus3 summaries; actual artifact/source integrity checks are current. Full regression and extra UI recordings are deferred, and earlier145/136/121 evidence retains its original provenance.

使用：核对下载摘要→按原生手册配置Linux／持久PG／HTTPS及私有身份→正常应用结构1–110（既有开发PG100需101–110）→Web登录／MFA→按权限使用项目／任务、OA审批、实际费用／收付款、文件／博客及状态工作台。移动包当前为本地API，正式使用前设置真实HTTPS API／平台身份并重建；Android为开发签名。真实云／模型／TG及平台、正式签名和完整验收仍为待办，八项Skill仍draft，不能据此声称生产就绪。

GitHub Releases API此前因账号停用返回403，本轮不重复请求；通过SSH交付源码标签及独立产物分支，固定链接下载。Complete application source and existing screenshots/MP4/GIFs are included; the full Git tag retains all historical evidence. Packaging146 tools and delivery notes live on main, while the source tag/archive fix145.

[五项下载／摘要](docs/releases/v0.1.0-rc.4/README.md) · [方案／使用／部署](docs/development/146-frozen-release-delivery.md) · [本轮检查／延期](docs/quality/146-frozen-release-verification.md) · [本轮及全部23项待办](docs/delivery/05-functional-closure-146.md)

以下增量条目按当时源码／包／证据身份保留。Earlier entries below are historical snapshots; use the delivery above for the current freeze.


## 增量145 · 逐明细业务正文 / Selected line prose

当前主线补齐采购／报销逐条明细说明起草：选择准确业务及已有明细→保存不可变建议→本人核对原文并采用→普通业务新修订。金额、数量、供应商、凭证、顺序及未选明细保留原值；送审、下单、记账和付款仍单独执行。

Main145 adds exact purchase/claim line-description selection, original/proposed comparison and explicit human adoption through ordinary business permissions. Every unselected and commercial fact is preserved; the model never adopts or approves. Limits remain100 existing lines/102 fields,1000 code points per description and64KiB per whole tool call.

主线结构110、oa-assist1.4.0仍draft。本轮定向HTTP／PG、Web／移动逻辑、运行器、类型／Web／两小程序构建及真实Web页面单独留证；全量回归、额外移动UI与新APK延期。三个冻结候选不动：最新固定交付仍rc.3／业务143／结构109／APK144，不包含145；开发PG仍100。All23 work packages remain active; the source changes do not establish real model, cloud, platform or production acceptance.

[使用与实现](docs/development/145-oa-line-prose.md) · [验证与保留证据](docs/quality/145-oa-line-prose-verification.md) · [本轮及全部23项](docs/delivery/05-functional-closure-145.md) · [逐明细选择](docs/media/screenshots/oa-line-prose-web-selection.png) · [MP4](docs/media/videos/oa-line-prose-web.mp4) · [截图导览GIF](docs/media/gifs/oa-line-prose-web.gif) · [最新冻结下载](docs/releases/v0.1.0-rc.3/README.md)


## 增量144 · 冻结发布 v0.1.0-rc.3 / Frozen delivery

源码标签与五个固定下载包已通过SSH推送并核对。创建GitHub Releases页面的API请求返回403（现有凭据对应账号被停用）；页面未创建，全部下载仍可从下方交付入口取得。The source tag and all five immutable downloads are published; the API account rejection prevented a GitHub Releases page, not the SSH delivery.

本次冻结当前主线143／结构109，包含138–143的上传草稿清理、TG组织运维、秘书运行配置、项目规划目录和完整订阅审阅。服务器／Web／秘书运行器、两小程序和Android开发APK重新构建；提供完整应用源码、开发文档和独立演示媒体包，全部附SHA-256。原rc.1／rc.2保持不可变。

This candidate fixes business source `e1c7a671cc4c7f52888a1e6ed72d7ce1a9c042d3`. Native server, miniapps and a current development APK are newly packaged. Eight selected primary HTTP/PG suites and artifact integrity checks are current; full regression and additional browser journeys are deferred. Existing business tests/media retain their original provenance. Packaging tools and delivery records belong to main144; the frozen tag and convenience source archive remain the exact143 snapshot.

主流程：项目／任务／交付→合同／采购／报销及审批→实际费用→实际收付款／核销→退款与核对→结项；文件、博客、服务状态和工作台共用权限。移动包为本地API配置，部署前设置真实HTTPS API并重建；Android为开发签名。开发PG仍100，新后端正常升级101–109。实际Linux／云／模型／TG／平台／生产验收和23工作包保持开放，八项Skill仍draft；用户移出项不重新作为门槛。

[下载及使用 / Downloads](docs/releases/v0.1.0-rc.3/README.md) · [方案与部署顺序 / Delivery guide](docs/development/144-frozen-candidate-delivery.md) · [检查及延期 / Verification](docs/quality/144-frozen-candidate-verification.md) · [本轮及全部23项 / Complete remaining table](docs/delivery/05-functional-closure-144.md)

下方各增量说明保留当时的源码、测试和安装包身份。Earlier increment entries below retain their historical source/test/artifact identities.

## 增量143 · 跨订阅完整审阅 / Complete subscription portfolio review

秘书会话→选择开始日／不含结束日→读取准确范围内全部可读订阅→核对逐个已存／缺失账期、去重费用／付款和完整逐笔依据。人工预览不改变财务事实；秘书实际调用完整审阅工具后才保存不可变来源快照。集合完整与日程覆盖分别说明，不跨币种求和，也不把共享关联判作重复收费。

Open a secretary conversation, select explicit local dates and read every eligible subscription in the exact conversation scope. Review schedule gaps, unique linked costs/payments and complete evidence pages. Human preview is ephemeral; the actual tool stores a receipted immutable snapshot. Every participant must read every dependency, and bounds reject the whole review rather than returning a completed prefix.

主线143／结构109，开发PG仍100。当前定向HTTP／原生PG、运行时56项、类型与Web／两小程序本地构建、实际Web查阅单独留证；全量回归、完整移动UI和新APK延期。Both freezes remain immutable; rc.2/APK137 retain business136/schema103 and exclude138–143. All23 work packages and eight draft Skills remain open; real model/cloud/Linux/platform/production acceptance stays separate.

[使用与接口 / Usage/API](docs/development/143-subscription-portfolio.md) · [检查与延期 / Checks](docs/quality/143-subscription-portfolio-verification.md) · [本轮及全部23项 / Remaining work](docs/delivery/05-functional-closure-143.md) · [页面 / Screenshot](docs/media/screenshots/subscription-portfolio-web-coverage.png) · [MP4](docs/media/videos/subscription-portfolio-web.mp4) · [截图导览GIF](docs/media/gifs/subscription-portfolio-web.gif)

## 增量147 · 文件复制运维 / File replication operations

主线补齐组织异常副本查询、准确版本核对、明确人工重试及固定历史。Web从“文件复制运维”进入，微信／抖音／Android共用“我的工作空间”入口；操作人还须拥有原文件更新权限和近期两步验证。排队回执与当前复制核验状态分开显示。

Main147 adds organization replica/job metadata filters, exact reviewed retries through the ordinary file executor and immutable receipts. Both organization authority and current file permission are required. Selected native HTTP/PG, shared Web/mobile logic, type/build checks and a real synthetic Web journey are current; full regression, extra mobile UI and a new APK are deferred.

主线结构111；固定下载仍为rc.4／业务145／结构110／APK146，未含147。All four existing freezes retain their exact bytes. Real cloud/model/TG/platform/production acceptance and all23 work packages remain open; all eight Skills remain draft.

[使用／设计](docs/development/147-storage-operations.md) · [本轮检查](docs/quality/147-storage-operations-verification.md) · [本轮完成与全部23项](docs/delivery/05-functional-closure-147.md) · [截图](docs/media/screenshots/storage-operations-web-queued.png) · [MP4](docs/media/videos/storage-operations-web.mp4) · [截图导览GIF](docs/media/gifs/storage-operations-web.gif) · [冻结下载](docs/releases/v0.1.0-rc.4/README.md)

以下旧条目按当时源码／产物／证据身份保留。Earlier entries below retain their original provenance.


## 增量142 · 项目规划目录 / Project planning catalog

公司私人会话→拟定项目计划→选择有效负责人／成员与已发布模板→填写类型及日期→核对固定计划→本人近期MFA批准→单独创建项目。模板目录、任务和里程碑随实际项目事务生成，成功后可打开项目并刷新核对持久业务回执。

In an owned company private conversation, select the active owner, additional members and published template, then fill the type and dates. Save and review the fixed proposal, explicitly approve it with recent MFA, and separately create the actual project. The ordinary project transaction initializes the template; a durable receipt links to the created project. Catalog access follows current organization planning authority and AI disclosure policy, without exposing account/security metadata.

主线142／结构108；开发PG仍100。四端源码、选定HTTP／原生PG、运行时56项、类型、Web及两小程序本地构建与实际Web建项单独留证。完整回归、新移动UI旅程和新APK延期。Both frozen candidates remain fixed; rc.2/APK137 retain business136/schema103 and exclude138–142. All eight Skill packages remain draft; the shared reference schema changes every package digest and requires dedicated installation reverification.23 open work packages, five exclusions and external production acceptance remain explicit.

[使用与接口 / Usage/API](docs/development/142-project-planning-catalog.md) · [关键验证与延期 / Checks](docs/quality/142-project-catalog-verification.md) · [本轮及全部23项 / All remaining work](docs/delivery/05-functional-closure-142.md) · [页面 / Screenshot](docs/media/screenshots/project-catalog-web-receipt.png) · [MP4](docs/media/videos/project-catalog-web.mp4) · [截图导览GIF](docs/media/gifs/project-catalog-web.gif)

## 增量141 · 秘书运行配置 / Secretary runtime operations

进入“秘书运行配置”→按任务／状态筛选→核对准确配置、技术限制及当前活动任务→近期MFA并明确确认停用影响→查看永久回执与历史。活动任务改变时必须重新核对；停用仅阻止后续使用，不声称进程已退出或已经回滚业务。原配置不能重新启用，新的配置仍由专用部署身份核验后安装。

Open **Secretary runtime configuration**, filter installed profiles and review the exact profile plus current task impact. An authorized human with recent MFA can permanently retire the reviewed profile. Concurrent task changes require a fresh review. Retirement does not claim process teardown or business rollback; deployment-only installation and immutable profile identities remain enforced. Private conversations, credentials and operator prose stay outside this organization view.

主线141／结构107；开发PG仍100。四端源码、关键HTTP／PG、类型／Web及两小程序构建和实际Web演示单独留证；完整回归、新移动UI旅程与Android包延期。Frozen rc.2/APK137 retain business136/schema103 and do not include138–141. Both frozen tags,23 open packages, five exclusions and eight draft Skills remain unchanged; real model/Linux/cloud/platform/production acceptance stays open.

[使用与接口 / Usage/API](docs/development/141-secretary-runtime-operations.md) · [关键验证 / Checks](docs/quality/141-secretary-runtime-verification.md) · [本轮及全部23项 / All remaining work](docs/delivery/05-functional-closure-141.md) · [页面 / Screenshot](docs/media/screenshots/agent-runtime-operations-web-receipt.png) · [MP4](docs/media/videos/agent-runtime-operations-web.mp4) · [截图导览GIF](docs/media/gifs/agent-runtime-operations-web.gif)

## 增量140 · 组织TG入站调度 / Organization TG inbound operations

Telegram接入→组织TG入站调度→按状态／任务／群入口筛选→查看请求路由、等待原因与完整分页历史。经办人完成近期MFA，核对准确请求与版本后，可以撤回尚未创建秘书任务的请求；调度器同时处理时按事务顺序完成或返回冲突。请求正文、私人TG身份、绑定证明、秘书结果与自由文本备注不进入组织台账。

主线140／结构106；个人开发PG仍100，使用前正常升级101–106。当前实际HTTP／耐久PG两组选定27个业务场景、四端会话、类型和Web／微信／抖音构建、实际Web撤回及持久读回单独留证。全量回归、完整移动UI和新Android包延期；rc.2／APK137仍业务136／结构103，不包含138–140，两个冻结标签不移动。23工作包、14 P0／9 P1、五项移出、八项draft Skill及真实集成／生产验收边界保持。

Open **Telegram → Organization inbound operations**, filter by request state, task or channel and inspect routing metadata, actual wait reasons and the complete paginated journal. An authorized human can explicitly withdraw an exact unstarted request with recent MFA and optimistic revision checks. Dispatch and withdrawal serialize; a task already created must use its original task workflow. Private request/model prose, Telegram user identities, binding proofs and free-form notes remain outside the organization view.

Main140 uses schema106; the personal development database remains100 and needs normal upgrades before using this backend. Fresh selected native HTTP/PG business checks, four human channels, client types, Web/two miniapp builds and actual authenticated Web withdrawal/readback have their own evidence. Full regression, complete mobile UI journeys and a new Android artifact are deferred. Frozen rc.2/APK137 retain business136/schema103 and do not include138–140. Both frozen tags,23 open work packages, five exclusions and eight draft Skills remain unchanged.

[使用与接口 / Usage/API](docs/development/140-telegram-inbox-operations.md) · [检查与延期 / Checks](docs/quality/140-telegram-inbox-verification.md) · [本轮及全部23项 / Remaining work](docs/delivery/05-functional-closure-140.md) · [实际页面](docs/media/screenshots/telegram-inbox-web-receipt.png) · [MP4](docs/media/videos/telegram-inbox-web.mp4) · [截图导览GIF](docs/media/gifs/telegram-inbox-web.gif)

## 增量139 · 组织TG投递运维 / Organization TG delivery operations

Telegram 接入→组织TG投递运维→按状态／群入口查询→查看固定通知及状态历史。经授权的人工经办人可核对原群、话题与消息编号，确认已发送、确认未发送后允许重试，或放弃重发。重试另需明确接受重复风险；当前绑定、群入口版本、24小时有效期及五次发送上限仍由服务器和独立发送进程核对。

查阅与处理权限分开；请求正文、秘书回复、凭据和自由文本处理备注不进入组织运维查询。四端源码和本地构建已更新；近期MFA、版本冲突、幂等、永久历史及审计回滚保留。本轮主线结构105；开发库仍100，正常升级101–105后使用。rc.2／APK137仍是业务136／结构103，不包含138／139，两个冻结标签不移动。

Open **Telegram → Organization delivery operations**, filter by state or channel, inspect routing metadata and the immutable notification journal, then explicitly reconcile an unknown outcome. Separate read/reconcile authority, a recent human MFA session and original-group review are required for changes. Retrying additionally requires duplicate-risk acknowledgement, current recipient scope, the24-hour window and the existing five-attempt cap. A human confirmation remains distinct from provider confirmation; this console never discloses request/model prose or makes a Bot API call itself.

This is main/schema105 source with fresh focused HTTP/PG, client type/build checks and actual authenticated Web interaction. Full regression, complete mobile journeys and a new Android artifact are deferred. Frozen rc.2/APK137 remain business136/schema103. Real Bot/model/cloud/Linux/platform/production acceptance and all23 work packages remain open; eight Skills remain draft and the five exclusions remain excluded.

[使用与接口 / Usage and API](docs/development/139-telegram-delivery-operations.md) · [关键检查与延期 / Checks and deferrals](docs/quality/139-telegram-operations-verification.md) · [本轮及全部23项 / All remaining work](docs/delivery/05-functional-closure-139.md) · [实际页面](docs/media/screenshots/telegram-operations-web-receipt.png) · [MP4](docs/media/videos/telegram-operations-web.mp4) · [截图导览 GIF](docs/media/gifs/telegram-operations-web.gif)

## 增量138 · 未提交的已完成上传 / Completed uncommitted uploads

进入具体资料目录→展开“已完成上传草稿”→核对新文件／替换上传及全部已知完成对象→填写原因建立固定清单→经过保留期与至少24小时观察→近期MFA人工批准→独立worker执行、查看逐项回执。停止不恢复上传；失败可重试，授权失效后可明确续作，已经确认的对象保留。凭据和存储位置不交给客户端。

本轮main源码／结构104；现有`v0.1.0-rc.1`与`v0.1.0-rc.2`标签和下载保持不变。rc.2及最新开发APK137固定业务136／结构103，**不包含138**；个人开发库仍100，运行新后端前正常升级101–104。当前只做关键验证：原生HTTP／PG5组30条记录、Web选定32项、共享移动23项、Android上传共享规则13项、类型和Web／微信／抖音构建，以及实际Web建单与读回。完整回归、新移动旅程及Android包延期；保留136完整Web452／共享移动537项和121后端／运行器历史出处。

Open a specific folder, expand **Completed upload drafts**, select an eligible new-file or replacement upload and create a fixed plan covering its original and every known completed promotion candidate. Retention and at least24 hours of observation precede explicit human approval with recent MFA. An independent worker records exact per-object outcomes. Cancellation preserves permanent upload fences; stopped remaining items can be explicitly reauthorized without repeating confirmed results.

This is main/schema104 source. Both frozen downloads remain immutable; rc.2/APK137 contain business136/schema103 and do not include this feature. Apply normal upgrades before using the new backend. Selected current checks and actual Web readback are distinguished from retained full tests and Android artifacts. Real cloud/model/Skills/TG/Linux/platform/production acceptance stays open:23 packages,14 P0/9 P1, five exclusions and eight draft Skills.

[使用与接口 / Usage and API](docs/development/138-completed-upload-retirement.md) · [关键检查及延期 / Checks and deferrals](docs/quality/138-completed-upload-retirement-verification.md) · [本轮及全部23项 / All remaining work](docs/delivery/05-functional-closure-138.md) · [既有冻结下载 / Frozen downloads](docs/releases/v0.1.0-rc.2/README.md)

[实际页面](docs/media/screenshots/completed-upload-retirement-web-plan.png) · [静音操作录屏 / Actual silent recording](docs/media/videos/completed-upload-retirement-web.mp4) · [三张实际截图导览 / Screenshot-tour GIF](docs/media/gifs/completed-upload-retirement-web.gif)

## 冻结交付137 · v0.1.0-rc.2

已将增量134–136纳入新的冻结候选：Linux服务器／Web／秘书运行器、微信／抖音小程序和Android开发包统一到业务源码 `40cd118`、结构103。源码包包含该提交全部应用源码、测试、依赖锁与开发文档；正式媒体目录另包提供，历史验证大文件保留在完整Git标签中。首版 `v0.1.0-rc.1` 的标签与下载保持不变。

[下载、SHA-256与使用步骤](docs/releases/v0.1.0-rc.2/README.md) · [本轮交付及全部23项余项](docs/delivery/05-functional-closure-137.md) · [实际构建与延期验证](docs/quality/137-frozen-candidate-verification.md)

本轮重新构建实际产物并检查源码／包内容，复用136的业务检查和真实页面媒体，完整回归及新增页面录制延期。APK为开发签名、移动产物使用本地API；接入服务器须配置真实HTTPS API／平台身份后重建。开发库仍100，运行此后端前正常升级101–103；真实云／模型／TG／Linux／平台／生产接入继续开放。23工作包（14 P0／9 P1）、五项移出及八项draft Skill不变。

## Frozen delivery137 · v0.1.0-rc.2

The new candidate includes increments134–136 at business source `40cd118`, schema103: native Linux server/Web/secretary runtime, WeChat/Douyin builds and a new Android development APK. The source archive includes all application source, tests, lockfiles and development guides. The published media directory has its own archive; large historical evidence remains available in the complete frozen Git tag. The first `v0.1.0-rc.1` tag and downloads remain immutable.

[Downloads, SHA-256 and usage](docs/releases/v0.1.0-rc.2/README.md) · [This delivery and all23 remaining packages](docs/delivery/05-functional-closure-137.md) · [Fresh builds and deferred checks](docs/quality/137-frozen-candidate-verification.md)

Artifacts and source identity are checked freshly; increment136 business checks and actual media are retained, not rerun. Full regression and new browser recordings are deferred. Android is development-signed; mobile builds use the local API profile. Configure the actual HTTPS API and platform identities and rebuild before server use. Development PostgreSQL remains schema100; apply normal upgrades101–103 for this backend. Real integrations and formal production acceptance remain open:23 packages (14 P0/9 P1), five exclusions and eight draft Skills.

**首个冻结候选：[v0.1.0-rc.1](docs/releases/v0.1.0-rc.1/README.md)。** 源码标签、下载摘要、部署步骤与延期验证统一记录。 服务器、两小程序及Android开发包已封存：[下载与SHA-256清单](https://github.com/copypasteltd/case-manager/tree/8ddb3f7a98a24910af49ede2a6c8b8c744d50973/docs/releases/v0.1.0-rc.1)。

## 增量136 · 原件清理重新授权

四端已接通原批准会话失效后的明确恢复：所有剩余任务停止后，有权限的员工核对固定摘要、剩余原件、不可逆影响和操作依据，完成近期MFA，重新授权并排队剩余项。初次批准与观察期、已确认结果和永久停用屏障保留；新的授权历史只追加。后续再次退出／撤权仍会安全停止。

使用：文件详情 → 原件保留与清理 → 查阅原件清单 → **重新授权剩余原件** → **确认重新授权并继续**，再查阅重新授权记录／逐次回执并刷新读回。已停止或全部完成的计划不能续作；来源、制度、文件修订或保护变化会拒绝本次操作。

关键验证见下方记录：Web452项、共享移动537项及类型／Web／两小程序构建；原生HTTP／PG7组42条覆盖重新授权及既有原件清理，并有真实Web提交／读回。整套回归、新移动浏览器旅程及Android包本轮延期；开发库仍100，新后端需正常升级101–103。冻结`v0.1.0-rc.1`保持原下载，不包含136。仍23个工作包（14 P0／9 P1）、五项移出、八项draft Skill，实际云／模型／TG／Linux／平台／生产接入继续开放。

## Increment136 · Original cleanup reauthorization

All four client sources now let a currently authorized human explicitly adopt a fixed stopped remainder after an earlier approval loses its session or authority. A bounded reason, irreversible-impact acknowledgement and recent MFA are required. Only remaining items receive new execution generations. The initial observed approval, confirmed results and permanent barriers remain unchanged; renewed authorization history is append-only. Later logout or revocation still stops execution.

Open file details → original retention and cleanup → the fixed plan → **重新授权剩余原件** → **确认重新授权并继续**. Read authorization history and per-original receipts, then refresh. Cancelled/completed plans cannot resume; changed sources, policies, file revisions or protections are rejected.

Focused evidence covers452 Web and537 shared-mobile rules, types, local Web/WeChat/Douyin builds, seven native HTTP/PG suites with42 passing records and actual Web mutation/readback. Full regression, an additional mobile browser journey and a new Android artifact are deferred. Persistent development services remain schema100; apply normal migrations101–103 before running this backend. The immutable first-freeze packages exclude136. All23 packages (14 P0/9 P1), five exclusions and eight draft Skills remain open; real integration and formal production acceptance are still required.

[实现与使用 / Usage](docs/development/136-retirement-reauthorization.md) · [关键检查 / Checks](docs/quality/136-retirement-reauthorization-verification.md) · [本轮及全部23项 / All remaining](docs/delivery/05-functional-closure-136.md)

![保留已完成结果与重新授权历史 / Confirmed result and renewed authorization history](docs/media/screenshots/retirement-reauthorization-web-history.png)

[实际Web录制 / Actual Web recording](docs/media/videos/retirement-reauthorization-web.mp4) · [三截图GIF导览 / Screenshot-tour GIF](docs/media/gifs/retirement-reauthorization-web.gif)

## 增量135 · 原发布记录

四端源码已接通合同本金与实际付出分离的归属、现金预留、部分解除尾差、固定人工核对及全额资金冲销。合同详情选择“归属实际退回款”，固定原收入归属与实际向外付款，输入合同本金、本次付出、汇率及凭证来源，明确核对并完成近期MFA，再查阅持久历史。

示例：780 HKD收入，100 USD实际付出；归属390 HKD／50 USD，再归属195 HKD／25 USD，合同净收195 HKD、实际资金占用75 USD、可用25 USD。解除只改变归属，实际资金独立保留；原390 HKD分三次各130 HKD解除，准确释放16.67、16.67、16.66 USD。

本轮精简检查：原生HTTP／PG4组52条，Web444项、共享移动529项，类型及Web／微信／抖音构建、实际Web提交与读回。没有新Android包／移动浏览器完整旅程或完整回归；开发库仍100，运行新后端前正常应用101、102。首个冻结标签和下载仍为`v0.1.0-rc.1`，不包含135。23个工作包（14 P0／9 P1）、五项移出、八项draft Skill继续保留；公司财务制度／汇差、完整旅程和正式集成仍待完成。

## Increment135 · Previously published

All four client sources now separate contract principal from actual outgoing cash, reserve exact cash, release partial attribution with rounding tails, pin human reconciliation evidence and preserve full-reversal history. Open contract finance → “归属实际退回款”, pin the original incoming-cash attribution and actual outgoing payment, enter principal/cash/rate/source, explicitly acknowledge and complete recent MFA, then read committed history.

Example:780 HKD received and100 USD paid out. Attribute390 HKD /50 USD, then195 HKD /25 USD. Contract net is195 HKD, outgoing reservation75 USD and free cash25 USD. Three130 HKD releases of the first attribution release16.67,16.67 and16.66 USD. Attribution does not transfer bank funds or automatically book exchange gains/losses.

Focused checks: four native HTTP/PG suites,52 passing records;444 Web and529 shared-mobile cases, type checking, Web/WeChat/Douyin local builds and actual Web mutation/readback. Full regression, additional mobile browser and a new Android artifact are deferred. Persistent development services stay schema100; apply101 and102 before running this backend. The immutable `v0.1.0-rc.1` packages do not include135. All23 packages (14 P0/9 P1), five exclusions and eight draft Skills remain; company policy, exchange differences and formal integrations stay open.

[实现与使用 / Usage](docs/development/135-receivable-foreign-returns.md) · [关键检查 / Checks](docs/quality/135-receivable-foreign-returns-verification.md) · [本轮及全部23项 / Remaining](docs/delivery/05-functional-closure-135.md)

![本金与实际付出 / Principal and outgoing cash](docs/media/screenshots/receivable-foreign-returns-web-complete.png)

[实际Web录制 / Actual Web recording](docs/media/videos/receivable-foreign-returns-web.mp4) · [三截图GIF导览 / Screenshot-tour GIF](docs/media/gifs/receivable-foreign-returns-web.gif)

## 增量134 · 原发布记录

已接通登记时原子回转及登记后分次追加，Web、微信、抖音和Android共享功能源码。输入原付款本金，页面分别核对费用原币和实收现金份额；固定原分配、人工声明、近期MFA、准确尾差、项目份额及全额冲销保持可追溯。

示例：原200 EUR费用由780 HKD核销，实际退回100 USD。先回转560 HKD／143.59 EUR／71.79 USD，最后220 HKD／56.41 EUR／28.21 USD；费用、原本金、现金三个余额独立。

使用：从原付款登记真实异币退款时选择原分配，或在退款详情“关联退款分配”；输入**原付款本金**，核对费用与现金预览，完成本人核实后提交，再查阅持久历史。本轮关键检查为原生HTTP／PG5组64条、Web436项、共享移动521项、类型检查及Web／两小程序构建。Android沿用133开发APK，本轮没有新包或移动浏览器完整旅程；现有开发库仍100，运行新后端前应用101。

首个冻结标签和下载仍为`v0.1.0-rc.1`；134是后续main源码。全部23个工作包（14 P0／9 P1）、五项移出、八项draft Skill保持；应收合同异币向外退回、公司汇兑制度、完整旅程和正式集成继续开放。

## Increment134 · Previously published

All four client sources now support atomic attribution at cash recording and later partial attribution. Enter original-payment principal; inspect expense-currency and actual-cash previews, acknowledge the facts and complete recent MFA. Exact source allocations, rounding tails, project cash shares, immutable history and full reversal stay separate from original expense/bank facts.

Example:200 EUR settled by780 HKD receives100 USD. Attribute560 HKD /143.59 EUR /71.79 USD, then220 HKD /56.41 EUR /28.21 USD. Each monetary balance keeps its own units. Use the original payment refund form or the refund detail’s “关联退款分配”, review the principal and expense/cash preview, then inspect the committed journal.

Focused checks: five native HTTP/PG suites,64 passing records;436 Web and521 shared-mobile cases, type checking and Web/WeChat/Douyin local builds. No fresh Android package or mobile browser journey; the retained development APK is increment133. The persistent development database remains schema100; apply101 before running this backend. The frozen candidate tag/artifacts remain `v0.1.0-rc.1`;134 is subsequent main source. All23 packages (14 P0/9 P1), five exclusions and eight draft Skills remain. Receivable foreign outgoing returns, company FX policy and full/external acceptance remain open.

[实现与使用 / Usage](docs/development/134-foreign-expense-refunds.md) · [实际检查与延期 / Checks](docs/quality/134-foreign-expense-refunds-verification.md) · [本轮与全部23项 / Remaining](docs/delivery/05-functional-closure-134.md)

![三币种退款回转 / Three-currency refund](docs/media/screenshots/foreign-expense-refunds-web-complete.png)

[实际Web录制 / Actual Web recording](docs/media/videos/foreign-expense-refunds-web.mp4) · [三截图GIF导览 / Screenshot-tour GIF](docs/media/gifs/foreign-expense-refunds-web.gif)

## 增量133 · 已发布冻结基线 / Published frozen baseline

本轮实际检查：五组选定原生HTTP／PostgreSQL套件74条通过记录，Web428项、共享移动513项；构建、原生缓存和仅巡检脚本修正的准确输入分别记录，不代表完整生产验收。

增量133补齐四端合同财务闭环：生效合同→真实费用／收付款归属→按原本金归属异币退款→部分解除→固定凭证人工核对→来源变化后重新核对。共享移动端新增完整合同财务中心，Web同步展示整笔实收与合同本金。

使用：Web进入合同详情的“合同财务归属”；微信、抖音和Android选择“合同财务归属与核对”。先固定实际正向收付款，再选择其退款；输入合同币种本金并明确核对币种。需要纠正时追加部分解除；核对节点时选固定版本凭证并确认条件及差额。实际银行现金与费用不因归属而改变。

示例：付款780 HKD、实际退款100 USD、固定退回本金780 HKD；四条195 HKD本金归属合计780 HKD。每条明确展示整笔100 USD实收，不把两个币种相加；原付款和退款两重余额、并发、幂等、当前权限及最近MFA继续生效。退款全额冲销保留旧归属／核对，当前有效退款本金归零。

正常结构升级99→100，历史账本与旧核对不改写。跨币费用退款归属、应收合同的异币向外退回、公司汇兑制度及完整业务验收继续开放。仍23个工作包（14 P0／9 P1）、五项移出、八项draft Skill。

Increment133 completes the four-client contract finance path: effective contract → actual expense/cash attribution → foreign-refund principal attribution → partial release → evidence-bound human reconciliation → renewed review after source changes. Shared mobile now has the full contract finance center; Web distinguishes whole received cash from contract principal.

Usage: on Web open the contract’s “合同财务归属”; on WeChat, Douyin or Android choose “合同财务归属与核对”. Pin the original actual cash first, select its exact refund, enter contract-currency principal and explicitly review the units. Append a partial release to correct attribution. Reconcile with fixed file versions and explicit condition/difference checks. Attribution does not transfer bank cash or create expense.

Example:780 HKD paid,100 USD actually refunded,780 HKD reviewed principal. Four195 HKD attributions exhaust780 HKD; each separately labels the entire100 USD cash fact. Refund/original caps, concurrency, idempotency, current authority and recent MFA remain mandatory. Full cash reversal preserves old records while removing current effective refund principal.

Normal schema99→100 preserves prior journals/reviews. Foreign expense-refund attribution, foreign outgoing returns on receivable contracts, adopted company FX policy and complete acceptance remain open. All23 packages (14 P0/9 P1), five exclusions and eight draft Skills remain explicit.

[实现与使用 / Implementation](docs/development/133-contract-finance-closure.md) · [实际检查 / Checks](docs/quality/133-contract-finance-verification.md) · [本轮及全部23项 / All remaining work](docs/delivery/05-functional-closure-133.md)

![合同退款本金与整笔实收 / Contract principal and whole cash](docs/media/screenshots/contract-refunds-web-evidence.png)

[Web实际录制 / Web recording](docs/media/videos/contract-refunds-web.mp4) · [Web三截图导览 / Web screenshot tour](docs/media/gifs/contract-refunds-web.gif) · [移动概览 / Mobile overview](docs/media/screenshots/contract-refunds-mobile-summary.png)

## Increment132 · Previously published / 原发布记录

当前本地检查：十组HTTP／PG69条通过记录，Web419项、共享移动504项及核心182条测试记录通过；构建、原生缓存与真实云／平台／生产验收边界分别记录。

增量132补齐已知历史原件和已提交上传草稿的保留与清理：准确来源盘点 → 固定清单 → 至少24小时观察 → 最近MFA人工批准 → 永久使用屏障 → 独立双云执行 → 不可变逐次回执。历史原件两边全部确认不存在后才释放逻辑容量，失败或未知结果保留并重新核对；停止不恢复已删除原件。

使用：文件详情打开“盘点历史与草稿原件”，核对保留制度、当前版本／引用／法务保留及阻断原因，选择一项、填写原因建立观察清单；到期后核对摘要并批准，在清单查阅逐云回执、显式重试或停止剩余。Web、微信、抖音、Android使用同一业务流程。默认不开启云清理；API只有位置元数据，专用Worker使用独立清理身份。OSS要求准确非null原生版本，R2要求部署者明确保证独占不可变目录，不把If-Match当作已证明的原子删除。

正常结构升级98→99；当前仍23个活跃工作包（14 P0／9 P1）、5项移出、八项draft Skill。已完成但未正式提交的草稿、秘书恢复来源、未知孤儿／派生对象、失效原批准的重新授权及真实云验收继续开放。

Increment132 closes known historical-original and committed-upload-draft retention: exact inventory → immutable plan → at least24-hour observation → recent-MFA human approval → permanent dependency/key barrier → dedicated provider execution → immutable attempt receipts. Logical capacity is released only after both historical originals are confirmed absent. Unknown outcomes reconcile the exact original on retry; cancellation never restores deleted content.

Usage: open file details → “盘点历史与草稿原件”, review retention/current-version/reference/hold blockers, explicitly select one source and enter a reason. After observation, review the digest, refresh MFA and approve; inspect exact provider receipts, retry eligible failures or stop remaining work. All four clients share this workflow. Cloud cleanup is disabled by default; API holds location metadata only, while a dedicated native worker uses independent credentials. OSS requires an exact non-null native version; R2 requires operator-attested exclusive immutable managed storage, without claiming documented conditional-delete CAS.

Normal schema98→99 preserves original facts. All23 packages (14 P0/9 P1), five exclusions and eight draft Skills remain explicit. Completed-but-uncommitted drafts, secretary recovery sources, unknown orphans/derived objects, renewed authorization and actual cloud acceptance stay open.

[实现与使用 / Implementation](docs/development/132-known-object-retirement.md) · [实际核验 / Checks](docs/quality/132-known-object-retirement-verification.md) · [本轮及全部23项 / Remaining work](docs/delivery/05-functional-closure-132.md)

![原件固定观察清单 / Fixed original observation](docs/media/screenshots/object-retirement-web-observation.png)

[Web实际录制 / Web recording](docs/media/videos/object-retirement-web.mp4) · [共享H5录制 / Shared H5 recording](docs/media/videos/object-retirement-mobile.mp4) · [三截图导览 / Screenshot tour](docs/media/gifs/object-retirement-mobile.gif)

## Increment131 · Previously published / 原发布记录

增量131接通主机资源的告警处理流程：超阈值、磁盘只读、采集断流 → 当时有权负责人站内通知 → 本人工作台待办 → 真实恢复。重复采样不刷屏；标记已读只记录阅读，不消除故障。恢复产生新的未读投递；停用、归档、转交或撤权重新计算责任，旧排队事件不改收件人。

使用：先在服务详情明确发布资源监控配置；在首页“我负责的主机资源待办”或通知中心“主机资源”分类打开服务；在“资源状态记录”查阅当时负责人、配置、状态及原始签名。历史正常记录不表示当前正常，创建通知事件也不表示实际投递完成。

部署沿用原生API、PostgreSQL和既有通知Worker，正常结构升级97→98。即时业务命令投影状态，Worker每10秒检查最多100个来源并继续分页；首次采样有明确宽限期。工作台直接读取当前配置和原始观测，Worker未完成投递也不会隐藏已经到期的待办。

当前23个活跃工作包（14 P0／9 P1）、5项移出、八项draft Skill。资源站内告警代码已完成；真实目标监控安装和独立外部告警送达仍属GAP-23。真实云、模型、TG、平台、正式Android及生产验收继续按编号处理。

Increment131 connects resource alerts to the actual owner’s inbox and personal workbench, then clears work on real recovery. Threshold breaches, readonly filesystems and expired/missing collection evidence require attention. Repeated same-state samples do not spam recipients. Read acknowledgement changes readership only; recovery creates a new unread delivery. Disablement, archive, reassignment and revocation recalculate current responsibility without redirecting old queued events.

Usage: explicitly publish resource monitoring in service details; open the personal resource-work card or the “主机资源” notification category; use “资源状态记录” to inspect the original owner, configuration, state and signed observation. Historical normal status is not proof of current health, and event creation is distinct from completed delivery.

The existing native API, PostgreSQL and notification worker remain. Normal schema upgrade97→98 preserves original business records. Commands project immediately; the worker scans bounded100-source pages every10 seconds for natural expiry and first-sample deadlines. Workbench reads evaluate original evidence independently of delivery progress.

All23 active packages (14 P0/9 P1), five exclusions and eight draft Skills remain explicit. The resource in-app alert code is implemented; real target installation and independent external alert delivery remain GAP-23. Real cloud/model/TG/platform, formal Android and production acceptance keep their numbered work items.

[实现与使用 / Implementation](docs/development/131-resource-notifications.md) · [实际检查 / Checks](docs/quality/131-resource-notifications-verification.md) · [本轮和全部23项 / All remaining work](docs/delivery/05-functional-closure-131.md)

![资源告警处理 / Resource attention](docs/media/screenshots/resource-notifications-web-read-still-pending.png)

[Web实际录屏 / Web recording](docs/media/videos/resource-notifications-web.mp4) · [共享移动录屏 / Shared H5 recording](docs/media/videos/resource-notifications-mobile.mp4) · [三截图导览 / Screenshot tour](docs/media/gifs/resource-notifications-mobile.gif)

当前核验：8组选定HTTP／PostgreSQL套件76条、核心94条、Web411项和共享移动496项全部通过；四端构建及当前开发APK19项检查通过。原生Android28项／JVM28项为准确UP-TO-DATE结果；完整业务与生产验收继续按编号处理。

Current validation passes eight selected HTTP/PostgreSQL suites (76 records),94 core test records,411 Web tests,496 shared-mobile tests, all four client builds and19 current development-APK checks. Android28 and JVM28 retain their exact UP-TO-DATE results; complete business and production acceptance remain numbered work items.

## Increment130 · Previously published / 原发布记录

增量130补齐主机资源功能：CPU、内存、全部已配置磁盘与只读状态，经原生Prometheus桥接→独立签名接收→持久记录→四端实时展示。服务详情可人工发布完整监控配置、核对阈值、停用及查阅配置／观测历史；旧观测过期、采集断流、停用或归档均显示待确认，并隐藏当前数值。

使用：进入“服务与事件”→服务详情→“主机资源监控”。有管理权限者选择“配置资源监控”，核对公钥、全部挂载点、警告／严重阈值和过期时间，完成最近MFA后明确发布。配置变化建立新修订，等待该修订的新观测；原签名及历史保留。原生部署在私有目录配置node_exporter、Prometheus和既有status-bridge，参考配置只含占位值。桥接器不接受任意PromQL或目标URL。

本轮正常结构升级96→97。当前资源健康与服务可用性分别评估；页面告警不是已送达的外部通知。真实目标服务器、Prometheus／node_exporter安装及独立告警送达仍属GAP-23。完整源码、运行逻辑、检查边界及全部23项余项见下方链接。当前仍23个工作包（14 P0／9 P1）、5项移出、八项draft Skill。

Increment130 completes the host-resource feature path: CPU, memory, every configured filesystem and readonly state travel through the native Prometheus bridge, independently signed ingestion, persistent observations and four-client resource cards. Service details expose explicit configuration publication, thresholds, disablement, immutable history and original signature verification. Expired, disconnected, disabled or archived sources show unknown and hide current values.

Usage: open Services → service details → Host resources. An authorized manager reviews the public key, complete mount inventory, warning/critical thresholds and freshness limit, then explicitly publishes with recent MFA. A new revision waits for new matching observations; original signatures and history remain. Configure native node_exporter, Prometheus and the existing status-bridge using private deployment files; the checked-in example contains placeholders only. Arbitrary PromQL and target URLs are not accepted.

The normal schema upgrade is 96→97. Host-resource health and endpoint availability remain separate. A visible resource warning does not prove delivery of an external alert. Actual target installation and independent alert delivery remain under GAP-23. All 23 work packages (14 P0/9 P1), five exclusions and eight draft Skills remain explicit.

本轮验证：三组选定HTTP／PostgreSQL套件31条通过记录、Web408项、共享移动493项、四端构建和当前Android开发APK19项内容检查通过。Web／共享H5均实际走通配置停用、状态变化、历史与签名核对；原生测试的真实执行／缓存边界逐项记录，旧全量回归不冒充重新执行。

Current checks pass three selected HTTP/PostgreSQL suites (31 pass records),408 Web tests,493 shared-mobile tests, four-client builds and19 current development-APK inspections. Actual Web/H5 flows cover state transitions, explicit disablement, history and signatures. Native execution/cache outcomes remain explicit; retained full regressions are not relabelled as fresh runs.

[实现与使用 / Implementation](docs/development/130-host-resources.md) · [实际验证 / Checks](docs/quality/130-host-resources-verification.md) · [本轮与全部23项 / All remaining work](docs/delivery/05-functional-closure-130.md)

![主机资源监控 / Host resources](docs/media/screenshots/host-resources-web-normal.png)

[Web录制 / Web recording](docs/media/videos/host-resources-web.mp4) · [共享移动录制 / Shared H5 recording](docs/media/videos/host-resources-mobile.mp4) · [截图导览 / Screenshot tour](docs/media/gifs/host-resources-mobile.gif)

## Increment129 · Previously published / 原发布记录

增量129直接补齐文件办公流程：Web／Android新建真实Word、Excel、PPT，并修改当前正式版本的受支持文字／单元格；微信／抖音查阅准确版本。生成独立候选 → 本人核对名称、内容、警告与SHA → 加入原上传队列 → 完整摘要／扫描／提升 → 人工提交新正式版本，旧原件和历史保留。生成本身不发布，也不改变OA或财务事实。

使用：目录内选择“新建 Office 文件”，或文件详情选择“编辑 Office 内容”。Word填写段落和可选表格；Excel从表格粘贴，默认文字，明确选择数字／布尔／安全公式；PPT用单独一行 `---` 分页。核对候选后确认加入队列，再在上传页面处理扫描和正式提交。Android候选保存到本人私有临时来源，继续使用原生上传队列；普通大文件保持SAF分片路径。

原件编辑限8 MiB、候选12 MiB，有界XML／内容与安全公式子集；未改压缩部件保留，保护、宏、嵌入对象、外链内容和不支持结构明确拒绝。Excel修改清除公式结果缓存，需原编辑器重算。当前不提供完整Office版式或所见即所得，复杂文档与真实样本继续属于GAP-04。数据库保持96项迁移，无新增外部编辑器服务或Worker。

源码验证分别记录六组选定HTTP／PG套件46条通过记录、Web396项、共享移动481项、独立OOXML库读取六份真实生成文件、四端构建与当前Android开发包。Web实际编辑／生成三种格式，共享H5实际只读查阅；合成页面录制与接口全流程提交分别说明。旧121全量后端／runtime和旧128证据保留原来源，正式签名、平台、云、模型、TG与生产验收继续开放。

当前23项工作包（14 P0／9 P1）、5项移出、八项draft Skill。已完成的子功能从余项中扣除，整包未完成不会冒充验收通过。

Increment129 implements real DOCX/XLSX/PPTX creation and bounded exact-original content editing on Web/Android, with exact-version reading on WeChat/Douyin. Generate a separate candidate, review its name/text/warnings/hash, explicitly join the existing upload queue, then complete full hashing, scanning, promotion and a human formal commit. Rendering never publishes a version or changes OA/finance facts; old originals and history remain intact.

Usage: choose “新建 Office 文件” in a folder or “编辑 Office 内容” in file details. Word accepts paragraphs and an optional table; Excel accepts pasted TSV, defaulting to literal text with explicit typed cells/safe formulas; PPT separates slides with a standalone `---` line. Review and confirm the candidate, then use the upload page for scan and formal submission. Android stores the small candidate in an owner-bound private temporary source; ordinary large files retain native SAF multipart transfer.

Editing accepts8 MiB originals and12 MiB candidates, bounded ZIP/XML/content and a safe formula subset. Unchanged compressed parts remain intact; unsupported active content/embedded objects/macros/protection are rejected. Excel caches are cleared and require full recalculation. Full layout editing, general Office compatibility and real business samples remain open under GAP-04. Schema stays96; authoring needs no external editor server, Python runtime or new worker.

Source checks separately record six selected HTTP/PG suites (46 pass records),396 Web tests,481 shared-mobile tests, six real output files independently opened by three OOXML libraries, four-client builds and a current Android development APK. Actual Web edit/render and shared-H5 readonly evidence remain separate from the complete HTTP commit workflow. Retained121 full backend/runtime and128 evidence keep their original sources. Formal signing, platform, cloud, model, TG and production acceptance remain open.

All23 work packages (14 P0/9 P1), five exclusions and eight draft Skills remain explicit. Implemented subfeatures are deducted from remaining descriptions; partial checks do not close unfinished packages.

[实现与使用 / Implementation](<docs/development/129-office-authoring.md>) · [实际验证 / Checks](<docs/quality/129-office-authoring-verification.md>) · [本轮及全部23项 / All remaining work](<docs/delivery/05-functional-closure-129.md>)

![Word候选文件 / Word candidate](docs/media/screenshots/office-authoring-web-word.png)

[Web实际录屏 / Web recording](docs/media/videos/office-authoring-web.mp4) · [共享移动录屏 / Shared mobile recording](docs/media/videos/office-authoring-mobile.mp4) · [三截图导览 / Screenshot tour](docs/media/gifs/office-authoring-mobile.gif)

## Increment128 · Previously published / 原发布记录


增量128接通 PDF、扫描件与PNG／JPEG正文：原件扫描和准确副本校验 → 独立原生Worker逐页提取／OCR → 当前版本搜索 → 固定版本预览／比较 → 秘书资料读取。四端显示完整页数和OCR核对原件说明，不自动形成财务事实，不改变原件。

使用：Web／Android上传原件，在搜索中查找正文词句并点击“查阅此版本正文”；在文件详情选择两个正式版本进行比较；秘书会话明确选择准确版本后复用同一派生正文。微信／抖音保留查询与审批职责。当前提取限8 MiB、PDF20页、正文2 MiB；120GB原件上传目标保持独立。

部署：在只读原生工具目录配置固定Poppler／Tesseract、三语言模型及SHA清单，以绝对路径设置 `CP_DOCUMENT_TEXT_PROFILE`，再运行既有 `worker-file-text`。未配置原生引擎时，PDF／图片明确待处理，普通文本／Office继续可用。应用不下载工具、不继承云／模型凭据到原生子进程。

本轮源码检查：六组选定HTTP／PostgreSQL套件43条通过记录，原生解析／完整性检查零跳过，Web390项、共享移动476项，以及类型和Web／微信／抖音／Android JS构建。真实Web／共享H5验证PDF与图片预览、准确版本比较及秘书资料读取；6张PNG、2条实际视口MP4、2个明确标注三截图导览GIF。正常结构升级95→96保持旧文件、OA、财务及提取证据。旧121完整回归／runtime／开发APK与127原证据保留来源；它们不标为当前128产物。实际执行记录见下方链接。

当前仍23项（14 P0／9 P1），5项移出，八项Skill为draft。Office创建编辑／版式、更多真实PDF／OCR样本、真实云／模型／TG、平台及生产验收继续开放。

[实现与使用](docs/development/128-document-text-ocr.md) · [实际验证](docs/quality/128-document-text-verification.md) · [本轮与全部23项余项](docs/delivery/05-functional-closure-128.md)

![PDF实际正文预览](docs/media/screenshots/document-text-web-pdf.png)

[Web实际录屏](docs/media/videos/document-text-web.mp4) · [共享移动实际录屏](docs/media/videos/document-text-mobile.mp4) · [移动三截图导览GIF](docs/media/gifs/document-text-mobile.gif)

Increment128 connects PDF, scanned documents and PNG/JPEG OCR to the shared four-client file workflow: verified original → independent native text worker → current-head search → exact-version preview/comparison → secretary source reads. Every PDF page retains embedded text and separately labelled OCR, including mixed text/image pages. Complete page evidence and verification limits stay visible; OCR does not create financial facts or rewrite originals.

Usage: upload through Web/Android, search a phrase inside the file and open its fixed-version text; explicitly select two formal versions in file details for comparison, or select the exact version as a secretary conversation source. WeChat/Douyin retain lookup and approval responsibilities. Current extraction accepts8 MiB originals,20 PDF pages and2 MiB derived text; the120GB original upload target remains separate.

Setup: install native Poppler/Tesseract and the three fixed language models in a read-only tool tree, generate a SHA-pinned local profile, set the absolute `CP_DOCUMENT_TEXT_PROFILE`, then run the existing `worker-file-text`. Without a configured native engine, PDF/images remain explicitly pending while plain text/Office continue. The application does not download tools or pass cloud/model credentials to child processes.

Current checks cover six selected HTTP/PostgreSQL suites (43 pass records), actual native parser/integrity cases with zero skips,390 Web tests,476 shared-mobile tests, workspace types and Web/WeChat/Douyin/Android JS builds. Actual Web/shared H5 exercise PDF/image preview, exact comparison and secretary source reads, with6 PNGs,2 real viewport MP4s and2 explicit three-screenshot-tour GIFs. Normal schema95→96 preserves old files/OA/finance/derivations. The old121 full regression/runtime/development APK and127 evidence retain their original sources; no old artifact is labelled128. Consult the executed records below for exact boundaries.

All23 packages (14 P0/9 P1), five exclusions and eight draft Skills remain explicit. Office authoring/layout, wider real PDF/OCR samples, real cloud/model/TG, platform and production acceptance remain open.

[Implementation and usage](docs/development/128-document-text-ocr.md) · [Executed checks](docs/quality/128-document-text-verification.md) · [This increment and all23 remaining packages](docs/delivery/05-functional-closure-128.md)

[Actual Web recording](docs/media/videos/document-text-web.mp4) · [Shared mobile recording](docs/media/videos/document-text-mobile.mp4) · [Three-screenshot tour GIF](docs/media/gifs/document-text-mobile.gif)

## Increment127 · Previously published / 原发布记录

增量127完成四端文件批量整理：多选1至50个文件 → 固定清单 → 本人核对与近期MFA → 一次移动／回收／恢复 → 持久逐项回执。任一子操作失败，整批文件和成功证据回滚。原正式内容头与历史版本保留。

使用：文件中心选择文件或“选择已加载文件”，选择批量操作并填写原因。移动另选同项目、同分类的实际目录；分析后核对完整来源／目标／路径／阻塞／有效期，再明确确认。任一相关文件（含回收站）可打开本人的批量记录。名单不从草稿恢复，切换范围后重新选择；结果不明时先核对记录。

正常结构升级94→95新增不可改写的固定计划与完成证据。沿用单文件授权和事务命令，不新增管理员权限。真实Web／共享Taro H5走实际HTTP／PG；微信、抖音与Android保持完整目标，正式平台、云、模型和生产验收继续开放。当前23项（14 P0／9 P1），5项移出。

当前源码检查：五个选定HTTP／PostgreSQL套件51条通过记录、Web379项及共享移动465项测试通过；全项目类型、Web／微信／抖音／Android JS构建通过。实际Web／共享H5各完成三项操作及历史回执查询。6张PNG、2条本人验证后的执行MP4及2个明确标注的三截图导览GIF已更新。旧121完整回归／runtime／开发APK与旧126证据保留原来源，不标为当前127产物；完整23项工作包及正式平台／云／模型／生产验收仍开放。

[设计与使用](docs/development/127-file-batch-plans.md) · [实际验证](docs/quality/127-file-batch-verification.md) · [本轮及全部23项余项](docs/delivery/05-functional-closure-127.md)

![批量文件整理实际回执](docs/media/screenshots/file-batch-web-move.png)

[Web实际录屏](docs/media/videos/file-batch-web.mp4) · [共享移动实际录屏](docs/media/videos/file-batch-mobile.mp4) · [移动三场景截图导览GIF](docs/media/gifs/file-batch-mobile.gif)

Increment127 completes shared four-client batch file operations: select 1–50 exact files → persisted inventory → human acknowledgement and recent MFA → atomic move/trash/untrash → durable item receipts. A late child failure rolls back every file and successful child fact. Original formal heads and content history stay fixed.

Usage: select loaded files in the file center, choose an operation and provide a reason; a move additionally selects a writable actual directory in the same project and classification. Review the fixed source/target/path/retention inventory and expiry, explicitly confirm, then reopen the result from any related file, including a trashed one. Selection and verification are not restored from drafts. After an uncertain result, inspect persisted history before trying again.

Normal schema94→95 upgrade adds guarded immutable plans/receipts while preserving original schema and business data. Ordinary file authority and commands remain in force. Real Web and shared Taro H5 use the native HTTP/PostgreSQL fixture; WeChat, Douyin and Android keep their full target scope. Platform, real cloud/model and production acceptance remain open: 23 packages (14 P0/9 P1) and five exclusions.

Current source-bound checks passed: five selected native HTTP/PostgreSQL suites (51 pass records), 379 Web tests, 465 shared-mobile tests, workspace types and Web/WeChat/Douyin/Android JS builds. Actual Web/shared H5 each complete all three actions and reopen durable receipts. Six PNGs, two post-MFA execution MP4s and two explicit three-screenshot-tour GIFs are updated. The old121 full/runtime/development APK and126 evidence retain their original sources; they are not current127 artifacts. All 23 work packages and formal platform/cloud/model/production acceptance remain open.

[Design and usage](docs/development/127-file-batch-plans.md) · [Executed checks](docs/quality/127-file-batch-verification.md) · [This increment and all 23 remaining packages](docs/delivery/05-functional-closure-127.md)

[Actual Web recording](docs/media/videos/file-batch-web.mp4) · [Shared mobile recording](docs/media/videos/file-batch-mobile.mp4) · [Three-scenario screenshot-tour GIF](docs/media/gifs/file-batch-mobile.gif)

## 已发布历史 / Published history

### Increment126 · 原已发布费用付款核销

增量126接通“已确认费用 → 核对实际付款 → 一次登记与核销 → 资金详情／费用余额”。支持供应方部分核销、人工异币和准确批准员工垫付报销。付款总额与本次核销额独立填写，多余款保留未分配；原费用金额保持。一个PG事务组合普通资金创建、登记和分配，最后失败完整撤销业务写入。

使用：费用详情 → “登记付款并核销费用” → 填实际时间／总额／币种／核销额 → 选择同一供应方或已关联批准垫付明细 → 固定付款凭证 → 明确核对并验证本人 → 确认 → 核对资金分配历史与费用待结余额。异币另填费用原币额、实际汇率与来源。页面不预填实际金额、不发起银行转账、不自动完成业务。

Web及共享微信／抖音／Android页面已接入准确费用头、完整组合回执与现有幂等流程。移动只恢复按本人权限和准确费用隔离的白名单文字，付款凭证、收款引用、报销选择、MFA与人工确认重新核对。schema94保持；完整公司制度、正式平台／云／模型／生产验收继续开放。

[设计和使用](docs/development/126-cost-payment-settlement.md) · [实际检查](docs/quality/126-cost-payment-verification.md) · [本轮与全部23项余项](docs/delivery/05-functional-closure-126.md)

![实际付款核销](docs/media/screenshots/cost-payment-web-supplier.png)

[Web实际录屏](docs/media/videos/cost-payment-web.mp4) · [移动实际录屏](docs/media/videos/cost-payment-mobile.mp4) · [移动截图导览GIF](docs/media/gifs/cost-payment-mobile.gif)

当前检查：九个选定HTTP／PG套件140条通过记录，Web352项、共享移动438项、类型检查和Web／双小程序／Android JS构建通过。实际Web／H5各完成三类付款：供应方HKD60核销40、异币USD13核销6.50对应HKD50、员工HKD30核销25，原费用合计仍HKD300。MP4录首个本人验证后场景；GIF明确为三张真实截图导览。旧121完整回归／runtime／开发APK及125原证据保留，不标为当前产物。当前23 active（14 P0／9 P1）、5 excluded，见[范围](docs/delivery/04-current-scope-and-acceptance.md)。

Increment126 connects a confirmed expense to explicitly reviewed actual cash and settlement in one transaction. It supports partial supplier payments, reviewed foreign-currency settlement and an exact linked approved employee advance. Total cash and this expense's allocated cash are separate; extra cash stays unassigned and the original incurred expense is preserved. Existing create/record/allocate commands, limits, history, audit, Outbox and idempotency rules remain active; a late failure rolls back every business write.

Usage: expense details → record actual payment and settle → enter actual Hong Kong time, currency, total cash and allocation → choose the same supplier revision or exact approved employee-advance line → select formal fixed evidence → acknowledge both actual cash and settlement with recent MFA → confirm → inspect ordinary payment history and cost balances. Foreign settlement additionally requires the cost-currency amount, actual conversion rate and source. This records completed facts; it does not transfer bank funds or complete the business automatically.

Web and shared WeChat/Douyin/Android pin the exact cost version/revision/hash and validate the full compound receipt. Mobile drafts restore bounded text only, isolated by current actor authority and exact expense basis; payee/claim/evidence selection, MFA and acknowledgements require fresh review. Schema94 stays unchanged. Company policy, complete business journeys and formal platform/cloud/model/production acceptance remain open.

[Design and usage](docs/development/126-cost-payment-settlement.md) · [Executed checks](docs/quality/126-cost-payment-verification.md) · [Current work and all 23 remaining packages](docs/delivery/05-functional-closure-126.md)

Current source-bound checks passed: nine selected native HTTP/PostgreSQL suites (140 pass records), 352 Web tests, 438 shared-mobile tests, workspace types and Web/WeChat/Douyin/Android JS builds. Real Web/H5 each exercise supplier HKD60/40 allocation, USD13/6.50 cash allocation against HKD50, and employee HKD30/25 allocation; original expenses stay HKD300. MP4 records only the first post-MFA flow; GIF explicitly tours three actual screenshots. The old121 full/runtime/development APK and125 evidence keep their original binding, rather than becoming current artifacts. All23 packages and five exclusions remain explicit under the [current scope](docs/delivery/04-current-scope-and-acceptance.md).

[Actual Web recording](docs/media/videos/cost-payment-web.mp4) · [Shared mobile recording](docs/media/videos/cost-payment-mobile.mp4) · [Screenshot-tour GIF](docs/media/gifs/cost-payment-mobile.gif)




增量125接通“批准合同／采购／报销 → 核对实际发生 → 费用确认与准确来源关联 → 实际报表”。员工在业务详情填写实际金额、日期、固定供应方、凭证和项目／公司分摊，明确核对并验证本人后，一次提交；失败完整回滚。批准金额不会自动生成费用，付款另行登记。

Web、微信、抖音与Android共享业务页面已接入。来源版本、批准修订和摘要固定，费用范围、分类、币种由服务核对；重复提交复用原结果，旧依据、额度争用、撤权和近期MFA不足被拒绝。移动文字草稿按本人授权与准确来源隔离，凭证、本人验证及核对选项不从草稿恢复。

使用：批准业务详情 → “登记实际费用并关联” → 录入实际事实及分摊 → 选择正式凭证 → 明确核对／验证本人 → 确认 → 费用详情／操作历史／报表。本轮更新实际应用代码，继续schema94。

[设计和使用](docs/development/125-business-cost-recording.md) · [实际检查](docs/quality/125-business-cost-verification.md) · [全部23项待完成](docs/delivery/03-goal-gap-assessment.md)

![实际费用与项目公司分摊](docs/media/screenshots/business-cost-web-recorded.png)

[Web实际录屏](docs/media/videos/business-cost-web.mp4) · [移动页面实际录屏](docs/media/videos/business-cost-mobile.mp4) · [移动截图导览GIF](docs/media/gifs/business-cost-mobile.gif)

Web345项、共享移动436项及七个选定原生HTTP／PG套件、当前客户端类型和编译检查见本轮记录。Web／Taro H5分别实际执行三类来源费用并核对报表75.03＝项目60.00＋公司15.03。MP4录制首个来源在本人验证完成后的操作；GIF为三张真实截图导览。完整业务、正式平台／云／模型／生产验收仍开放，当前23 active（14 P0／9 P1）、5 excluded，详见[当前范围](docs/delivery/04-current-scope-and-acceptance.md)。

Increment125 connects approved contracts, purchases and claims to explicitly reviewed actual expenses, exact source associations and actual reports. A human supplies the actual amount/date, a fixed supplier revision, formal evidence and project/company shares, then acknowledges the facts with recent MFA. One transaction creates, confirms and links the cost; any failure rolls everything back. Approval does not automatically create incurred expense or bank cash.

Web and shared WeChat/Douyin/Android pages pin the source version, approved revision/hash and currency. The server derives scope/classification, checks current authority and the ordinary source ceiling, and preserves idempotency, journals, audit and Outbox facts. Mobile drafts restore permitted text only, isolated by actor authority and exact source basis; evidence, MFA and acknowledgements are not restored.

Usage: approved business details → record actual expense → enter actual facts/shares → choose formal evidence → explicitly review and verify yourself → confirm → inspect ordinary expense history and reports. This changes application code at unchanged schema94.

[Design and usage](docs/development/125-business-cost-recording.md) · [Executed checks](docs/quality/125-business-cost-verification.md) · [All23 remaining packages](docs/delivery/03-goal-gap-assessment.md)

Current checks cover345 Web and436 portable mobile tests, seven selected native HTTP/PostgreSQL suites, workspace types and current Web/WeChat/Douyin/Android JS compilation. Real Web/H5 flows record all three source kinds and verify75.03 actual expense equals60.00 project plus15.03 company shares. MP4 records the first source after MFA; GIF is a labelled three-screenshot tour. Current Android JS is not a signed APK; prior121 full/runtime/APK evidence retains its original scope. All23 packages and five exclusions remain explicit under the [current scope](docs/delivery/04-current-scope-and-acceptance.md).

## 已发布历史 / Published history

增量124：项目内六类业务的固定范围新建、查询与返回，以及共享移动订阅管理和账期操作，详见[设计](docs/development/124-project-business-journeys.md)与[核验](docs/quality/124-project-business-verification.md)。

增量123已接通复杂 Word 的正文链路：表格、引用页眉页脚、脚注尾注、批注、文本框、文字修订和字段缓存进入固定版本的预览、检索、比较与秘书资料读取。插入／删除／移动保留标记，字段不执行、不自动接受修订；新 `docx-v2` 与旧 `text-v1` 结果分别保存。

使用：Web／Android 上传 DOCX → 原件扫描及副本验证 → 独立正文 Worker 提取 → 搜索正文中的条款／批注 → 查阅该版本正文；在文件详情人工选择两个正式版本进行比较，也可在秘书会话中明确选择此版本作为资料。微信与抖音共用查询／比较页面。提取源文件上限8 MiB，提取文本上限2 MiB；上传容量上限和原件能力不因此改变。

本轮更新实际应用源码和正常结构升级0094，保持旧业务及旧提取证据。Web333项、移动端429项、格式解析70项与选定HTTP／PG47项已通过；完整执行边界及页面检查见下方验证记录。保留121完整回归、runtime测试与Android开发APK的原来源，不将旧APK标为123。仍23项待完成（14 P0／9 P1），5项移出；PDF／OCR、Office创建编辑和真实业务样本验收继续开放。

[设计与使用](docs/development/123-docx-text-extraction.md) · [本轮实际检查](docs/quality/123-docx-text-verification.md) · [全部待完成项](docs/delivery/03-goal-gap-assessment.md)

![Word 修订与表格](docs/media/screenshots/docx-text-web-revisions.png)

![实际截图导览](docs/media/gifs/docx-text-web.gif)

[Web 实际录屏](docs/media/videos/docx-text-web.mp4) · [共享移动页面录屏](docs/media/videos/docx-text-mobile.mp4)

Increment123 connects complex Word text to exact-version previews, current-head search, full text comparison and selected secretary sources. Referenced headers/footers, footnotes/endnotes/comments, table cells, textboxes, inserted/deleted/moved prose and inert field caches are included. The new `docx-v2` identity preserves existing `text-v1` evidence and queued execution semantics.

Usage: upload DOCX on Web/Android → scan and verify an exact replica → run the independent text worker → search a clause or comment → open that formal version's text. Explicitly choose two versions for comparison, or select the exact file version in a secretary conversation. WeChat/Douyin share the read/compare pages. Extraction is bounded to8 MiB source and2 MiB output; it does not change upload limits. Revisions remain unaccepted, fields are not executed, caches can be stale; original layout, inherited styles and pagination require the original.

Current source changes include normal schema upgrade0094.333 Web,429 portable mobile,70 parser and47 selected actual HTTP/PG results passed. See the executed-check record for precise build/browser scope. Increment121 full regression, runtime tests and development APK remain bound to their original sources; that APK is not a123 artifact. All23 packages (14 P0/9 P1) and five exclusions remain. PDF/OCR, Office creation/editing and real business-sample acceptance stay open.

[Design and usage](docs/development/123-docx-text-extraction.md) · [Executed checks](docs/quality/123-docx-text-verification.md) · [All remaining work](docs/delivery/03-goal-gap-assessment.md)

## 已发布历史 / Published history

增量122接通服务事件与文件存储待办：从首页进入原业务详情，解决事件后退出待办；重试已有失败副本后继续显示待验证，完整校验成功再消除。微信、抖音和Android共用的文件页面新增重试、原因确认和准确回执核对。

使用：首页 → 我负责的未结事件／我创建的文件存储待办 → 核对当前资料 → 在详情明确处理 → 返回首页刷新。仅统计本人负责的事件或本人创建、当前有权查阅的文件；受影响服务必须全部可读，目录状态和当前正式版本也重新核对。

本轮采用明确范围的源码验证：Web330项、共享移动端427项，以及选定后端集成、四端类型检查、小程序编译和实际Web／Taro H5流程。增量121完整回归、runtime56项和Android开发APK保留原提交绑定；旧APK不标为122。本轮无结构升级，继续使用schema93。真实云／模型／平台／生产验收继续独立开放。

仍23项待完成（14 P0／9 P1）、5项移出、八项draft Skill。排除范围继续按[当前范围](docs/delivery/04-current-scope-and-acceptance.md)执行，仅移出AI费用控制；秘书、TG、授权、隔离、审计和技术资源限制保留。

[设计与使用](docs/development/122-operations-workbench.md) · [实际检查记录](docs/quality/122-operations-workbench-verification.md) · [全部待完成项](docs/delivery/03-goal-gap-assessment.md)

![业务待办](docs/media/screenshots/operations-workbench-web-summary.png)

![实际截图导览](docs/media/gifs/operations-workbench-web.gif)

[Web实际视口录像](docs/media/videos/operations-workbench-web.mp4) · [移动端录像](docs/media/videos/operations-workbench-mobile.mp4)

Increment122 connects assigned incidents and creator-owned file storage work to the business desk. Resolve an incident in its existing editor; retry an existing failed copy in file details. Queued copies remain pending until complete verification succeeds. The shared WeChat, Douyin and Android file page now includes the missing retry form and exact receipt checks.

Usage: home → assigned incidents or files you created → re-read the current details → explicitly resolve or request copying → return home and refresh. Every affected service must be readable. File permissions, the complete active directory chain and the exact current content version are rechecked; another reader does not inherit creator work.

Verification is explicitly scoped:330 Web tests,427 portable mobile tests, selected backend integration suites, four-client shared type checks, mini-program builds and actual Web/Taro H5 journeys. Increment121 full regression,56 runtime tests and the development Android APK retain their original source binding. The old APK is not relabelled122. Schema93 is unchanged. Real cloud/model/platform/production acceptance remains separate.

All23 packages (14 P0/9 P1), five exclusions and eight draft Skills remain. Follow the [current scope](docs/delivery/04-current-scope-and-acceptance.md): only AI fee controls are excluded; secretary/TG authorization, isolation, audit and technical resource limits remain required.

[Design and usage](docs/development/122-operations-workbench.md) · [Executed checks](docs/quality/122-operations-workbench-verification.md) · [All remaining work](docs/delivery/03-goal-gap-assessment.md)

![Business desk](docs/media/screenshots/operations-workbench-web-summary.png)

![Actual screenshot tour](docs/media/gifs/operations-workbench-web.gif)

[Actual Web viewport recording](docs/media/videos/operations-workbench-web.mp4) · [Mobile recording](docs/media/videos/operations-workbench-mobile.mp4)

## 已发布历史 / Published history

增量121已接通异币退款的草稿、人工登记、原付款本金扣减、实际币种现金汇总和全额冲销。原付780 HKD、实收100 USD时，现金记录100 USD，原款扣减780 HKD；金额、人工汇率、凭证版本与操作历史分别固定。四端入口使用相同协议。

Increment121 adds actual foreign-currency refund drafts, explicit human confirmation, original-principal limits, received-currency cash reporting and full reversal across all four clients. For 780 HKD originally paid and 100 USD actually refunded, cash records 100 USD while the source principal decreases by 780 HKD. Exact amounts, reviewed rate, evidence versions and history remain pinned.

使用：打开实际付款 → 起草收到退款 → 选择实际实收币种，填写原本金／实际汇率／凭证 → 保存草稿 → 重新核对原付款当前余额并人工确认登记。当前仅使用未分配、未预留原本金；费用／合同异币归属继续待完成，界面与服务端均拒绝越过该边界。冲销保留原实收凭证并恢复原本金；不自动处理汇兑损益或手续费。

Usage: open the original outgoing payment, draft a received refund, enter actual currency and original principal/rate/evidence, then save. Re-read current source availability and explicitly confirm with MFA. Only unallocated, unreserved principal is supported. Foreign expense/contract attribution remains open and is rejected by this protocol. Reversal preserves original evidence and restores principal; no automatic exchange gain/loss or fee posting occurs.

本轮包含完整后端／客户端回归、92→93正常结构升级、实际Web／Taro H5操作和截图／MP4／GIF。Android为开发包检查，JVM缓存状态单独披露；没有真机、模拟器或实网性能测试。327份旧媒体及原证据保留。仍23项待完成（14 P0／9 P1）、5项移出，八项Skill仍draft。仅AI费用控制移出，秘书、TG、授权、隔离、审计与技术资源限制保留。

Checks bind current backend/client sources, a populated 92→93 normal schema upgrade and actual Web/Taro H5 journeys with screenshots, MP4 recordings and GIF tours. Android is a development artifact inspection with JVM cache status disclosed; no physical device, emulator or network benchmark is used. All 327 older media and prior proof bytes are retained. All 23 open packages (14 P0/9 P1), five exclusions and eight draft Skills remain. Only AI fee controls are excluded; secretary/TG authorization, isolation, audit and technical resource limits remain required.

本轮检查 / Checks: Go 244个顶层用例、1535条通过结果；Web 317；共享移动端 414；runtime 56；JVM 26（缓存复用 / cached）。正式Linux／云／模型／平台／生产验收仍独立开放。

[设计与使用 / Design and usage](docs/development/121-actual-foreign-refunds.md) · [验证 / Verification](docs/quality/121-refund-verification.md) · [全部未完成项 / Remaining](docs/delivery/03-goal-gap-assessment.md)

![异币退款 / Foreign refund](docs/media/screenshots/refund-fx-web-recorded.png)

![实际页面 / Actual UI](docs/media/gifs/refund-fx-web.gif)

[Web MP4](docs/media/videos/refund-fx-web.mp4) · [移动端 / Mobile MP4](docs/media/videos/refund-fx-mobile.mp4)

增量120已将 XLSX／PPTX 接入四端的固定版本正文预览、当前版本检索、全文比较和秘书资料预览。Excel保留单元格坐标、隐藏标识、公式文字和可能过期的文件缓存；PPT包含幻灯片文字和讲者备注。公式不计算，排版／图像查原件。原件8MiB、派生正文2MiB有界，不改120GB普通文件上传设计上限。

Increment120 adds exact-version XLSX/PPTX text previews, current-head search, complete text comparisons and selected secretary context across all four clients. XLSX retains cell coordinates, hidden-content labels, inert formulas and potentially stale cached values; PPTX includes slide text and speaker notes. Original files remain intact. Text extraction is bounded to8MiB originals/2MiB output; the ordinary120GB upload design is separate.

使用：正常上传并扫描通过 → 等待正文提取 → 搜索工作资料／查阅此版本正文；文件详情明确选择两个版本后比较；秘书资料明确选择准确版本后预览加入。微信、抖音和Android共用Taro页面；不同提取方式分别固定原件／正文摘要，历史提取终态保留。

Usage: upload and pass scanning, wait for indexing, then search and open the exact-version text. Choose two formal versions in file details to compare; select an exact version in a secretary conversation to preview and bind it. WeChat, Douyin and Android share Taro pages. Every derivative retains its original and text digests; prior terminal evidence remains immutable.

本轮重新核对完整后端、客户端和实际Web／H5页面，执行91→92正常结构升级并保留原记录。Android仅开发包／内容检查，JVM缓存状态如实记录；受控对象与资料读取不代替真实云或Codex／Skill验收。旧316份已发布媒体及原证据保留。23项待完成（14 P0／9 P1）、5项移出和八项draft Skill不变；仅AI费用控制移出，秘书、TG、授权、审计、隔离和技术限制保留。

Fresh checks cover current backend/client sources and real Web/Taro H5 pages, plus a populated91→92 normal schema upgrade. Android proof is a development artifact inspection, with JVM cache status disclosed. Controlled objects and source retrieval do not establish live cloud/model/Skill acceptance. All316 prior media retain their published bytes. Increment119 release archives retain their historical source/schema91 binding; deployment of this source requires a new schema92 package. All23 packages (14 P0/9 P1), five exclusions and eight draft Skills remain open. Only AI fee controls are excluded.

本轮验证 / Checks: Go 242个顶层用例、1526条结果；Web 313；共享移动端 / shared mobile 409；运行器 / runtime 56；JVM 26（Gradle缓存复用 / cached results）。Android使用披露的单worker Metro调用，保留完整原生构建／包内检查。 / Android uses a disclosed single-worker Metro invocation with native build and artifact checks intact.

[设计与使用 / Design and usage](docs/development/120-office-text-extraction.md) · [本轮验证 / Verification](docs/quality/120-office-text-verification.md) · [全部未完成项 / Remaining](docs/delivery/03-goal-gap-assessment.md)

![Excel 正文 / XLSX preview](docs/media/screenshots/office-text-web-xlsx.png)

![实际页面演示 / Actual UI demo](docs/media/gifs/office-text-web.gif)

[Web MP4](docs/media/videos/office-text-web.mp4) · [移动端演示 / Mobile demo](docs/media/videos/office-text-mobile.mp4)

增量119新增原生服务器发布工程：准确清单与完整性校验、三个Linux程序／Web／独立运行器完整打包、版本化私有配置、维护入口、受管服务停止／结构升级／切换／就绪检查、同结构应用回退及中断处置，并提供手动原生CI工作流。

Increment119 adds native server release engineering: exact inventories and integrity checks, three Linux executables plus Web/runtime packaging, versioned private configuration, maintenance gating, managed service stop/upgrade/switch/readiness, schema-compatible application rollback and interrupted-operation recovery, with a manual native CI workflow.

使用顺序：构建新包 → 从可信回执核对完整摘要 → 离线inspect → 准备服务器身份／HTTPS／独立配置 → stage → status → 以准确当前版本activate；中断后按操作编号明确recover。正式CI要求干净提交，本地带本轮改动的检查包不冒充正式CI产物。

Usage: build a new package, verify its complete digest from a trusted receipt, inspect offline, prepare server identities/HTTPS/private configuration, then stage, status and activate against the exact expected current release. Recover interruptions by exact operation ID. Formal CI requires a clean commit; the local changed-tree inspection package is explicitly identified.

业务源码保持已发布118，复用其完整回归和316份媒体的原证据；本轮不重录页面。新增发布工具测试与实际包检查另行记录。Windows使用明确的指针／进程测试替身，没有执行Linux链接、systemd、HTTPS或生产PG；真实Runner、正式发布产物及服务器验收仍GAP-24／25／26。23项待完成（14 P0／9 P1）、5项移出和八项draft Skill不变；仅AI费用控制移出。

Application sources remain exactly at published118, retaining its original full regression and316 media. New release-tool tests and actual archive checks have separate records. Windows uses explicit pointer/process test doubles; Linux symlinks, systemd, HTTPS and production PG were not executed. Real Runner, formal artifacts and server acceptance stay open under GAP-24/25/26. All23 active packages (14 P0/9 P1), five exclusions and eight draft Skills remain; only AI fee controls are excluded.

[发布设计 / Design](docs/development/119-native-production-release.md) · [操作手册 / Runbook](docs/operations/03-native-release-runbook.md) · [验证 / Verification](docs/quality/119-native-release-verification.md) · [全部未完成项 / Remaining](docs/delivery/03-goal-gap-assessment.md)

增量118已接通四端付款手续费依据：从实际资金列表选择已登记手续费付款和整条费用原分配，核对完整双币依据、准确版本与摘要，明确确认及MFA后保存。误关联通过独立撤销记录纠正；关联、撤销均不新增费用或现金，不改变原报表金额。

Increment 118 connects actual payment fee evidence across four clients. Select recorded fee cash and its original incurred-cost allocation, review both currency axes and exact source versions/hashes, then confirm explicitly with MFA. A separate immutable revocation corrects a mistaken association. Neither action creates expenses/cash or changes original report amounts.

使用：先确认真实手续费费用、登记实际资金并核销 → 原付款详情 → 查阅手续费依据 → 关联手续费依据 → 选择实际资金（或同笔付款）及原分配 → 核对凭证、填写依据、明确确认和MFA → 查看历史；错误关联可明确撤销。原付款、手续费资金及费用须同管理项目、同分类。过期资料先刷新，结果未知先核对历史。

Usage: confirm the actual fee cost, record cash and allocate it first. Open the original payment, expand fee evidence, select actual fee cash (or the same payment) and its root allocation, review the source receipts, enter a reason and confirm with MFA. Correct mistakes through explicit revocation. All three facts must share management project and classification. Refresh changed sources; inspect history before retrying an uncertain result.

当前仍23项工作包（14 P0／9 P1）、5项移出、8项draft Skill。GAP-03／18增加本轮手续费依据整理；公司财务口径、汇兑差额、异币实收退款和完整四端旅程继续开放。仅AI费用控制移出；秘书、TG、授权、审计、隔离及技术资源限制保留。

All 23 packages (14 P0/9 P1), five exclusions and eight draft Skills remain. This adds fee evidence within GAP-03/18; company accounting policy, exchange differences, other-currency refunds and complete client journeys stay open. Only AI fee controls are excluded; secretary, TG, authorization, audit, isolation and technical limits remain required.

本轮当前源码：后端240顶层／1492条结果，Web311、共享移动407、运行器56；八项客户端命令、两小程序各20页，Web／H5各14组实际页面与API检查。新增6 PNG、2静音MP4和2截图导览GIF，保留306份旧媒体。Android开发包18＋3项静态检查，26条JVM来自Gradle缓存；正常90→91升级保留18类原记录，开发服务已按准确源码重载，独立测试PG关闭。两个Linux目标仅交叉构建；没有设备、模拟器、真实云／模型／平台发布或生产验收声明。

Current source: 240 backend top-level tests/1492 result records, Web 311, shared mobile 407, runtime 56; eight client commands, 20 routes per miniapp, and 14 actual UI/API groups per Web/H5. New media: six PNGs, two silent MP4s and two screenshot-tour GIFs; 306 older media remain exact. The development APK passes 18+3 static checks; 26 JVM results are from actual Gradle cache. Normal90→91 upgrade preserves18 original fact groups; attested development services reload and the owned test PG closes. Two Linux artifacts only cross-build. No device, emulator, live cloud/model, platform publication or production acceptance is claimed.

[方案与使用 / Design](docs/development/118-payment-fee-evidence.md) · [核验 / Verification](docs/quality/118-payment-fee-verification.md) · [截图／录屏／GIF / Media](docs/media/README.md) · [全部未完成项 / Remaining](docs/delivery/03-goal-gap-assessment.md)

增量117已接通完整合同正文起草与人工采用：员工选择准确合同原修订及新文件位置，秘书通过现有扫描和提交流程生成完整文本／Markdown文件。任务页面显示全文、准确版本与SHA-256，员工核对后明确采用，系统保存一条正常合同新修订，只替换正文附件，保留原商业条件。

Increment 117 connects complete contract-body drafting to separate human adoption. A human selects an exact contract revision and new-file destination; ordinary staging, scanning and commit tools create the complete text/Markdown file. The task shows its full text, precise version and SHA-256. Explicit human review saves a normal contract revision that changes only its draft-body attachment and preserves commercial facts.

使用：本人私有秘书会话 → 新建或更新文件 → 选择准确新文件目录和名称 → 选择合同正文依据并加入请求 → 发送 → 任务进度阅读全文 → 勾选本人核对、填写依据 → 采用完整合同正文。会话、合同、目录须同项目同分类，正文最多48KiB。取消、撤权、原合同变化或文件哈希不符会阻止采用；结果未知先重新读取。

Usage: open a private secretary conversation, choose the file task and exact new-file destination, bind the original contract, and send. Read the complete body in task progress, explicitly acknowledge review, enter a reason and adopt. Conversation, contract and directory must share project and classification; the complete file is limited to 48 KiB. Cancellation, revoked authority, changed facts or mismatched file hashes block adoption. Re-read an uncertain result before retrying.

仍有23项工作包（14 P0／9 P1）、5项移出、8项draft Skill。GAP-04／12／18仅增加本轮完整文本合同附件流程；更多OA正文与Office／PDF／OCR、真实Codex／Skill质量、云和正式平台／生产验收继续开放。秘书没有合同采用、送审、签署或生效工具。仅AI费用控制移出，授权、审计、隔离及技术资源限制保留。

All 23 packages (14 P0/9 P1), five exclusions and eight draft Skills remain. This closes a bounded text-contract attachment path within GAP-04/12/18; wider OA/Office/PDF/OCR documents, real Codex/Skill quality, cloud and formal platform/production acceptance stay open. The model has no adoption, approval, signing or activation tool. Only AI fee controls are excluded; authorization, audit, isolation and technical limits remain.

当前源码：后端239顶层／1485条结果，Web303、共享移动399、运行器56；八项客户端命令、微信／抖音各20页。Web与Taro H5各25组真实页面／API检查。新6 PNG、2静音MP4、2截图导览GIF，296份旧媒体保持原字节。当前开发APK通过18＋3静态检查，26条JVM来自Gradle缓存；未运行设备或模拟器。另验证已发布116的实际合同旅程正常89→90升级，18张原事实表不变；原生开发服务按准确源码重载，最终耐久测试PG关闭。两个Linux目标仅交叉构建。 两次早期Web尝试的临时录屏帧被覆盖，未保留且不计最终证据；原记录和归档缺失说明保留，最终本轮素材完整。

Current source: 239 backend top-level tests/1485 result records, Web 303, shared mobile 399, runtime 56; eight client commands and 20 routes per miniapp. Web and Taro H5 each pass 25 actual UI/API groups. New media: six PNGs, two silent MP4s and two screenshot-tour GIFs; 296 older media remain byte-exact. The current development APK passes 18+3 static checks; 26 JVM results are from the actual Gradle cache. No device or emulator runs. A published116 contract journey verifies the normal89→90 upgrade with 18 original fact tables unchanged. Attested development services reload and the final durable test PG closes; two Linux targets only cross-build. Temporary recording frames from two earlier Web attempts were overwritten and are unavailable, with no final-evidence credit. Their original records and retention-failure disclosure remain; the final current media are complete.

[方案与使用 / Design](docs/development/117-contract-body-drafting.md) · [核验 / Verification](docs/quality/117-contract-body-verification.md) · [截图／录屏／GIF / Media](docs/media/README.md) · [全部未完成项 / Remaining](docs/delivery/03-goal-gap-assessment.md)

增量116已接通四端实际付款双币核销：人工固定费用原币金额、实际汇率方向及凭证来源，以付款币核对现金，以费用原币核对费用和员工垫付。部分释放、退款及全额冲销保留两套金额和对齐项目份额，重新加锁核对当前余额，最后一笔处理准确尾差。原始费用／现金事实、历史报价及完成导出保持不变。

Increment 116 connects actual cross-currency payments to incurred costs across Web, WeChat, Douyin and Android. A human fixes the cost amount, actual payment-units-per-cost-unit rate and evidence source. Cash balances use payment units; costs and employee claims use cost units. Partial releases, refunds and full reversals preserve both axes and aligned project shares, recheck locked current balances, and consume the exact final remainder. Original expense/cash facts, quotation history and completed exports stay fixed.

使用：付款与结算 → 已登记原付款 → 分配费用结算 → 选择准确费用（员工收款先选择批准垫付行）→ 输入付款币本金、费用原币金额、实际汇率及凭证来源 → 核对双币并完成MFA → 确认。释放或退款引用原正向分配，核对当前双币余额和显示的回转金额；未知结果先刷新流水。

Usage: open a recorded outgoing payment, choose 分配费用结算 and an actual confirmed cost (for an employee, first select the approved advance line). Enter payment principal, cost units, actual rate and evidence source, acknowledge both axes and confirm with recent MFA. For releases/refunds, select the original positive allocation and review the current dual balances and inverse amount. Refresh the ledger before retrying an uncertain result.

仍23项工作包（14 P0／9 P1）、5项移出、8项draft Skill。公司财务制度采纳、手续费／汇兑差额、与原付款异币的实收退款及完整GAP-03／18旅程继续开放。实际结算汇率不会自动选用报告估值汇率。仅AI费用控制移出；秘书、TG、授权、审计、隔离及技术限制保留。

All 23 packages (14 P0/9 P1), five exclusions and eight draft Skills remain. Company accounting policy adoption, fees/exchange differences, refunds received in another currency and full GAP-03/18 journeys remain open. Actual settlements never automatically select a reporting FX book. Only AI fee controls are excluded; secretary, TG, authorization, audit, isolation and technical limits remain required.

当前源码：后端238顶层／1477条结果，Web294、共享移动390、运行时55；八项客户端命令、双小程序各20页。Web和Taro H5各6组真实页面／API检查；6 PNG、2静音MP4、2截图导览GIF，286份旧媒体保留原字节。当前开发APK通过18＋3静态检查，26条JVM来自Gradle缓存。另以已发布115的真实现金用例验证schema88→89正常升级，14张原事实表内容不变；开发服务已按准确源码重载，独立耐久PG关闭。两个Linux目标仅交叉构建，不代表真实云／模型／TG、正式平台或生产验收。

Current source: 238 backend top-level tests/1477 result records; Web 294, shared mobile 390, runtime 55. Eight client commands pass and both miniapps retain 20 routes. Web and Taro H5 each pass 6 actual UI/API groups. New media: 6 PNGs, 2 silent MP4s and 2 screenshot-tour GIFs; 286 older media retain their bytes. A current development APK passes 18+3 static checks; 26 JVM results are from Gradle cache. A separate published 115 cash journey verifies the normal 88→89 upgrade with 14 original fact tables unchanged. Development services reload to exact current sources and the owned durable test PG closes. Two Linux targets only cross-build; live cloud/model/TG, formal platform and production acceptance remain open.

[方案与使用 / Design](docs/development/116-cross-currency-settlement.md) · [验证 / Verification](docs/quality/116-cross-currency-settlement-verification.md) · [截图／录屏／GIF / Media](docs/media/README.md) · [全部未完成项 / Remaining](docs/delivery/03-goal-gap-assessment.md)

增量115已接通四端受控人工跨范围文件整理：员工从实际目录选择跨项目／分类目标，先分析完整清单及普通／AI读取策略变化，再以准确计划摘要、原因、明确声明和近期MFA确认执行。目录树逐项重检，正式内容历史保留；正式业务引用、保留锁、在途任务、分类降级或陈旧依据阻止执行。最终决定及审计不可改写，重复提交返回同一回执。

Increment 115 adds human reviewed file and folder-tree transfers across Web, WeChat, Douyin and Android. Select an actual cross-project/classification destination, analyze the complete fixed inventory and changed ordinary/AI read-policy combinations, then confirm the exact plan with a reason, acknowledgement and recent MFA. Execution rechecks every item and preserves immutable content history. Business references, retention holds, in-flight work, classification downgrades and stale facts block execution. Final decisions and audit evidence remain immutable; idempotent retries return one receipt.

使用：文件与资料 → 实际文件或非根目录 →“拟定跨范围移动”→ 选择实际目标 →“分析跨范围移动”→ 核对全部清单及读取权限变化 → 明确声明、原因及MFA → 确认执行。移动端从回执“打开移动后的资料”；未知结果先刷新本人计划历史，不重复创建。

Usage: open a file or non-root folder in Files, choose 拟定跨范围移动, select an actual destination and analyze. Review the full inventory and read-policy changes, provide a reason and acknowledgement, then confirm with current MFA. On mobile, open the new location from the receipt. Refresh owner history before retrying an uncertain result.

仍有23项工作包（14 P0／9 P1）和5项移出。正式业务引用的跨范围协同、大树／批量策略及完整四端旅程继续GAP-18；AI跨范围工具、预授权及TG披露继续GAP-11。本功能不授予AI新工具。仅排除AI费用控制，秘书、8项Skill、TG、隔离、授权、审计和技术限制保留。

All 23 packages (14 P0/9 P1) and 5 exclusions remain. Transfers involving formal business references, larger/bulk policies and complete four-client journeys remain GAP-18. AI scope-changing tools, preauthorization and TG disclosure remain GAP-11. Only AI fee controls are excluded; secretary, eight Skills, TG, isolation, authorization, audit and technical limits remain required.

当前源码：后端236顶层／1449条结果，Web281、共享移动375、运行时55；八项客户端命令通过，双小程序各20页。Web／Taro H5各6组实际页面与API检查；6 PNG、2静音MP4、2截图轮播GIF，276份旧媒体原样保留。Android开发APK通过18＋3静态检查，26条JVM来自Gradle缓存。原生开发schema87→88，旧AI费用／用量资料保留；独立全耐久测试PG关闭且无临时库，两个Linux交叉构建通过。不声明真机、模拟器、真实云／模型／TG或生产验收。

Current source: 236 backend top-level tests / 1449 records; Web 281, shared mobile 375, runtime 55. Eight client commands pass; both miniapps retain 20 routes. Web/Taro H5 each pass 6 actual UI/API groups. New media: 6 PNGs, 2 silent MP4s and 2 screenshot-tour GIFs; 276 older media retain their bytes. A development APK passes 18 + 3 static checks; 26 JVM results came from Gradle cache. Native development schema upgrades87→88 while legacy AI fee/usage records stay fixed. The full-durability test PG closes without temporary databases; 2 Linux targets cross-build. No device, emulator, live cloud/model/TG or production acceptance is claimed.

[设计与使用 / Design](docs/development/115-file-scope-transfers.md) · [验证 / Verification](docs/quality/115-file-scope-transfers-verification.md) · [截图／录屏／GIF / Media](docs/media/README.md) · [全部未完成项 / Remaining work](docs/delivery/03-goal-gap-assessment.md)

增量114已接通四端业务工作台：本人当前有效审批、本人负责的生效合同到期及已生成订阅账期待核对。三个分组共享原生PG事务快照，先授权计数再展示前5条，点击进入原业务详情。合同使用正式生效修订及香港日期；账期待核对不表示欠款或已扣费。刷新失败隐藏旧汇总，撤权后重新读取清除旧数量与标题。

Increment 114 adds a business workbench across Web and the shared WeChat, Douyin and Android home pages: current assigned approvals, owned effective-contract expiry and generated subscription periods requiring review. One native PG snapshot counts authorized matches before selecting five-item samples. Fixed links open ordinary business details. Contracts use the active revision and Hong Kong dates; period review does not imply debt or an actual charge. Failed refreshes hide old results; refreshed authority removes revoked counts and titles.

使用：登录 → 首页业务待办 → 核对数量与日期 → 点击具体请求、合同或账期 → 在原详情核对当前依据再处理。Web使用“刷新业务待办”，移动端使用“刷新工作台”；超过5条提示到对应业务列表继续查阅。

Usage: sign in, review Business work on Home, open an exact request, contract or billing period, then inspect current facts before acting. Refresh the business desk on Web or the home page on mobile. Samples above five items disclose that additional matches exist; the business lists retain their own filters.

仍有23项工作包（14 P0／9 P1）与5项移出；服务／文件异常等更多聚合、实际存储故障、跨渠道回执、公司规则选用与完整业务旅程继续开放。仅移出AI费用控制；秘书、八项Skill、TG、隔离、授权、审计及技术限制保留。

All 23 packages (14 P0/9 P1) and 5 exclusions remain. Wider service/file aggregation, actual storage failures, cross-channel receipts, company policy adoption and complete business journeys stay open. Only AI fee controls are excluded; secretary, eight Skills, TG, isolation, authorization, audit and technical limits remain required.

当前源码核验：后端235个顶层测试／1435条结果，Web257、共享移动351、运行时55；八项客户端命令重新执行，微信／抖音各20页。Web与Taro H5各6组实际页面／API检查；新增6 PNG、2静音MP4、2截图轮播GIF，266份旧媒体保持原字节。Android开发APK通过18＋3项静态检查，26条JVM来自Gradle缓存。schema保持87，无迁移新增或重跑；独立全耐久原生PG及2个Linux交叉构建已核对。不声明真机、模拟器、真实云／模型／TG或生产验收；旧增量记录保留原日期与范围。

Current-source checks: 235 backend top-level tests / 1435 records; Web 257, shared mobile 351, runtime 55. All eight client commands execute; WeChat/Douyin retain 20 pages each. Web and Taro H5 each pass 6 actual page/API groups. New media: 6 PNGs, 2 silent MP4 recordings and 2 screenshot-tour GIFs; 266 prior media keep exact bytes. A development APK passes 18 + 3 static checks; 26 JVM results came from Gradle cache. Schema stays 87 with no new or replayed migration. Full-durability native test PG and 2 Linux cross-builds are checked. No device, emulator, live cloud/model/TG or production acceptance is claimed. Older records retain their original dates and scope.

[设计与使用 / Design](docs/development/114-business-workbench.md) · [验证 / Verification](docs/quality/114-business-workbench-verification.md) · [截图／录屏／GIF / Media](docs/media/README.md) · [全部未完成项 / Remaining work](docs/delivery/03-goal-gap-assessment.md)

增量113已实现四端文件版本正文比较：人工明确选定两个正式版本，完整正文行差异、前后文与全文分页、末尾换行核对、原件／正文摘要分离及固定比较依据。选择不自动读取；文件／权限／扫描依据变化后拒绝旧页并隐藏旧结果。支持文本、Markdown、CSV、JSON及DOCX主文档正文；更多格式、PDF／OCR、排版与复杂DOCX仍在GAP-04，完整四端业务旅程仍在GAP-18。23项（14 P0／9 P1）及5项移出保持不变；仅移出AI费用控制，秘书、八项Skill、TG、隔离、授权、审计及技术限制继续保留。

Increment 113 adds file version text comparison across Web and the shared WeChat, Douyin and Android pages: explicit exact-version selection, complete derived-text line diffs, context or all-text paging, final-newline checks, separate original/text hashes and pinned comparison identity. Selection alone does not read a diff. Changed file, authority or scan evidence rejects old pages and hides stale results. Text, Markdown, CSV, JSON and DOCX main-body text are supported; wider formats, PDF/OCR, layout and complex DOCX remain GAP-04, with full business journeys under GAP-18. All 23 packages (14 P0/9 P1) and 5 exclusions remain. Only AI fee controls are excluded; secretary, eight Skills, TG, isolation, authorization, audit and technical limits remain required.

操作：文件详情 → 比较两个内容版本 → 选择基础／目标准确版本 → 明确比较 → 选择差异前后文或全部正文并重新比较 → 按页核对。提取正文相同不表示原件相同；遇到依据变化，刷新文件并核对现行资料后重新比较。

Usage: open file details, select exact base/target versions, explicitly compare, choose changes/context or all text, and review the pinned pages. Equal derived text does not imply equal original bytes. Refresh current file metadata and review the selection after a changed-basis conflict.

当前源码核验：后端234个顶层测试／1424条结果，Web238、共享移动332、运行时55；八项客户端命令实际执行，双小程序各20页。Web与Taro H5各6组实际页面／API检查；新增7 PNG、2静音MP4、2 GIF，255份旧媒体保留原字节。Android开发APK通过18＋4项静态检查，26条JVM来自Gradle缓存；schema保持87，无新增或重跑迁移；独立全耐久原生PG及2个Linux交叉构建已核对。不声明真机、模拟器、真实云／模型／TG或生产验收。下方旧增量统计保留原日期与适用范围。

Current-source checks: 234 backend top-level tests / 1424 records, Web 238, shared mobile 332 and runtime 55; all eight client commands execute and both miniapps retain 20 pages. Web and Taro H5 each pass 6 actual page/API groups. New media: 7 PNGs, 2 silent MP4s and 2 GIFs; 255 previous media retain original bytes. A development APK passes 18 + 4 static checks; 26 JVM results came from Gradle cache. Schema remains 87 with no new or replayed migration. Full-durability native temporary PG and 2 Linux cross-builds are checked. No device, emulator, live cloud/model/TG or production acceptance is claimed. Older increment statistics below retain their original dates and scope.

![文件版本正文比较 / File version text comparison](docs/media/gifs/file-comparison-web.gif)

[设计与使用 / Design and usage](docs/development/113-file-version-comparison.md) · [验证与来源 / Verification](docs/quality/113-file-version-comparison-verification.md) · [截图／录屏／GIF / Media](docs/media/README.md) · [全部未完成项 / Remaining work](docs/delivery/03-goal-gap-assessment.md)

增量112已实现四端秘书准确草稿恢复：员工选定已结束请求中的准确草稿，核对差异和摘要后明确创建新任务；固定原目标、基础版本和来源，重新上传、校验与扫描，再通过原有授权计划正式提交。支持文件更新与新文件创建；原任务与回执保持历史事实。依赖变化、扫描隔离、会话撤销、取消及冲突会阻断执行。GAP-04／12中的该子流程已实现，更多格式、全文差异、完整OA附件和真实模型／Skill验收仍开放；23项（14 P0／9 P1）及5项移出不变。仅移出AI费用控制，秘书、八项Skill、TG、隔离、授权、审计和技术限制保留。

Increment 112 adds exact saved-draft recovery across Web and the shared WeChat, Douyin and Android secretary pages. A human selects an ended request’s exact draft, reviews its diff and digest, and explicitly creates a new run. Original target, base and provenance are fixed; execution uploads, verifies and scans fresh bytes before the existing authorized formal commit. Updates and new-file drafts are supported. Dependency changes, quarantine, revoked sessions, cancellation and conflicts stop execution. This completes a subfeature of GAP-04/12; wider formats, full-text diffs, complete OA attachments and real model/Skill acceptance remain open. All 23 packages (14 P0/9 P1) and 5 exclusions remain. Only AI fee controls are excluded; secretary, eight Skills, TG, isolation, authorization, audit and technical limits remain required.

操作：本人私密秘书会话 → 选择文件任务 → 选择原请求与准确草稿 → 核对差异／摘要并勾选声明 → 加入请求 → 明确发送 → 核对新任务来源及真实执行状态。接单不等于上传、扫描或正式提交；来源或基础版本变化时，须人工核对现行内容后发起新编辑。

Usage: open your own private secretary conversation, choose the file task, select the original request and exact draft, review and confirm the diff/digest, add the recovery and explicitly send. Inspect new-run provenance and actual execution state. Admission does not mean upload, scanning or formal commit. Changed sources or bases require human review and a new edit request.

本轮源码核验：后端231个顶层测试／1410条结果，Web219、共享移动313、运行时55；八项客户端命令全部执行，双小程序各20页。Web与Taro H5各5组真实页面／API检查；新增7 PNG、2静音MP4、2 GIF，244份旧媒体保留原字节。Android开发APK通过18＋4项静态检查，26条JVM来自Gradle缓存；普通schema86→87升级、全耐久原生临时PG及2个Linux交叉构建已核对。无真机、模拟器、真实云／模型／TG或生产验收声明。下方旧增量的统计保留原执行日期与适用范围。

Current-source checks: 231 backend top-level tests / 1410 records, Web 219, shared mobile 313 and runtime 55; all eight client commands execute and each miniapp retains 20 pages. Web and Taro H5 each pass 5 actual page/API groups. New media: 7 PNGs, 2 silent MP4s and 2 GIFs; 244 previous media retain original bytes. A development APK passes 18 + 4 static checks; 26 JVM results came from Gradle cache. A normal schema 86 to 87 upgrade, fully durable temporary native PG and 2 Linux cross-builds are verified. No device, emulator, live cloud/model/TG or production acceptance is claimed. Older increment statistics below retain their original dates and scope.

[设计与使用 / Design and usage](docs/development/112-secretary-file-recovery.md) · [验证与来源 / Verification](docs/quality/112-secretary-file-recovery-verification.md) · [截图／录屏／GIF / Media](docs/media/README.md) · [全部未完成项 / Remaining work](docs/delivery/03-goal-gap-assessment.md)

增量111已实现四端合同到期提醒策略：独立读／管理授权、近期MFA、准确版本发布、不可变历史和真实Worker调度。组织策略（包括停用）覆盖部署规则；新策略不补发早于发布业务日的历史阈值，已有通知事实保留。规则修改后须重新确认。GAP-08仍待更多聚合、实际复制故障、跨渠道送达及公司规则选用；全部23项（14 P0／9 P1）与5项移出不变。AI仅移出费用控制，秘书、八项Skill、TG、隔离、授权、审计和技术限制保留。

Increment 111 adds contract expiry reminder policies across Web and the shared WeChat, Douyin and Android pages: separate read/manage authority, recent MFA, fixed-version publication, immutable history and real worker scheduling. An organization policy, including disable, overrides deployment fallback. New rules do not backfill thresholds before their publication business date; existing notification facts remain. Editing a rule requires confirmation again. GAP-08 still includes wider aggregation, real storage failures, cross-channel delivery and actual company rule adoption. All 23 packages (14 P0/9 P1) and 5 exclusions remain. Only AI fee control is excluded; secretary, eight Skills, TG, isolation, authorization, audit and technical limits remain required.

[设计与使用 / Design and usage](docs/development/111-contract-reminder-policies.md) · [验证与来源 / Verification](docs/quality/111-contract-reminder-policies-verification.md) · [全部未完成项 / All remaining work](docs/delivery/03-goal-gap-assessment.md)

当前源码核验：后端230个顶层测试／1396条结果，Web205、共享移动299、运行时55；最终八项客户端命令全部重新执行，微信／抖音各20页。Web与Taro H5各5组真实页面／API检查；新增7 PNG、2静音MP4、2 GIF，原233份媒体保留准确字节。Android开发APK通过18＋4项静态检查，26条JVM来自Gradle缓存。另有本地schema85→86升级、全耐久原生临时PG及2个Linux交叉构建；不声明真机、真实云／模型／TG或生产验收。

Current-source verification: 230 backend top-level tests / 1396 records, 205 Web, 299 shared mobile and 55 runtime tests. All eight final client commands reran; each miniapp retains 20 pages. Web and Taro H5 each pass 5 actual page/API groups. New media: 7 PNGs, 2 silent MP4s and 2 GIFs; 233 previous media retain exact bytes. The development APK passes 18 + 4 static checks; 26 JVM results came from Gradle cache. A local schema 85 to 86 upgrade, a fully durable temporary native PG cluster and 2 Linux cross-builds also pass. No device, live cloud/model/TG or production acceptance is claimed.

![合同提醒策略 / Contract reminder policies](docs/media/gifs/contract-reminders-web.gif)

增量110已接通四端站内通知失败的人工重试：独立组织授权、近期MFA、固定原事件、明确确认、不可变父子任务和可追踪结果。原失败不重置，实际Worker重查当前接收人，等待中详情自动刷新。更多工作台聚合、提醒策略、实际复制故障及跨渠道送达仍属GAP-08；完整23项（14 P0／9 P1）和5项移出保持不变。AI仅移出费用控制，秘书、八项Skill、TG、授权、审计、隔离和技术限制继续保留。

Increment 110 adds controlled human retries for failed in-app notifications across Web and the shared WeChat, Douyin and Android pages. Separate organization authority, recent MFA, a fixed original event, explicit confirmation and immutable parent/child receipts preserve the failure history. The real worker checks current recipients; pending details refresh automatically. Dashboard aggregation, reminder configuration, actual replication failures and cross-channel delivery remain open under GAP-08. All 23 packages (14 P0/9 P1) and 5 exclusions remain. Only AI cost control is excluded; secretary, eight Skills, TG, authorization, audit, isolation and technical limits remain required.

[设计与使用 / Design and usage](docs/development/110-notification-retry.md) · [验证与来源 / Verification](docs/quality/110-notification-retry-verification.md) · [全部待办 / All remaining work](docs/delivery/03-goal-gap-assessment.md)

当前源码检查：后端229个顶层测试／1383条结果，Web195、共享移动289、运行时55；八项客户端命令全部重新执行通过，微信／抖音各20页。Android开发APK通过18＋4项静态检查，26条JVM结果来自Gradle缓存。Web与Taro H5各5组实际浏览器／API／租约Worker操作通过；新增7 PNG、2段静音MP4、2个GIF，原222份媒体字节保留。另有2个Linux交叉构建及本地普通schema84→85升级；不声明真机、真实云／模型／TG或生产验收。

Current-source checks: 229 backend top-level tests / 1383 records, 195 Web, 289 shared mobile and 55 runtime tests. All eight client commands reran and passed; both miniapps retain 20 pages. A development APK passes 18 + 4 static checks; its 26 JVM records came from Gradle cache. Web and Taro H5 each pass 5 actual browser/API/leased-worker check groups. New media: 7 PNGs, 2 silent MP4s and 2 GIFs; all 222 historical media retain exact bytes. Two Linux cross-builds and a local schema84-to85 upgrade also pass. No device, live cloud/model/TG or production acceptance is claimed.

![通知异常与受控重试 / Notification recovery](docs/media/gifs/notification-retry-web.gif)

增量109已接通四端组织级审计查询与固定CSV导出：准确筛选、签名游标、元数据详情、本人导出历史、近期MFA和下载摘要校验。原业务正文权限继续生效；导出最多10,000条／8 MiB、有效24小时。抖音端可查询和生成，CSV暂由同账号Web下载。GAP-07的模型／Skill、TG运行及存储管理仍开放；全部23项（14 P0／9 P1）和5项移出不变。AI仅移出费用控制，秘书、八项Skill、TG、授权、审计、执行隔离和技术限制保留。

Increment 109 adds organization audit metadata queries and sealed CSV exports across Web and the shared WeChat, Douyin and Android pages: exact filters, signed cursors, event details, owner history, recent MFA and verified file bytes. Business-content permissions remain enforced. Exports allow up to 10,000 rows / 8 MiB for 24 hours. Douyin supports query/create; use the same account on Web to download its CSV. Model/Skill, TG operations and storage administration remain open under GAP-07. All 23 packages (14 P0/9 P1) and 5 exclusions remain. Only AI cost control is excluded; secretary, eight Skills, TG, authorization, audit, isolation and technical limits are retained.

[设计与操作 / Design and use](docs/development/109-audit-console.md) · [验证与来源 / Verification](docs/quality/109-audit-console-verification.md) · [全部待办 / All remaining work](docs/delivery/03-goal-gap-assessment.md)

当前源码核验：后端228个顶层测试／1368条结果，Web185、共享移动281、运行时55，微信／抖音各20页，Android开发APK及18＋4项静态检查、2个Linux交叉构建。Web与Taro H5各5组实际浏览器／API操作通过；新增7 PNG／2静音MP4／2 GIF，原211份媒体字节保留。26条JVM结果来自Gradle缓存。Web布局修正后3项相关命令重跑，5项未受影响命令保留本轮原始执行；不声明真机、真实云／模型或生产验收。

Current checks: 228 backend top-level tests / 1368 records, 185 Web, 281 shared mobile and 55 runtime tests; 20 pages per miniapp, a development APK with 18 + 4 static checks and 2 Linux cross-builds. Both real Web/Taro H5 journeys pass 5 check groups. New media: 7 PNGs, 2 silent MP4s and 2 GIFs; all 211 historical media retain exact bytes. The 26 JVM records came from Gradle cache. After the Web layout correction, 3 affected commands reran; 5 unaffected commands retain their original same-increment execution. No device, live cloud/model or production acceptance is claimed.

![审计查询与固定导出 / Audit query and sealed exports](docs/media/gifs/audit-console-web.gif)

[逐项验收范围 / AC/TC applicability](docs/quality/04-current-acceptance-applicability.md)：保留原30项AC／72项TC编号，逐项列明保留和移出内容。分类检查不等于业务验收通过。 / All original 30 AC and 72 TC IDs retain explicit current boundaries; classification is not business acceptance.

增量108已实现合并库安全补丁、维护版URI同步适配及Babel／esbuild／XML／send／UUID升级，完整npm审计从63项降至0项。自维护补丁公开源码、MIT许可证、原版SHA256和实际复现；不以改名代替修复。正式发布依赖与产物安全验收仍开放，当前23个工作包（14 P0／9 P1）及5项移出不变。AI仅移出费用控制，秘书、八项Skill、TG、权限、审计、执行隔离和技术限制保留。

Increment 108 implements a disclosed MIT merge patch, a maintained URI parser bridge and patched Babel, esbuild, XML, send and UUID versions. The full npm audit changes from 63 findings to 0, with all dependency scopes included. The local fork retains its upstream checksum, license and original reproduction; renaming alone is not a fix. Formal production dependencies and artifacts still require acceptance. All 23 work packages (14 P0/9 P1) remain active, with 5 exclusions. Only AI cost control is excluded; the secretary, eight Skills, TG, authorization, audit, isolation and technical limits remain required.

[实现与命令 / Design and commands](docs/development/108-dependency-integrity.md) · [执行与来源 / Execution and provenance](docs/quality/108-dependency-integrity-verification.md) · [全部待办 / All remaining work](docs/delivery/03-goal-gap-assessment.md)

本轮新执行通过：标准npm ci、56项依赖检查＋2项原生JS检查、8项客户端命令（Web172／移动273／运行时55，微信／抖音各20页）、Android开发包及18项APK检查、H5服务5项及原生Edge3项。原生bundle已确认包含URI适配与维护版解析器；26条JVM结果来自Gradle缓存。31组源码核对通过。211份旧媒体、未改后端224／1355及2个Linux交叉构建保留原执行范围。

Fresh checks pass: standard npm ci, 56 dependency checks plus 2 native JS checks, 8 client commands (172 Web, 273 mobile and 55 runtime tests; 20 pages per miniapp), a development APK with 18 checks, and 5 H5 server plus 3 native Edge checks. The actual Metro bundle includes the URI bridge and maintained parser. The 26 JVM results came from Gradle cache; all 31 source checks pass. The 211 historical media files, unchanged backend results (224 top-level tests / 1355 records) and 2 Linux cross-builds retain their original scope.

增量106：已接通四端人工费用摊销。明确选择月份均分或按日分配、服务期间和依据，预览逐月项目／公司份额，经最近MFA及口径确认后发布不可变版本；支持停用、完整历史、独立报表、固定导出和冲销沿用原月份汇率。修订或停用重列当前计划视图，原费用／现金事实和已完成导出保留。实际公司制度、跨币种核销、手续费／汇差和完整旅程仍开放；23个工作包（14 P0／9 P1）、5项排除不变。

Increment 106 adds human-managed amortization across Web, WeChat, Douyin and Android. Choose monthly-equal or daily-weighted service periods, preview project/company shares, complete recent MFA and acknowledge the report basis before publishing an immutable version. Stopping, history, independent reports, frozen exports and original-month FX reversal are supported. Replacing or stopping restates the current schedule view; original expense/cash facts and completed exports remain fixed. Company policy adoption, cross-currency settlement, exchange fees/differences and full workflows remain open; 23 packages remain active, 5 excluded.

当前源码：后端224个顶层／1355条结果，Web172、共享移动273、运行时55；微信／抖音各20页、Android开发APK及18+4项静态检查、两个Linux交叉编译。26条JVM按实际缓存结果记录。修复移动编译目标对BigInt运算的转换问题后，8项客户端命令重新执行，并新增旧目标编译回归。新增8 PNG／2静音MP4／2 GIF；原199份媒体字节保留。

Checks: backend 224 top-level tests / 1355 results, Web 172, mobile 273, runtime 55; WeChat and Douyin builds with 20 pages each, a development APK with 18 + 4 static checks, and 2 Linux cross-builds. The 26 JVM results retain their actual cached status. All 8 client commands were rerun after fixing BigInt operator lowering; a regression also executes the compiled legacy-target validator. New media: 8 screenshots, 2 silent MP4s and 2 GIFs; 199 earlier media retain exact bytes. No device, live cloud/model or production acceptance is claimed.

[设计与使用 / Design and usage](docs/development/106-cost-amortization.md) · [验证 / Verification](docs/quality/106-cost-amortization-verification.md) · [全部待办 / All remaining work](docs/delivery/03-goal-gap-assessment.md)

![实际费用摊销 / Actual amortization](docs/media/gifs/cost-amortization-web.gif)

增量105：新增仓库内的 Linux 原生 Codex 执行控制器，覆盖单任务 systemd 隔离、实际内核状态取证签名、私有模型／公司工具网关、取消与 cgroup 清理，以及独立运行时发布目录。模型密钥与证明私钥留在 root 控制器中。真实服务器隔离、Codex／模型互通和八项 Skill 正式评测仍待完成；23个工作包（14 P0／9 P1）保持开放，5项移出不变。

Increment 105 adds a Linux native Codex broker with systemd confinement for each run, signed kernel observations, private model/company relays, cancellation with cgroup teardown and a dedicated runtime release. Provider/signing keys stay in the root broker. Actual Linux execution, genuine CLI/model interoperability and eight Skill release evaluations remain open; 23 work packages remain active, 5 excluded.

本轮完整后端219个顶层测试／1338条结果、运行时55项、打包4项边界检查及两个打包入口通过；两项Linux amd64交叉编译通过且未执行。Web159、移动261、四端构建及199份媒体沿用104原始范围，已核对输入与字节，不声明本轮重新录制或设备／云／模型／生产验收。

Fresh checks: 219 backend top-level tests/1338 result records, 55 runtime tests, 4 packaging checks, 2 packaged entry points and 2 Linux amd64 cross-builds. The 159 Web and 261 mobile checks, four-client builds and 199 media files retain their increment 104 provenance, verified against current inputs and original bytes. No new UI capture, device/cloud/model or production acceptance is claimed.

[方案与部署 / Design and deployment](docs/development/105-native-agent-runtime.md) · [验证 / Verification](docs/quality/105-native-agent-runtime-verification.md) · [全部未完成项 / All remaining work](docs/delivery/03-goal-gap-assessment.md)

增量104：补齐未完成上传分片的“目录盘点 → 固定清单 → 观察期 → 人工MFA批准 → 独立Worker执行 → 逐次回执”流程；四端共用同一业务约束。支持撤销剩余工作、明确重试与审计失败后的状态核对。正式历史版本、完成草稿和未知孤儿对象的清理仍待实现，23个工作包（14 P0／9 P1）保持开放。

Increment104 adds folder-scoped abandoned multipart cleanup: fixed selection, mandatory observation, explicit human MFA approval, a separate worker and immutable per-attempt receipts across all four clients. Cancellation stops remaining work; explicit retry preserves earlier results. Formal-version deletion, completed draft-object cleanup and unknown orphan inventory remain open. All 23 complete work packages remain active; five scope exclusions remain in force.

[实现与使用 / Design and usage](docs/development/104-multipart-cleanup.md) · [验证 / Verification](docs/quality/104-multipart-cleanup-verification.md) · [Web MP4](docs/media/videos/multipart-cleanup-web.mp4) · [Taro MP4](docs/media/videos/multipart-cleanup-mobile.mp4) · [GIF](docs/media/gifs/multipart-cleanup-web.gif)

![未完成上传盘点 / Abandoned multipart inventory](docs/media/screenshots/multipart-cleanup-web-inventory.png)

此前增量103 / Previous increment103：修复Taro模板下载、版本查询和Metro图像解析的实际调用链。完整依赖审计从80项降至70项，高风险13→6；剩余70项仍逐项开放。标准npm ci、31项依赖检查、2项原生JS检查及四端本地构建通过。界面源码未改，原107 PNG／41 MP4／41 GIF按原采集来源保留。

Previous increment103 replaces legacy Taro template/update consumers and preserves Metro’s callable API over a maintained image parser. The full audit changes from80 to70 package findings, high13→6; every remaining finding stays open. Standard npm ci,31 dependency checks,2 native JS checks and four-client local builds pass. Original UI media retain their historical capture scope;23 work packages remain active.

[实现与使用 / Design and usage](docs/development/103-dependency-consumer-remediation.md) · [本轮验证 / Verification](docs/quality/103-dependency-remediation-verification.md) · [剩余安全记录 / Remaining findings](docs/quality/evidence/dependency-remediation/remaining-findings.json)

此前增量102 / Previous increment102：新增明确选用的基础币种和不可变人工汇率版本。财务人员在报表页发布来源、报价日及有效区间，员工选择版本后查看发生／现金／预测的独立折算和缺口，再生成固定版本 CSV。缺汇率或预测源不完整时不显示完整合计；原币事实与既有导出保持原值。Web、微信、抖音、Android 共用报表逻辑均已接入。

Publish a manually reviewed base-currency quote book, select its exact version for incurred/cash/forecast reports, review coverage and source evidence, then enqueue a pinned CSV. Missing quotes or incomplete forecast sources prevent a full total. Cross-currency settlement and amortization remain open under GAP-03; 23 complete work packages remain open, with five scope exclusions.

[方案与使用 / Design and usage](docs/development/102-finance-fx-valuation.md) · [本轮验证 / Verification](docs/quality/102-finance-fx-verification.md) · [Web演示 / Web demo](docs/media/videos/finance-fx-web.mp4) · [Taro演示 / Taro demo](docs/media/videos/finance-fx-mobile.mp4) · [GIF](docs/media/gifs/finance-fx-web.gif)

![汇率覆盖与原币明细 / FX coverage and native facts](docs/media/screenshots/finance-fx-web-before.png)

此前增量101 / Previous increment101：新增合同条款／备注、采购及报销用途／备注的“秘书起草 → 原文对照 → 员工确认采用”流程。采用调用现有业务服务，生成新修订、审计和操作回执；金额、交易方、附件及审批仍由正常业务流程管理。Web 和微信／抖音／Android 共用的 Taro 页面均已接入。23个完整工作包仍开放，5项移出。

Draft selected contract, purchase and reimbursement prose, review the original/proposed text and adopt it as a new business revision through normal human permissions. Source changes, permission loss, stale business versions and cancellation stop adoption. Four-client source and builds are included; real Codex/cloud/TG and complete production acceptance remain open.

[方案与使用 / Design and use](docs/development/101-oa-prose-drafting.md) · [本轮验证 / Verification](docs/quality/101-oa-prose-verification.md) · [剩余编号 / Remaining work](docs/delivery/03-goal-gap-assessment.md)

![正文核对 / Prose review](docs/media/screenshots/secretary-oa-prose-web-before.png)

[Web录屏 / Web recording](docs/media/videos/secretary-oa-prose-web.mp4) · [Taro共享界面 / Shared Taro interface](docs/media/videos/secretary-oa-prose-mobile.mp4) · [Web GIF](docs/media/gifs/secretary-oa-prose-web.gif) · [Mobile GIF](docs/media/gifs/secretary-oa-prose-mobile.gif)

**[中文完整说明](docs/README.zh-CN.md) · [Complete English guide](docs/README.en.md) · [文档中心 / Documentation](docs/README.md) · [演示 / Demos](docs/media/README.md) · [更新记录 / Changelog](docs/CHANGELOG.md)**

面向 CopyPaste 的内部工作空间，把项目、文件、知识、合同、采购、报销、费用订阅、公司秘书和服务状态接入同一套身份、权限、业务版本与审计。目标为 Web、微信小程序、抖音小程序和 Android 同批首发，首期服务香港的 3 名员工；Web／Android 承担最大 120 GB 原件，文件使用 OSS 与 Cloudflare R2 双端存储；2 TB存量迁移已移出当前范围。

An internal workspace for CopyPaste that connects projects, files, knowledge, contracts, procurement, expense claims, subscriptions, the company secretary and service status through shared identity, authorization, business revisions and audit history. The intended first release covers Web, WeChat, Douyin and Android for three Hong Kong users, with 120 GB Web/Android uploads and OSS/Cloudflare R2 storage; the former 2 TB historical import is excluded from the current scope.

> **开发预览 / Development preview.** 已有可运行代码、原生数据库集成检查和真实页面流程；完整四端生产验收尚未完成。演示使用隔离合成数据，移动录屏为 Taro H5，共享界面不等同于真机验证。当前仍需业务闭环、真实云／模型／TG、部署和依赖安全验收；真机、网络性能、迁移／容灾和AI费用专项已移出，见[编号差异表](docs/delivery/03-goal-gap-assessment.md)。
>
> Working code and native database/browser checks are included. Full production acceptance remains open. Demos use isolated synthetic data; mobile recordings show the shared Taro H5 interface rather than a device. Business completion, real cloud/model/TG integration, deployment and dependency security remain open. Real-device, network-performance, migration/DR and AI-cost gates are excluded.

![实际项目业务概览 / Actual project business overview](docs/media/screenshots/web-overview.png)

此前增量100 / Previous increment100：秘书接单、执行及技术用量落库已解除AI费用额度前置；旧费用接口停写，Web与共享Taro账本只读。真实Codex／云／TG和完整业务验收仍开放。保留23个未完成工作包，5项移出。

Secretary requests, execution and technical usage no longer require an AI fee policy or reservation. Legacy cost writes are retired; Web and shared Taro show a read-only archive. Real Codex/cloud/TG and complete business acceptance remain open.

[实现与使用 / Implementation and use](docs/development/100-secretary-execution-without-cost-quota.md) · [验证 / Verification](docs/quality/100-secretary-execution-verification.md)

![秘书只读历史 / Secretary read-only history](docs/media/screenshots/secretary-cost-free-web.png)

[Web录屏 / Web recording](docs/media/videos/secretary-cost-free-web.mp4) · [移动共享界面 / Shared mobile interface](docs/media/videos/secretary-cost-free-mobile.mp4) · [GIF](docs/media/gifs/secretary-cost-free-web.gif)

最新范围修订99 / Current scope revision99: [当前范围与验收](docs/delivery/04-current-scope-and-acceptance.md) · [剩余工作表](docs/delivery/03-goal-gap-assessment.md)。现为**23项待完成（14 P0／9 P1），5项移出本轮**。移出真机验证、网络性能、历史数据迁移与容灾、AI费用控制；秘书、Skill、TG、执行隔离和业务权限保留。增量100已完成费用前置适配，真实Codex接入仍在GAP-09。

The revised scope has23 active work packages and5 excluded IDs. All four clients, the secretary/Skills/TG, isolation and authorization remain. Only AI cost controls are excluded; increment100 removes the mandatory fee policy/reservation prerequisite, while real Codex integration remains GAP-09. [Verification and retained evidence](docs/quality/99-scope-revision-verification.md).

此前增量98 / Previous increment98: [依赖维护与四端兼容 / Dependency maintenance](docs/development/98-dependency-maintenance.md)。移除当前原生构建未使用的 Taro RN runner，修复 Doctor glob 与旧代码生成器匹配器的实际依赖；完整当前扫描91→80项，high20→13，安全放行仍开放。14项依赖／2项原生JS检查及四端受影响构建使用新锁重新执行，见[准确验证](docs/quality/98-dependency-maintenance-verification.md)。

The current dependency update removes an unused native runner and patches the actual Doctor/matcher consumers. Full current-feed findings fall from91 to80, including high20→13. The security gate remains open. Client checks are fresh; unchanged UI media and Go evidence retain their original97 scope.

此前增量96 / Previous increment96: [存量文件原生迁移 / Native file migration](docs/development/96-native-file-import.md)。盘点原件、逐项审阅账号／目录／项目／分类映射，固定计划后通过近期 MFA 批准；顺序分片直传、断点对账和明确重试复用现有扫描及正式提交流程。逐项报告区分主端与 OSS／R2 双端证据，工具不删除源原件。

Inventory source files, review every ownership and target mapping, approve the exact plan with recent MFA, then resume signed multipart uploads through existing scan and commit services. Per-row reports separate primary and dual-provider evidence. Source files remain available for independent restore and cutover acceptance. See the [operator guide](docs/development/96-native-file-import.md) and [exact verification scope](docs/quality/96-native-file-import-verification.md).

增量96为原生工具和后端更新，沿用当时的历史媒体；增量98保留了97及更早原始媒体；增量100在保留这些原字节的同时新增本次演示，逐文件字节核对见[复用范围](docs/quality/evidence/dependency-maintenance/reused-evidence.json)。/ Media retain their original capture scope; current client build evidence is recorded separately.

此前更新 / Previous update: [任务讨论、固定附件与明确提及 / Task discussions and explicit mentions](docs/development/95-task-discussion-and-mentions.md)。从任务详情新增评论，选择准确正式文件版本和有权成员，核对预览后确认；作者修订保留完整历史。提及者从站内通知直接定位当前评论，即使已超出最新20条。

Open a task, write a comment, select exact formal file versions and eligible members, review and confirm. Edits preserve immutable history. An inbox mention opens and scrolls to the exact current discussion, including comments beyond the first page. Textual `@name` alone does not notify anyone.

![任务讨论与明确提及 / Task discussion and explicit mention](docs/media/gifs/task-mentions-web-collaboration.gif)

[Web MP4](docs/media/videos/task-mentions-web-collaboration.mp4) · [移动 MP4 / Mobile MP4](docs/media/videos/task-mentions-mobile-collaboration.mp4) · [移动 GIF / Mobile GIF](docs/media/gifs/task-mentions-mobile-collaboration.gif) · [实际页面 / Screenshots](docs/media/README.md) · [验证 / Verification](docs/quality/95-task-discussion-verification.md)。新增8张真实截图与两套原速录屏；移动为Taro H5，未替代真机验收。Eight actual screenshots and two original-speed recordings; the mobile workflow is H5.

此前更新 / Previous update: [移动文件与目录整理 / Mobile file and folder workspace](docs/development/94-mobile-file-workspace.md)。从真实目录创建、改名及同项目／分类移动，明确确认后回收／恢复文件，分页核对正式版本与准确历史内容。文字草稿、冲突和不确定回执沿用统一处理。

Create and organize real folders, move files within their current scope, explicitly trash/restore and read exact formal versions. Review identity, revision, destination and reason before confirming. Uncertain responses retain text and stop duplicate writes.

![移动文件中心 / Mobile file workspace](docs/media/gifs/mobile-files-directory.gif)

[目录MP4 / Directory MP4](docs/media/videos/mobile-files-directory.mp4) · [回收恢复MP4 / Lifecycle MP4](docs/media/videos/mobile-files-lifecycle.mp4) · [文件GIF / File GIF](docs/media/gifs/mobile-files-lifecycle.gif) · [实际页面 / Screenshots](docs/media/README.md) · [准确验证 / Verification](docs/quality/evidence/mobile-files/verification.md)。本轮移动233项测试、双小程序各20页；受测界面为Taro H5，真机验收继续。Fresh233 mobile tests and20 pages per mini-program; browser demos show H5, with device acceptance still open.

此前更新 / Previous update: [秘书正文检索与固定DOCX资料 / Secretary body search and fixed DOCX context](docs/development/93-secretary-indexed-search.md)。在会话内选择准确正式文件版本，核对正文、原件／正文摘要和提取状态，再明确加入请求；原MCP工具可检索共同授权范围内的项目、任务、知识和当前文件正文。

Choose an exact formal file version in a conversation, review its extracted text and both content digests, then explicitly attach it. Existing MCP tools search permitted project/task/knowledge bodies and current formal file text. DOCX reads use immutable indexed text with fresh authority checks; unsupported formats report their actual state.

![秘书固定版本资料 / Secretary fixed-version context](docs/media/gifs/agent-indexed-search-web.gif)

[Web MP4](docs/media/videos/agent-indexed-search-web.mp4) · [移动 MP4 / Mobile MP4](docs/media/videos/agent-indexed-search-mobile.mp4) · [移动 GIF / Mobile GIF](docs/media/gifs/agent-indexed-search-mobile.gif) · [实际页面 / Screenshots](docs/media/README.md) · [准确验证 / Verification](docs/quality/evidence/agent-indexed-search/verification.md)。录屏展示真实API的预览、续读与附件选择；无隐式发送或真实模型。Clips show actual API-backed preparation, continuation and attachment; the native MCP fixture is controlled and historical results withdraw after authority changes.

先前更新 / Earlier update: [秘书任务前置依赖 / Secretary task prerequisites](docs/development/91-secretary-task-dependencies.md)。Web与Taro可选择两个任务、核对版本，明确新增或解除一条依赖；复用原权限、状态与循环检查，按实际业务回执核对结果。

Select two actual tasks and their versions, choose add/remove, review the exact request and send it through the secretary. The original business command enforces permissions, state and cycle rules; the actual committed relationship and operation establish success.

![秘书前置依赖操作 / Secretary prerequisite workflow](docs/media/gifs/secretary-task-dependencies-web.gif)

[Web MP4](docs/media/videos/secretary-task-dependencies-web.mp4) · [移动 MP4 / Mobile MP4](docs/media/videos/secretary-task-dependencies-mobile.mp4) · [移动 GIF / Mobile GIF](docs/media/gifs/secretary-task-dependencies-mobile.gif) · [验证 / Verification](docs/quality/evidence/task-dependencies/verification.md)。发送演示入队后取消；完成视图为真实原业务及受控MCP回执。UI sends are queued then cancelled; committed views are genuine controlled-MCP fixture results.

完整依赖扫描现为80项（critical0、high13、moderate60、low7），更新前同一公告源91项；保留全部依赖范围及开放问题，见[依赖方案](docs/development/98-dependency-maintenance.md)。The complete current audit has80 package findings, including13 high; production security acceptance remains open.

既有功能 / Existing workflow: [移动费用、收付款、退款与员工结算 / Mobile expenses, cash, refunds and employee settlement](docs/development/89-mobile-financial-operations.md).

![实际移动费用草稿 / Actual mobile expense draft](docs/media/gifs/dependency-hardening-cost-draft.gif)

[费用 MP4 / Expense MP4](docs/media/videos/dependency-hardening-cost-draft.mp4) · [资金 MP4 / Cash MP4](docs/media/videos/dependency-hardening-payment-draft.mp4) · [资金 GIF / Cash GIF](docs/media/gifs/dependency-hardening-payment-draft.gif) · [四张结果截图 / Four result screenshots](docs/media/README.md).

移动工作台现可起草和修订实际费用／资金，核对固定供应方、凭证、原币、香港时间与项目分摊；通过本人MFA确认、关联批准采购／报销／合同、分配和释放费用、登记并补关联退款、核对准确员工报销行，以及按真实日期全额冲销。并发或提交响应丢失会保留输入并阻止重复提交。录屏使用真实本机API和隔离合成数据；Taro H5仍需四端实际验收。

The mobile workspace now creates and edits expense/cash drafts, reviews fixed parties/files, original currencies, Hong Kong times and project shares, then uses fresh MFA for confirmation, approved source links, settlement allocations/releases, refunds and exact employee claim lines. Separately dated full reversals preserve history. Stale or lost responses retain text and stop duplicate submission. Media uses the real native API with synthetic data; Taro H5 does not replace device acceptance.

已有[财务筛选、规范来源与限时导出 / Financial filters, canonical sources and expiring exports](docs/development/88-financial-report-filters-and-exports.md)继续保留，包括24小时本人快照、后台worker、实际CSV完整校验与授权下载。

## 方案与能力 / Architecture and capabilities

| 组成 / Component | 实现与职责 / Implementation and responsibility |
| --- | --- |
| 业务后端 / Business backend | Go + PostgreSQL；统一身份、MFA、范围权限、业务命令、准确版本、幂等、审计与 outbox / Identity, MFA, scoped permissions, versioned commands, idempotency, audit and outbox |
| Web 管理端 / Web admin | React + Vite；项目、OA、文件、财务、秘书、状态和管理入口 / Project, OA, file, finance, secretary, status and administration workflows |
| 移动端 / Mobile clients | Taro 微信／抖音公共页面及 Android 原生宿主；小程序侧重查阅和审批，Android 提供原生文件传输 / Shared WeChat/Douyin pages and an Android native host; mini-program reading/approval and native Android transfer |
| 文件与备份 / Files and replicas | OSS + R2 适配、分片、固定源、摘要、扫描、正式版本、复制及恢复；真实环境另验 / OSS/R2 adapters, multipart transfer, frozen sources, checksums, scanning, formal versions, replication and recovery; external acceptance remains required |
| 公司秘书 / Company secretary | Codex SDK 运行时、8 项草稿 Skill、准确业务授权与真实回执、门户及 TG 调度 / Codex SDK runtime, eight draft Skills, explicit business authorization/receipts, portal and TG orchestration |
| 服务监控 / Service monitoring | 独立 Go Prometheus／Blackbox 桥接、原采样时刻、持久签名投递与完整回执；既有状态／历史／通知 / Native bridge, original sample times, durable signed delivery and bound ACKs; existing status, history and notifications |
| 原生运维 / Native operations | 独立 API／Worker／Runtime、最小权限数据库身份和服务模板；不启动本地 Docker／WSL／虚拟机／模拟器 / Separate native processes and least-privilege identities; no local virtualization |

不包含考勤或人事管理。Neither attendance nor HR management is in scope.

## 实际操作演示 / Actual interaction demos

GIF 为轻量预览，较长片段适度加速；MP4 保留完整屏幕操作。详情、数据来源、录制范围和重建命令见[演示目录](docs/media/README.md)。

GIFs are lightweight previews, with modest acceleration for the longer clip. MP4 recordings retain the complete interaction. See the [media catalog](docs/media/README.md) for scope, provenance and reproduction.

秘书创建任务／子任务：核对负责人、归属、起止时间、优先级与人工验收要求 → 完整授权预览。Secretary task creation: review assignment, parent, dates, priority and human acceptance, then preview the complete authorization.

![准确创建任务 / Exact task creation](docs/media/gifs/secretary-task-creation-web.gif)

[Web MP4](docs/media/videos/secretary-task-creation-web.mp4) · [移动MP4 / Mobile MP4](docs/media/videos/secretary-task-creation-mobile.mp4) · [移动GIF / Mobile GIF](docs/media/gifs/secretary-task-creation-mobile.gif) · [完整方案 / Workflow](docs/development/85-secretary-task-creation.md) · [完整预览截图 / Preview screenshot](docs/media/screenshots/secretary-task-creation-mobile-preview.png)

秘书风险与问题：核对完整资料 → 确认风险发生会新增问题 → 准确预览。Secretary concerns: review complete metadata, explicitly confirm the linked-issue effect, then preview the exact instruction.

![Web秘书风险与问题 / Web secretary concerns](docs/media/gifs/secretary-concerns-web.gif)

[Web MP4](docs/media/videos/secretary-concerns-web.mp4) · [移动MP4 / Mobile MP4](docs/media/videos/secretary-concerns-mobile.mp4) · [移动GIF / Mobile GIF](docs/media/gifs/secretary-concerns-mobile.gif) · [完整方案 / Workflow](docs/development/84-secretary-project-concerns.md) · [页面预览 / Screenshot](docs/media/screenshots/secretary-concerns-web-preview.png)

移动 TG 入口：本人数字身份绑定、管理员准确群配置和完整历史。录屏仅展示核对后的配置与历史，不录制私聊能力或 MFA。Mobile TG access adds own-identity binding, exact channel configuration and complete history. The recording excludes private proof capabilities and MFA inputs.

移动知识操作：准确附件 → 草稿修订 → 人工确认发布 → 历史恢复及修订讨论。Mobile knowledge: explicit attachments, draft revisions, confirmed publication, restoration and revision-bound discussion.

![移动知识编辑与发布 / Mobile knowledge edit and publication](docs/media/gifs/mobile-knowledge-access.gif)

[完整 MP4 / Full MP4](docs/media/videos/mobile-knowledge-access.mp4) · [使用、接口与约束 / Workflow, API and constraints](docs/development/83-mobile-knowledge-workflows.md) · [编辑页面 / Editor screenshot](docs/media/screenshots/mobile-knowledge-editor.png)

![移动 TG 入口与完整历史 / Mobile TG access and complete history](docs/media/gifs/mobile-telegram-access.gif)

[TG 操作 MP4 / TG interaction MP4](docs/media/videos/mobile-telegram-access.mp4) · [方案和使用逻辑 / Protocol and workflow](docs/development/82-mobile-telegram-access.md) · [入口截图 / Channel screenshot](docs/media/screenshots/mobile-telegram-channel-config.png) · Taro H5

实际原生状态桥接：失败阈值 → 服务异常 → 恢复阈值 → 原始签名核验。采样由受控 Prometheus 协议端提供；程序、API和页面均实际执行。Native bridge demo: outage threshold → service failure → recovery → original-signature verification, using controlled metric samples and the actual CLI/API/UI.

![原生监控与实际状态切换 / Native monitor and actual status transitions](docs/media/gifs/native-service-health-workflow.gif)

[状态桥接 MP4 / Status bridge MP4](docs/media/videos/native-service-health-workflow.mp4) · 6.0 s · [部署与协议 / Deployment and protocol](docs/development/81-native-prometheus-status-bridge.md) · [实际状态截图 / Actual status screenshot](docs/media/screenshots/native-status-bridge-down.png)

![Web 项目创建与任务闭环 / Web project and task workflow](docs/media/gifs/web-project-flow.gif)

[Web 项目操作 MP4 / Web project MP4](docs/media/videos/web-project-flow.mp4) · [业务台账浏览 MP4 / Operations tour MP4](docs/media/videos/web-operations-tour.mp4) · [移动风险与问题 MP4 / Mobile risk/issue MP4](docs/media/videos/mobile-risk-issue.mp4)

移动任务操作：任务新建 → 子任务 → 里程碑关联 → 前置依赖及实际回读。Mobile task flow: create a task, create a subtask, select a milestone and reconcile a prerequisite through actual reads.

![移动任务、子任务与前置依赖 / Mobile task, subtask and prerequisite](docs/media/gifs/mobile-task-workflow.gif)

[移动任务 MP4 / Mobile task MP4](docs/media/videos/mobile-task-workflow.mp4) · [具体操作与约束 / Workflow protocol](docs/development/78-mobile-task-editing-and-dependencies.md) · 6.7 s · Taro H5

移动结项操作：完整清单 → 明确结项 → 复盘／双项核实／MFA → 归档及实际回读 → 受控重开。Closeout flow: complete checklist → closing → retrospective, attestations and MFA → archive with actual proof → controlled reopen.

![移动项目结项与复盘 / Mobile project closeout and retrospective](docs/media/gifs/mobile-project-closeout-workflow.gif)

[移动结项 MP4 / Mobile closeout MP4](docs/media/videos/mobile-project-closeout-workflow.mp4) · [操作与约束 / Workflow protocol](docs/development/79-mobile-project-closeout-and-archive.md) · Taro H5

移动项目变更：明确采用项目／币种预算基线 → 完整提案与固定文件 → 原申请修订及独立审批 → 双项核实／MFA → 明确实施及实际回读。Mobile changes: accept the exact project/currency basis → full proposal and fixed files → original request revision and independent approval → two attestations/MFA → explicit implementation with actual source proof.

![移动完整变更与预算提案 / Mobile full change and budget proposal](docs/media/gifs/mobile-project-change-workflow.gif)

[移动变更 MP4 / Mobile change MP4](docs/media/videos/mobile-project-change-workflow.mp4) · [完整操作约束 / Complete workflow](docs/development/80-mobile-project-changes-and-budgets.md) · Taro H5；录制展示初次提案，审批与实施结果见验证记录 / Capture shows initial drafting; approval/implementation are documented in the verification record.

## 使用与开发 / Usage and development

1. 按[中文指南](docs/README.zh-CN.md)或 [English guide](docs/README.en.md)准备原生工具、安装依赖、迁移数据库并初始化开发身份。
2. 在 Web 完成项目与角色配置，按“草稿 → 固定依据 → 明确提交／批准 → 原业务执行 → 历史核对”使用业务流程。Start with projects and roles, then follow draft → fixed evidence → explicit submission/approval → original business execution → history review.
3. 按需要编译两小程序或 Android 开发包；实际平台账号、域名、签名、设备、存储和模型单独配置及验收。Build client packages and independently configure/accept platform accounts, domains, signing, devices, storage and model access.
4. 服务监控按[桥接指南](docs/development/81-native-prometheus-status-bridge.md)在独立监控机配置准确来源修订、公钥、标签及端点；先升级 API，再检查一次采集和受控服务。For monitoring, configure the exact source revision/key/labels/endpoints on a dedicated monitor host; upgrade the API before enabling its bridge.


工具已准备后，在仓库根目录执行以下本地启动步骤。After preparing native prerequisites, run these commands from the repository root:

```powershell
$env:PYTHONUTF8='1'
npm ci --prefix app
python app/scripts/dev_database.py start
python app/scripts/run_backend.py migrate
python app/scripts/seed_development.py
```

分别在两个终端启动 API 和 Web。Start API and Web in separate terminals:

```powershell
python app/scripts/run_backend.py api
```

```powershell
npm run dev --prefix app
```

Web：`http://localhost:5178`。开发账号随机生成并保存在已忽略的 `app/.local/development-accounts.json`，不设通用默认密码。The development accounts are randomly generated in that ignored file; there is no universal default password. [详细前提与启动逻辑 / Prerequisites and startup logic](docs/README.en.md#native-local-development).

## 仓库导航 / Repository map

```text
app/
  backend/         Go API, domain modules, migrations and native workers
  web/             React/Vite admin
  mobile/          Taro clients and Android native host
  agent-runtime/   Codex SDK runtime
  packages/        Generated API contracts and shared design tokens
  skills/          Eight versioned draft Skill packages
  deploy/native/   Native worker service templates
  scripts/         Setup, checks, recording and publication tools
docs/
  README.zh-CN.md  Complete Chinese solution and usage guide
  README.en.md     Complete English solution and usage guide
  requirements/   Business requirements and invariants
  development/    Implementation protocols and OpenAPI
  operations/     Deployment, migration, backup and recovery
  quality/        Traceability and source-bound evidence
  delivery/       Implementation ledger and 28 stable gap IDs
  media/          Screenshots, MP4 recordings and GIF previews
  CHANGELOG.md    Bilingual update notes
```

## 搜索与版本正文 / Search and exact-version text

从导航进入“搜索工作资料”，输入名称或正文词句，可按资源类型筛选。文件正文只检索当前正式版本，结果注明命中位置、提取状态和时间；“查阅此版本正文”固定结果的版本ID，并按Unicode字符分段。回收、隔离或权限变化会在查询时重新核对；不支持的格式保留原件和名称查询。

Open **Search work material**, enter a phrase and choose a resource type. File body search uses the current formal version. Preview pins that result's version and reads bounded Unicode chunks, with fresh permission checks. Unsupported formats remain searchable by name. An independent native worker performs bounded extraction; see the [protocol and limits](docs/development/92-file-text-search.md) and [deployment guide](docs/operations/file-text-search.md).

[Web screenshot](docs/media/screenshots/file-search-web-results.png) · [Mobile screenshot](docs/media/screenshots/file-search-mobile-results.png) · [Web MP4](docs/media/videos/file-search-web.mp4) · [Mobile MP4](docs/media/videos/file-search-mobile.mp4) · [Mobile GIF](docs/media/gifs/file-search-mobile.gif)

![Actual authenticated search and fixed-version preview / 实际搜索与固定版本预览](docs/media/gifs/file-search-web.gif)

## 验证与后续更新 / Verification and maintenance

修订99只调整范围与验收，不修改运行时或重跑增量98检查；旧结果保持原执行／缓存／历史标签。当前验收不要求真机、网络性能、2TB迁移、容灾或AI费用控制。/ Revision99 updates scope and release gates; existing results retain their actual execution/cache provenance.

增量98新执行14项依赖检查、2项原生JS、类型检查、Web135／移动248／运行时51项及受影响构建；Android打包、18项包检查与JVM26项实际任务／缓存状态单独保留。Go源码未变，沿用97后端189顶层／1183结果与Linux交叉编译；原媒体保留原始采集标签。完整记录见[增量98验证](docs/quality/98-dependency-maintenance-verification.md)。

Increment98 freshly executes dependency and client checks and rebuilds Android. JVM execution/cache scope is explicit. Unchanged Go and UI results retain their published97 provenance. This does not establish production readiness.

此前增量97新增微信／抖音小程序本人身份绑定与登录：当前密码、适用近期MFA、两分钟确认、单次平台凭证、解绑后的会话／刷新／待完成验证失效，以及Web／Android本人管理。方案、配置与使用逻辑见[开发说明](docs/development/97-mini-program-identity.md)，准确新执行及实际媒体见[验证记录](docs/quality/97-mini-program-identity-verification.md)。真实平台、真机与四端正式首发仍须验收。

Previous increment97 adds employee-confirmed WeChat/Douyin identity binding and login, password confirmation, applicable recent MFA, one-use platform codes, and revocation of binding-derived sessions, refreshes and pending challenges. Web and Android support self-service binding management. See the [implementation and configuration](docs/development/97-mini-program-identity.md) and [source-bound validation/media](docs/quality/97-mini-program-identity-verification.md). Real platform and device acceptance remain open.

增量97当时最终原生回归通过189个后端顶层测试、1,183条结果（10批）；Web135／移动248／运行时51项测试通过，双小程序各20页构建通过。78项迁移保留原77项，契约298路径／369操作／647模型。Android开发包通过18项检查及26项新执行JVM测试。

At increment97, final native checks passed 189 backend top-level tests / 1,183 result records in 10 batches, plus 135 Web, 248 mobile and 51 runtime tests and both 20-page mini-program builds. Migration 78 preserves all 77 earlier files; OpenAPI has 298 paths / 369 operations / 647 schemas. The Android development APK passes 18 package checks and 26 freshly executed JVM tests.

当前页面演示 / Current page demo: [Web截图](docs/media/screenshots/miniapp-identity-web-bindings-light.png) · [移动截图](docs/media/screenshots/miniapp-identity-mobile-bindings-light.png) · [Web MP4](docs/media/videos/miniapp-identity-web-collaboration.mp4) · [Taro H5 MP4](docs/media/videos/miniapp-identity-mobile-collaboration.mp4) · [GIF与完整媒体来源 / GIFs and provenance](docs/media/README.md)。

![本人平台绑定管理 / Own platform binding management](docs/media/gifs/miniapp-identity-web-collaboration.gif)

此前增量96补齐原生存量迁移：六个CLI命令、完整固定清单与近期MFA、逐文件／分片对账、明确失败重试、新内容绑定原文件／当前基础版本及逐项OSS／R2凭据核验。完整后端181顶层／1,163结果、10批；Web135／运行时51／移动238及当前构建，新迁移77保留原76；契约293路径／363操作／635模型。准确新执行与缓存范围见[验证记录](docs/quality/96-native-file-import-verification.md)。

Previous increment96 adds the native inventory/template/plan/run/report/retry operator, immutable reviewed manifests, recent MFA approval, resumable signed transfers and exact provenance checks through existing services. Current checks cover181 backend top-level tests /1,163 results in10 batches,135 Web/51 runtime/238 mobile tests and current builds. Migration77 preserves76 earlier migrations; the contract has293 paths/363 operations/635 schemas. [Verification scope](docs/quality/96-native-file-import-verification.md) separates fresh native checks, cached tasks, retained media and external acceptance.

此前增量95补齐任务讨论与明确提及：新执行后端171顶层／1,133结果、9批；Web135、运行时51、移动238及类型、双小程序各20页；76项迁移（原75项未改），OpenAPI 286路径／355操作／625模型。真实Web与Taro H5各8组流程通过；通知打开后自动滚动到准确评论，撤权、回执缺失及幂等对账均实际验证。

Increment95 adds task discussions and explicit mentions. Fresh checks cover171 backend top-level tests /1,133 result records in9 batches,135 Web,51 runtime and238 mobile tests, type checking and both20-page mini-program builds. Migration76 preserves the earlier75 files. Eight actual local browser/API flows pass per client. The Android development APK passes18 package checks;26 JVM results are explicitly Gradle UP-TO-DATE reuse. Linux is cross-compiled, not executed or deployed.

当前媒体目录为97 PNG／35 MP4／35 GIF，保留原采集字节及失败／被替代记录。增量98没有界面改动或新浏览器采集；完整当前依赖审计80项（0 critical、13 high、60 moderate、7 low），与旧90审计分开。当前按23项适用工作包推进业务、云／模型／TG、部署和安全；5项移出及局部范围调整见修订99。

The catalog contains97 PNGs,35 MP4s and35 GIFs with their original bytes and capture scope. Increment98 freshly checks the updated dependency graph and clients, while retaining UI/backend evidence explicitly. The full current audit has80 findings, including13 high. See [exact scope](docs/quality/98-dependency-maintenance-verification.md) and the [23 active /5 excluded work packages](docs/delivery/03-goal-gap-assessment.md).

后续完成更新继续同步代码、中英文说明、受影响素材、验证和`docs/CHANGELOG.md`，一并提交并推送至`git@github.com:copypasteltd/case-manager.git`；不强推，不提交凭据、数据库、工具链、缓存或APK。文档统一放在`docs/`，应用实现位于`app/`。

Future completed updates keep code, both language guides, affected media, verification and the changelog together, then commit and push to the authorized repository without force-pushing. Credentials, databases, toolchains, caches and APKs remain ignored.
