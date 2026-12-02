# 172：六任务只读解释波验证记录（本地已验证，未部署）

> **当前172已准确部署并完成后验核对。** 172已在密码库解锁后准确部署：release r-d941ed5727b0809c57dffe50／schema137／887files，configlocal-server-172／sha71a98e7f37056039ae2811794e28ed43c6af61f55d4d04779eb7818d2a950699，operation128ef452b2154df5854608b329e819b4committed，无pending／maintenance。五普通服务active-enabled，75原运行服务保留；137migration摘要及runtime/migrator低权身份、HTTP200/internalready、公有health404、gzip/hash/Vary/cache核验。release-tools/site/units/priorconfig字节未改，新增独立config仅更新release/configlabels；零TLS/HTTPS/CA、零既有权限或poolPG默认变更。 [最终回执](<../quality/evidence/batch-round-172/172-final-verification.json>)。下文local-only/vault锁定说明保留其原时点，不代表当前状态。

> **最终状态：172 LOCAL VERIFIED / NOT DEPLOYED。** 六任务／六模块最终2961source按initial／repair1／mapping-amendment封存，本地检查、构建及独立验包通过；vault读取在SSH前锁定，172无上传／activation，线上仍171r-c1d3e58479d3c1880690524a／local-server-171。[本地最终回执](<evidence/batch-round-172/172-local-final-verification.json>)为准确结果来源；[predeployment](<evidence/batch-round-172/172-predeployment-verification.json>)／[独立验包](<evidence/batch-round-172/172-independent-inspection.json>)为本地产物证明。**下文1—8节为保留的source-only初稿时序，所有“未开始／待补”仅指初稿时点，最终口径见末节，不代表当前状态。** 没有把后来的结果回写为初稿时已经通过。

## 1. 依据、范围与证据口径

- 仓库约定：[AGENTS](<../../AGENTS.md>)要求整个source／consumer／fixture／tool波完成、原始源码封存后才统一checks；收齐失败，再集中修复、重新封存，仅复测受影响输入。
- 本批权威声明：[172代码计划](<../development/172-batch-code-plan.json>)、[172闭合说明](<../development/172-batch-functional-closure.md>)。基线commit为fe8004f33c6a0bbe7f8ac7c49c69f6d828d07fd4，schema137→137，现有API，无新endpoint或migration。
- 盘点来源：[170完整优化积压](<../development/170-optimization-backlog.json>)的全部34OPT、全部23有效GAP；本次只实现明确的六项任务，不把其他优化、外部配置或正式GAP随之关闭。
- 人用动作与unknown／partial边界详见[172只读能力及证据使用稿](<../operations/10-read-capability-evidence172.md>)；本稿不重复以文字说明代替执行证据。
- 读取新源码只是source inspection，不是test review或执行。正在建设中的测试断言未由本子任务审查；源码、共享用例和root工具可能继续写入，故本稿不声明它们已封存或已完整通过。

### 六任务与六模块的计数不可混用

C172-01、02、03、04各有一个核心投影，C172-05有Office和模板两个投影，C172-06是跨模块入口／fixture／collector集成；合计 **六任务、六共享投影／fixture模块**。这些计数不表示测试数、通过数、真实业务旅程数或已关闭GAP数。

## 2. 171基线：只引用，不重跑、不改名为172

[当前状态台账](<../delivery/current-state.json>)读取时current increment为171，固定引用[171最终验证回执](<evidence/batch-round-171/171-final-verification.json>)。该回执的既有事实为：

| 层次 | 171已记录事实 | 172本稿的处理 |
| --- | --- | --- |
| Source freeze | repair3封存2924文件，source_sha256为dc7de2a40cf2e8de3163137716dda7f3b9bde34bc998e7edf3362555ef43ef8b | 历史来源保留，不是172源码数或172freeze |
| Artifact | release r-c1d3e58479d3c1880690524a，887文件、137迁移；manifest SHA-256为c1d3e58479d3c1880690524a667a72024f6da7a979f7340edbb18738e78da73a | 历史构建与验包事实，不宣称含172源码 |
| Deployment | local-server-171；intranet HTTP；准确activation committed | 不访问或改变服务，不宣称172已部署 |
| Provenance | 初始及repair1—3的失败、affected-only复验、Linux来源均保留 | 不删失败，不改成“一次全仓全绿” |
| Limits | 非全套新回归；真实模型／云／TG未执行；8Skilldraft、23formalopen；无新Android JS／APK；零TLS及既有权限变更 | 本批继续保留，不因读投影完成而消除 |

171最终回执的passed／deployed只属于它自己。172若复用未改backend或runtime证据，主集成仍须记录具体171receipt、source／输入hash及未受影响范围；本稿的“retained reference”不是已完成172复用校验。不得把当前台账的基线事实与172新事实合并成一个不分来源的pass总数。

## 3. 六任务source契约、消费者与待验证点

下表是**声明及已读源码的预期验证面**，不是已经执行的结果。

| 任务／OPT | Source契约与消费者入口 | 封存后应留证的边界 |
| --- | --- | --- |
| C172-01／OPT18、21软件部分 | [runtime投影](<../../app/packages/contracts/src/runtime-capabilities.ts>)；[Web摘要](<../../app/web/src/RuntimeCapabilitySummary.tsx>)／[移动摘要](<../../app/mobile/src/pages/secretary/capability-summary.tsx>) | 当前合法RuntimeOptions才可selectable；source／candidate／安装／发布／健康分层；五safe reason＋unknownfallback；loading／读取失败／矛盾数据不展示旧可选结果；不推导安装或provider状态 |
| C172-02／OPT19 | [run投影](<../../app/packages/contracts/src/run-evidence.ts>)；[Web摘要](<../../app/web/src/RunEvidenceSummary.tsx>)／[移动摘要](<../../app/mobile/src/pages/secretary/run-evidence.tsx>) | run身份／事件版本、意图与专用回执相符；succeeded／completed不是business complete；授权／草稿／正式版本／采纳／送审／入队分开；result_refs与模型正文不是可信执行链；专用结果组件仍负责准确导航 |
| C172-03／OPT20 | [逐draft阶段](<../../app/packages/contracts/src/file-draft-stage.ts>)；[Web恢复](<../../app/web/src/ConversationFileRecovery.tsx>)／[移动恢复](<../../app/mobile/src/pages/secretary/file-recovery.tsx>)；原[恢复helper](<../../app/packages/contracts/src/file-recovery.ts>) | 原makeFileRecovery是正向选择依据；每draft阶段与selection分开；interrupted待对账；changed旧授权不能继承也不永久拒绝新授权；缺上下文unknown；abandoned不是删除；新运行重核上传／scan／commit |
| C172-04／OPT24 | [生命周期投影](<../../app/packages/contracts/src/file-lifecycle-evidence.ts>)；[Web原件清理](<../../app/web/src/ObjectRetirement.tsx>)／[移动原件清理](<../../app/mobile/src/pages/files/retirement.tsx>) | plan／scope／item／version／generation与准确item GET绑定；跨item回执不可拼接；summary与同轮exact absence分开；旧轮不替代当前；分页未完／读取失败partial；停止不撤销既有确认；released_bytes为null，无space credit |
| C172-05／OPT22、23软件部分 | [Office投影](<../../app/packages/contracts/src/office-capabilities.ts>)／[模板投影](<../../app/packages/contracts/src/project-template-coverage.ts>)；[Web Office](<../../app/web/src/OfficeAuthor.tsx>)／[移动Office](<../../app/mobile/src/pages/files/office.tsx>)；[Web模板](<../../app/web/src/ProjectTemplates.tsx>)／[移动项目设置](<../../app/mobile/src/pages/project/setup.tsx>) | Office读／提取／新建／准确unit编辑／恢复分开；Web无更新权可尝试readonly；微信／抖音Office只读；Android只称源码；准确HEAD／原件／workspace／adapter与当前权限；模板exact ID／revision／hash，缺依据或漂移不归因旧项目；仅字面TXT／Markdown、不读URL、不插值、不造Office；单文件checksum unknown |
| C172-06／OPT16、30、31、33、34限定子范围 | [exports](<../../app/packages/contracts/package.json>)；[Web会话根入口](<../../app/web/src/ConversationMessages.tsx>)／[移动秘书根入口](<../../app/mobile/src/pages/secretary/index.tsx>)；[172 suite manifest](<../../app/mobile/tsconfig.optimization172-test.json>)；[collector](<../../app/scripts/run_optimization_batch.py>) | 根入口完整消费、旧完成措辞不越界；同六模块共享fixture与两端wrapper接线；所有已声明client步骤保留；准确source／archive／exit／log绑定；修复须新封存，不能运行测试中途改输入再称同一来源 |

### 工具追加范围说明

主集成声明正在补充current-state工具对171／172 current increment的明确支持、plan match／fresh match与动态header；仍只允许原受控06投影目标，不泛化放宽任意increment或输出路径。此声明需纳入最终完整source seal与受影响tool checks。**本稿不猜测该工具用例数，只按实际terminal数字补充；也不把工具适配当成172current-state已经采纳。**

## 4. 六模块fixture入口清单（仅声明，未执行）

[172移动suite manifest](<../../app/mobile/tsconfig.optimization172-test.json>)与[移动package脚本](<../../app/mobile/package.json>)声明以下模块及shared cases／wrapper；[Web会话入口](<../../app/web/src/ConversationMessages.tsx>)所消费的同名contracts应由相应Web用例一并覆盖，最终准确清单由root封存manifest固定。本表不审查尚在写入的cases内容、不统计assertion，也不宣称wrapper已跑。

| 共享模块 | manifest声明的shared cases标识 | 移动wrapper标识 | 结果 |
| --- | --- | --- | --- |
| runtime-capabilities | runtime-capabilities-cases | runtime-capabilities.test | 待terminal receipt |
| run-evidence | run-evidence-cases | run-evidence.test | 待terminal receipt |
| file-draft-stage | file-draft-stage-cases | file-draft-stage.test | 待terminal receipt |
| file-lifecycle-evidence | file-lifecycle-evidence-cases | file-lifecycle-evidence.test | 待terminal receipt |
| office-capabilities | office-capabilities-cases | office-capabilities.test | 待terminal receipt |
| project-template-coverage | project-template-coverage-cases | project-template-coverage.test | 待terminal receipt |

本批的“六模块suite”不等于所有微信／抖音／Android平台运行。shared-mobile源码、Node fixture、mini构建、Android APK、真实平台发布和正式验收必须各有自己的证据层。

## 5. Check gate与统一执行清单（尚未开始）

### Gate必须先满足

1. 全部六任务的source、contracts exports、Web／shared-mobile consumer、shared fixture、两端wrapper、root入口、collector与受影响tool写完。
2. 主集成逐项声明ready，固定完整源文件清单、source digest、原始archive及freeze receipt，之后才统一执行。
3. 当前source-only稿不将计划中的code_wave_complete／tests_started、文件存在、snapshot数或READY消息当作terminal结果。
4. 第一次失败全部收齐并保留原日志／回执；集中修复，新增repair freeze；只重复明确受影响步骤，未重跑部分列出准确复用源与输入绑定。

### 当前声明的完整client步骤

来源为[collector命令声明](<../../app/scripts/run_optimization_batch.py>)，最终argv、cwd、环境及实际step集合以封存后terminal receipt为准；这里不提供执行命令，不启动任何子进程。

| step | 声明范围 | 当前结果／数字 |
| --- | --- | --- |
| typecheck | workspace类型 | 未开始；待terminal receipt |
| web-tests | Web全部当前用例及新共享投影消费者 | 未开始；待真实用例／fail／skip数字 |
| mobile-tests | shared-mobile既有当前用例 | 未开始；待真实数字 |
| mobile-optimization-tests | 新172六模块suite | 未开始；待真实数字，不以六模块记作六pass |
| mobile-home-tests | home独立suite | 未开始；待真实数字 |
| mobile-initialization-tests | project initialization独立suite | 未开始；待真实数字 |
| web-build | 当前Web产物 | 未开始；不猜build成功或产物hash |
| weapp-build | 当前微信源码构建 | 未开始；不等于平台发布 |
| douyin-build | 当前抖音源码构建 | 未开始；不等于平台发布 |
| 受影响collector／current-state工具 | 完整工具声明、选择边界、source match及准确进度投影 | 未开始；只按实际选择与terminal数字记载 |

[172计划](<../development/172-batch-code-plan.json>)中声明的backend selector不证明它已执行。未改backend／runtime执行器可按准确171来源单列复用；没有新的terminal就没有本批native／runtime pass。不为了凑“全套”重跑无关逻辑，也不把未来server构建中的Go编译当成backend业务回归。

最终server构建与独立验包若由主集成后续执行，必须另记产物source、manifest、archive、component来源、复用与新编译的区别；172服务切换还需独立准确activation／target verification。本稿不推断它们会成功，也不授权触碰171服务。

## 6. Terminal receipts后由root补齐的字段

| 证据槽位 | 必需内容 | 当前记录 |
| --- | --- | --- |
| 完整source seal | 六任务owned文件＋全部consumer／fixture／tool清单，freeze receipt hash、source hash、archive hash、文件数 | 待封存；不预填文件数 |
| 每次attempt | 初始／repair名称、准确freeze及source、step／argv／cwd、terminal exit、日志hash、耗时、实际测试数／失败／跳过 | 待terminal；不预填pass |
| 失败与修复 | 原始失败及来源保留、集中修复差异、再次封存、affected-only选择理由 | 无本批执行回执；不把未跑称作无失败 |
| 复用证据 | 准确历史receipt及hash、被复用输入、未受影响证明、未重跑范围 | 171仅retained reference；复用绑定待root确认 |
| 构建／验包 | 准确平台、产物、source／tool／flags、manifest／archive hash、新编译或复用、独立验包结果 | 未执行／未知 |
| 部署 | 准确release／config、activation operation、target checks及权限／transport不变记录 | 仅171历史基线；172未部署 |
| UI／媒体 | 实际入口、所用产物、操作、截图／录屏来源；若未做明确not run | 本子任务未开浏览器、未截图、未录屏；不能把文档当UI证明 |
| 资源关闭 | 仅本批owned进程／页面／临时服务的关闭证据 | 本子任务未启动这些资源；root后续资源另记 |

后补时必须保留“source-only初稿时tests尚未开始”的时序，不能把后来结果回写成此前已经通过。mutable plan或current-state更新也不改变旧seal与历史回执的字节。

## 7. 四端与外部边界

| 范围 | 本批可声明 | 继续保留 |
| --- | --- | --- |
| Web | 新只读投影和既有写入口的源码接线；Office无更新权只读发现 | 未有172terminal／页面操作证据，不称已部署可见 |
| 微信／抖音 | shared-mobile同一读契约；Office只读；未来构建单列 | 平台发布、云／TG／模型、真实样本与完整业务验收未由源码证明 |
| Android | shared-mobile读说明、既有原生Office adapter源码目标 | Android JS／新APK deferred，APK164仍是business163／schema129，不称含172或已验收 |
| 模型／broker／Skill | source支持与当前RuntimeOptions观察分层 | 真实provider／模型、broker≥255、实际安装及发布验收external；broker249保持off；八源Skilldraft |
| Office／公司模板 | 操作级边界与exact literal coverage | complex Office真实samples、原布局与公司policy采纳external，不凭人工摘要补齐 |
| 已知对象生命周期 | exact plan→item→generation→该item回执 | unknown orphan／派生对象及未知来源保持unknown；abandon／absence不产生删除猜测或空间credit |
| 正式范围 | 继续34OPT分项、23formalopen与5exclude分别记载 | 不将软件波、取消范围或历史测试当正式完成 |

零TLS／HTTPS／CA，零既有路径permission修改，保留171deployed HTTP与配置；无Docker／WSL／VM／模拟器。OPT09—13仍为测量门，不臆测调参收益；OPT26／29留后续独立完整波。本子任务仅写这两份新文档，未运行tests／build／formatter，未用network／vault／SSH，未修改app、README、AGENTS、plan、current-state或171历史。

## 8. 本次文档交付

**READY仅表示两份source-only稿已写齐，可供主集成接续准确terminal记录；不表示六任务完成、全批封存、checks开始或通过。** 两份稿为[使用契约及人用动作](<../operations/10-read-capability-evidence172.md>)与[本验证记录](<172-batch-functional-verification.md>)。真实数字和最终判断仅由root收齐回执后补充。


## 本地最终结果（准确回执口径）

### 新鲜结果与明确复用

| 范围 | 准确实际结果／来源 |
| --- | --- |
| 最终source | [mapping-amendment seal](<evidence/batch-round-172/freeze-code-mapping-amendment.json>)2961files；source SHA-256 a7885d2f144e5d43ec76ed53b58777a62a0d7ae011507438f2252b946fc95d7c；initial／repair1原seal均保留 |
| Web／类型 | Web701，workspace types通过；[clients-repair1](<evidence/batch-round-172/clients-repair1.json>) |
| Shared mobile | 既有554＋home53＋initialization14来自[clients-initial](<evidence/batch-round-172/clients-initial.json>)；新增六模块92来自[clients-repair1](<evidence/batch-round-172/clients-repair1.json>)，不是“六个pass” |
| 客户端构建 | Web／WeChat／Douyin通过，准确exit／log hash见clients-repair1；不是平台发布或AndroidJS／新APK |
| 受影响工具 | manifest9／current-state20／wave6全部pass、0skip；[release-mapping-amendment](<evidence/batch-round-172/release-mapping-amendment.json>)；不是Linux运行能力证明 |
| 后台／runtime／Skills／release | [exact复用证明](<evidence/batch-round-172/172-reused-backend-runtime-inputs.json>)954包input＋35非包full-freezeinput准确未变；复用171native164／runtime77，未重跑，不计为172fresh |

### 本地产物身份（不是部署）

r-d941ed5727b0809c57dffe50，887files／schema137。[新output构建回执](<evidence/batch-round-172/server-build-mapping-amendment.json>)、[predeployment回执](<evidence/batch-round-172/172-predeployment-verification.json>)和[独立inspect回执](<evidence/batch-round-172/172-independent-inspection.json>)通过：

- Manifest SHA-256：d941ed5727b0809c57dffe500f1d670efaec13338ce8fa513a13cddf9ed5aa00。
- Archive SHA-256：4ecf6b6945f6cc91c2a4ac87f37164d1a13480f73a958b18450269d36fb4d02b。
- [本地最终回执](<evidence/batch-round-172/172-local-final-verification.json>)明确deployed=false／activation_attempted=false；[vault锁定](<evidence/batch-round-172/172-deployment-paused-vault-locked.json>)在SSH前，没有172上传或启用。[既有fresh只读baseline](<evidence/batch-round-172/172-preactivation-readonly.json>)记录75运行服务、无target write；目标仍171release/config。文档收口未再次调用network／SSH／vault。

### 原失败、修复和unknown不抹平

保留[初始client失败](<evidence/batch-round-172/clients-initial.json>)的Web TS6307 transitive includes；Office本地form error由独立源码复核发现，另补回归用例，不能冒称它是初始测试已捕获的失败。收齐结果后集中repair1并再次seal，只复测受影响输入。[16项GAP映射修订](<evidence/batch-round-172/172-gap-mapping-amendment.json>)由沿171错误映射改回original170依据，mapping-amendment重新seal，application inputs未变。[collector早于sealfile失败](<evidence/batch-round-172/mapping-verification-invocation-failure.json>)原样保留；[repair1 build](<evidence/batch-round-172/build-repair1-interruption.json>)因host重启为unknown-interrupted，partial output未覆盖、未提升；成功构建来自新的mapping-amendment output。不是初次全绿、不是全仓新回归。

### 四张截图与交互／资源关闭边界

[浏览器回执](<evidence/batch-round-172/172-synthetic-browser-verification.json>)记录初次JobObject失败，之后按文档以受管bsk foreground恢复；不是detached逃逸。媒体为：

1. [preactivation-login：实际171匿名login](<evidence/batch-round-172/preactivation-login.png>)。
2. [synthetic-capability-observed：隔离合成RuntimeOptions／结果分层](<evidence/batch-round-172/synthetic-capability-observed.png>)。
3. [synthetic-capability-read-error：读取失败隐藏旧profile](<evidence/batch-round-172/synthetic-capability-read-error.png>)。
4. [synthetic-draft-template-unknown：草稿缺上下文／模板unknown](<evidence/batch-round-172/synthetic-draft-template-unknown.png>)。

仅第三项涉及合成button一次click：工具报临时input-state恢复失败，之后sync观察效果已发生、旧profile已隐藏，**未重放**。owned会话rkur／lryr、loopback preview server及daemon均关闭。无生产登录、业务写入或provider调用；四图不是production业务旅程，也不证明172部署／真实平台验收。预览辅助脚本的初syntax／CSS路径失败见[追加helper provenance](<evidence/batch-round-172/172-supplemental-helper-provenance.json>)，不改封存application inputs。

### 台账与继续开放范围

[current-state](<../delivery/current-state.json>)为172verified_partial／25partial9pending，deployed层不提升；34OPT不是全完成、23formalopen／8Skillsdraft不关闭。AndroidJS／新APK、broker249启用、cloud／TG／model、复杂Office与companypolicy仍open；零TLS／HTTPS／CA或既有权限变更。九冻结／APK164保留business163／schema129，五exclude不冒称pass。[173 owned-operations wave](<../development/173-owned-operations-wave-design.md>)仅设计、未implemented。本次仅文档收口，未运行tests／build／formatter／network／SSH／vault，未修改app、plan、current-state或旧171raw。
