# 172：人用能力、准确结果与文件阶段的只读说明

> **当前172已准确部署并完成后验核对。** 172已在密码库解锁后准确部署：release r-d941ed5727b0809c57dffe50／schema137／887files，configlocal-server-172／sha71a98e7f37056039ae2811794e28ed43c6af61f55d4d04779eb7818d2a950699，operation128ef452b2154df5854608b329e819b4committed，无pending／maintenance。五普通服务active-enabled，75原运行服务保留；137migration摘要及runtime/migrator低权身份、HTTP200/internalready、公有health404、gzip/hash/Vary/cache核验。release-tools/site/units/priorconfig字节未改，新增独立config仅更新release/configlabels；零TLS/HTTPS/CA、零既有权限或poolPG默认变更。 [最终回执](<../quality/evidence/batch-round-172/172-final-verification.json>)。下文local-only/vault锁定说明保留其原时点，不代表当前状态。

> **172 LOCAL VERIFIED / NOT DEPLOYED：本地交付已验证，未部署。** 六任务最终封存2961source；Web701／mobile554＋新六模块92＋home53＋initialization14，类型与Web／微信／抖音构建及工具9／state20／wave6通过。准确[本地最终回执](<../quality/evidence/batch-round-172/172-local-final-verification.json>)与[独立验包](<../quality/evidence/batch-round-172/172-independent-inspection.json>)证明r-d941ed5727b0809c57dffe50／schema137／887files本地产物，不证明目标启用。vault读取在SSH前锁定，无172上传／activation；线上仍171r-c1d3e58479d3c1880690524a／local-server-171。下文使用契约不是生产业务旅程或正式验收；source-only初稿时tests未开始，后来准确结果不回写成此前已通过。

## 1. 先看哪一层证据

本批推进[170的34项优化积压](<../development/170-optimization-backlog.json>)中的限定软件子范围，声明 **C172-01—C172-06六项任务**，不是把34项全部关闭。它们对应六个共享投影／fixture模块：runtime-capabilities、run-evidence、file-draft-stage、file-lifecycle-evidence、office-capabilities、project-template-coverage；C172-05含Office和模板两模块，C172-06负责根入口、fixture和collector集成，不应把模块数当成业务用例通过数。

| 层次 | 能回答的问题 | 不能替代的证据 |
| --- | --- | --- |
| Source-supported | 当前源码是否有受控入口、边界和消费者 | 安装、发布启用、当前权限、provider健康、真实业务验收 |
| 当前会话RuntimeOptions | 当前有权读取的会话接口返回了哪些可选配置、为什么不可选 | 完整候选／安装台账、整个Skill目录、broker或模型在线 |
| 当前Run及专用回执 | 这个准确运行记录了什么授权、操作、草稿或正式版本 | 通用工具完整来源链、整个业务完成、独立人工验收 |
| 当前清单和逐item回执 | 这份plan、这个item、这一generation的已知对象确认到了哪一步 | 未知孤儿／派生对象、其他清单、实际释放空间 |
| Terminal／发布回执 | 封存后实际运行了哪些命令，得到什么产物、是否准确启用 | 仅由计划、源码存在、成功文字或截图推导出的结论 |

保留schema137和现有API：这些说明不新增endpoint、migration、写授权或自动启用步骤。原恢复、上传、扫描、promotion、人工commit、初始化和retirement命令仍按原权限、原会话及MFA规则执行。

## 2. C172-01：当前执行能力与safe reason

### 使用动作

1. 打开本人有权访问的秘书会话，查看“执行能力分层说明”。摘要只消费该会话现有runtime-options读取结果。
2. 逐层区分“源码支持”“候选与完整目录”“安装与发布启用”“当前会话”“Provider与broker在线”。只有当前合法响应中的配置可称为本次可选。
3. 在既有配置选择框明确选择，再确认本次请求；摘要不代选、不扩大工具范围、不授予执行权。
4. 读取失败、刷新中或结构不完整时，按unknown处理并重新读取。旧响应、空列表和错误文字都不能证明“没安装”或“服务已离线”。

共享[能力投影契约](<../../app/packages/contracts/src/runtime-capabilities.ts>)只在合法一致的available／reason／profiles响应下给出selectable或unavailable；配置身份、摘要、数量或结构矛盾保留unknown。五个已知safe reason如下：

| code | 面向人的含义 | 后续动作 |
| --- | --- | --- |
| CHANNEL_MANAGED | 会话由TG入口管理 | 从指定群话题发新的请求，不在摘要绕过渠道约束 |
| RUNTIME_UNAVAILABLE | 当前接口没有可选执行配置 | 核对当前配置；安装、启用、在线情况仍未知 |
| CONTEXT_UNAVAILABLE | 共同阅读范围或AI处理许可未通过当前核对 | 回到原会话、资料及许可核对 |
| RUN_NOT_ALLOWED | 当前权限只允许查阅会话 | 不由只读摘要申请或制造写权限 |
| CONVERSATION_READ_ONLY | 会话已归档 | 按既有流程恢复会话后重新读取 |
| 未识别code／null等 | 原因未识别 | 显示固定unknownfallback，不展开未知原始错误或猜测服务状态 |

Web与shared-mobile使用同一投影，分别由[Web能力摘要](<../../app/web/src/RuntimeCapabilitySummary.tsx>)和[移动能力摘要](<../../app/mobile/src/pages/secretary/capability-summary.tsx>)展示。源码包含八类秘书任务入口不等于八个Skill已安装或已验收；八源Skill仍为draft。

## 3. C172-02：运行结束、结果分类、业务回执分开读

### 使用动作

1. 在“任务当前进展”中展开“当前运行证据摘要”，核对准确run ID和当前事件版本。
2. 将运行state与outcome分开读：succeeded是运行成功状态，completed是运行报告分类，二者都不是整个事项完成或独立人工验收。
3. 查看专用回执项：授权、草稿、普通操作提交、正式文件版本、文字采纳、合同正文采纳、固定执行或TG入队等含义不同。
4. 需要后续处理时使用已有准确结果组件或普通业务入口；摘要中的result_refs只是返回引用，不是工具执行证明，也不从模型消息正文构造可信链接。
5. 证据冲突、身份不一致或结果未确认时重新读取，不因“成功”文字重新提交或自动重放。

[Run证据契约](<../../app/packages/contracts/src/run-evidence.ts>)核对当前运行身份、版本及last_event_seq，关联专用记录的run_id与意图摘要，再复用既有专用回执校验。缺少通用工具receipt或完整来源链时明确unknown；没有返回的证据不得补造。

| 观察到的记录 | 最多可作的解释 | 仍需人核对 |
| --- | --- | --- |
| authorized | 已记录准确范围授权，尚无提交回执 | 当前登录、范围、依赖与本次后续动作 |
| 文件committed及准确版本链相符 | 已返回正式文件版本回执 | 正文是否被业务采纳、副本情况与独立验收 |
| 普通业务草稿新建／修订回执 | 草稿操作已返回 | 人工核对、送审、审批、生效 |
| OA送审回执 | 已送审 | 审批通过与业务生效不是同一步 |
| 文字提案／文字采纳 | 提案待采纳，或准确修订已采纳 | 不能外推为审批通过 |
| 合同正文文件已提交 | 正文文件版本已有准确记录 | 尚未采纳进合同、合同是否生效须分别核对 |
| 固定范围执行／原群入队回执 | 已返回准确普通执行或入队证据 | 入队不等于实际送达，不重建旧权限链接 |
| 无专用回执，仅result_refs／模型正文 | 引用或文字已返回 | 执行事实和业务完成均未知 |

[Web运行摘要](<../../app/web/src/RunEvidenceSummary.tsx>)、[移动运行摘要](<../../app/mobile/src/pages/secretary/run-evidence.tsx>)均为只读；原有结果组件继续负责准确导航及当前权限读取。

## 4. C172-03：逐草稿阶段不是恢复授权

[草稿阶段契约](<../../app/packages/contracts/src/file-draft-stage.ts>)逐draft解释，不把一个请求的其他草稿等同于已提交版本；正向选择资格只复用原[makeFileRecovery规则](<../../app/packages/contracts/src/file-recovery.ts>)，不另造更宽松的资格逻辑。

| 阶段 | 应如何理解 |
| --- | --- |
| upload／verification | 上传登记或完整性校验中，不是scan clean或正式commit |
| scan | 扫描待核对；pending、failed、unknown不等于安全 |
| promotion | 正式存储候选准备中，尚未等于正式文件版本 |
| ready | 候选／plan_hash已就绪，仍须准确正式操作和版本回执 |
| saved | 临时上传expired／failed／aborted；不据此认定保存内容已丢失 |
| blocked | 草稿或扫描阻断，不能把隔离、风险、无法扫描或豁免变成恢复权 |
| abandoned | 永久停止该草稿恢复；不是删除回执或空间释放 |
| committed／not_selected | 本草稿准确版本已提交，或本请求另一个草稿已提交；均不能把已提交请求拿来恢复 |
| reconcile | interrupted待对账，不作为明确停止，不重放commit |
| unknown | 记录缺失／冲突、内容或版本未核实；不推断扫描、提交、丢失或资格 |

### 使用动作

1. 进入“恢复已保存草稿”→“选择旧草稿继续处理”，读取准确原请求和原运行；需要更早历史时继续分页，不把未加载历史当成不存在。
2. 逐项核对draft ID、内容SHA-256、原目标、准确基础版本、差异及阶段说明，选择本次确切草稿。
3. 核对selection：selectable仅表示现记录允许选择；denied按固定原因处理；缺Run／Conversation／actor时selection为unknown，只有阶段观察不能承诺可恢复。
4. 勾选已核对后，“将准确草稿恢复加入请求”。**选择本身不发送**，不是继续原run。
5. 明确发送新请求。发送时仍由原服务重核当前登录、目标、基础版本、依赖和权限，并重新上传、校验、扫描与正式提交。

原授权current仅绑定原登录；changed或legacy_unbound不能续用，但也不应被解释为永远不允许建立新授权。明确停止只包括既有规则允许的succeeded／failed／cancelled；interrupted须先对账。恢复链及内容边界沿用既有规则，不以本投影放宽。

Web入口见[草稿恢复消费者](<../../app/web/src/ConversationFileRecovery.tsx>)；shared-mobile见[移动草稿恢复消费者](<../../app/mobile/src/pages/secretary/file-recovery.tsx>)。永久放弃是原独立命令，仍须人工原因、准确草稿、当前权限和MFA；后续清理需要另一固定计划及观察期，不能把abandonboolean编造成receipt ID或时间。

## 5. C172-04：已知生命周期与准确absence回执

### 使用动作

1. 在文件“原件保留与清理”或目录“已完成上传草稿”中读取原件、固定清单和全部所需分页。
2. 核对scope、plan ID／version、snapshot与source SHA-256、target、当前item ID／version／ordinal／provider／role／generation。
3. 选择“查阅原件回执”，只把该item既有GET返回的分页绑定到它，不按相近时间、provider或generation拼接其他item的回执。
4. 区分summary_absence与exact_current_absence：后者要求当前item的succeeded、confirmed_at和同generation的confirmed_absent相符。
5. 需要批准、停止、重试或重新授权时走既有独立人工命令。只读摘要不会替人批准，不触发删除或自动重试。

[生命周期契约](<../../app/packages/contracts/src/file-lifecycle-evidence.ts>)复用原file／folder计划及cleanup receipt校验。CleanupReceipt本身没有item_id，因此绑定来自准确item查询，而不是回执字段的臆测关联。旧generation可作历史列示，不能替代新generation确认。

- **not_loaded／partial／complete是本查询分页覆盖**。只有当前查询的has_more／next_cursor已明确结束且未失败才称complete；这不证明整个存储、其他清单或未知来源完整。
- 当前item已记录成功与时间、尚未读到同轮receipt：只称summary_absence。读到receipt却和当前item冲突：unknown，刷新核对。
- approved、queued、running、retry_scheduled、failed、blocked或cancelled不等于confirmed_absent。
- 停止只影响剩余操作，已有成功和永久停用屏障继续保留，不恢复已处理原件。
- released_bytes保持null。确认已知对象不存在也不证明释放了多少空间，不按原size_bytes加减配额，不把abandon或absence当space credit。
- 未知来源、未知孤儿、未列入清单的派生对象及其他清单保持unknown。

端侧入口为[Web原件清理](<../../app/web/src/ObjectRetirement.tsx>)和[移动原件清理](<../../app/mobile/src/pages/files/retirement.tsx>)；刷新或权限变化后须重新核对准确记录，不能继续展示未验证的旧回执。

## 6. C172-05A：Office按操作说明，不作“一切Office均可用”承诺

[Office能力契约](<../../app/packages/contracts/src/office-capabilities.ts>)将读取、正文提取、新建、准确unit编辑、秘书草稿恢复分开。后缀只用于发现入口，媒体类型、当前HEAD、原件摘要、scan和workspace仍须服务端与既有消费者核对。

| 操作 | 使用方式／当前源码边界 | 不得外推 |
| --- | --- | --- |
| 只读workspace | 读取准确当前版本，核对file ID／version／HEAD、原件SHA-256和workspace摘要；无更新权仍可尝试读取 | 可读不等于可编辑，读取失败／不完整不开放编辑片段 |
| 正文提取 | DOCX为docx-v2，XLSX／PPTX为office-v1独立派生层 | 源码支持不等于该版本已提取成功；派生正文、公式缓存、布局限制仍在 |
| 人工新建 | Web／Android原上传adapter、当前目录can_upload及既有新建流程 | 文件可读／can_update不授予目录新建权限 |
| 准确unit编辑 | 准确OfficeRead、当前与回执can_update、可写平台adapter、unit.read_only=false同时成立 | 不支持自由重排版，不修改只读片段，不凭不完整依据生成／入队 |
| 秘书草稿恢复 | 从本人准确停止草稿另选，固定原件／模板、recipe与候选摘要，独立新运行授权 | 工作区本身不恢复、不继承旧run授权，不套用人工原件上限 |

### 人工使用步骤

1. 选择准确当前文件→“查阅 Office 内容 / 编辑能力”。Web即使没有更新权，也可以尝试只读读取；shared-mobile读取同样不能生成写权限。
2. 查看操作能力、警告与workspace片段。重新读取会清空本地修改；依据变化时重新核对，不沿用旧HEAD或旧摘要。
3. 仅在平台与当前权限允许时修改开放unit，或在有can_upload的目录人工新建。
4. 生成并核对候选文件，再明确确认加入原上传队列。候选并非正式版本，后续上传、完整性校验、scan、promotion、人工commit仍独立进行。

人工边界为原件1 byte—8MiB、候选≤12MiB、workspace≤2000 units、单value≤8192 bytes、总workspace内容≤512KiB；秘书原件／候选≤1MiB、编辑1—64项、结构化输入≤48KiB。它们是不同操作边界，不能相互套用。复杂Office、原布局保真、真实业务样本及真实模型执行继续external-open。

## 7. C172-05B：模板只说明准确字面覆盖

[模板覆盖契约](<../../app/packages/contracts/src/project-template-coverage.ts>)读取已取得的固定模板，不自行fetch、初始化或解析当前修订：

- 核对准确template ID、记录version、发布revision、content_hash及state；plan依据必须匹配ID／published_revision／schema_sha256，漂移显示mismatch并隐藏覆盖内容，不自动替换成“最新模板”。
- 初始化视图缺少准确模板依据时显示missing_basis，不能把当前模板反向归因为旧项目的初始化来源。
- 未选模板只说明新项目三个标准默认目录“合同、交付、工作资料”；草稿、停用、未知、invalid分别说明，不能称当前可执行。
- 目录按规范化名称去重统计，标准同名目录复用；任务、里程碑、固定文件只是声明，不是生成、执行或验收。
- 固定文件仅TXT／Markdown字面文本：不插值、不替换项目名、不读取／下载URL、不执行远程资源、不生成Office、不替换旧项目、不替代公司制度与授权审批。
- 旧修订files缺失、显式空files、存在files分别说明。每文件1—48KiB、最多20文件、完整schema≤256KiB（含JSON转义）；超过或不合法的声明不保证生成。
- content_hash是接口声明的模板完整内容摘要，不是单文件checksum；本投影不重算认证模板hash，单文件checksum来源unknown。不能把模板hash填进每文件摘要。

人用时先核对当前选定修订覆盖，再通过既有项目创建／计划流程明确操作；固定文本文件仍须在原初始化记录中查上传、扫描、正式提交和准确版本。模板管理Web见[固定内容消费者](<../../app/web/src/ProjectTemplates.tsx>)；移动项目选择见[项目设置消费者](<../../app/mobile/src/pages/project/setup.tsx>)。模板覆盖说明不是公司政策已采纳的证明。

## 8. C172-06：两端入口、六模块fixture与工具声明

[contracts exports](<../../app/packages/contracts/package.json>)声明六个共享投影入口；[Web会话根入口](<../../app/web/src/ConversationMessages.tsx>)和[移动秘书根入口](<../../app/mobile/src/pages/secretary/index.tsx>)连接能力／结果摘要，原专用组件保留。根集成还负责纠正旧“完成”措辞，不能用一个摘要掩盖其他消费者的状态语义。

[移动172 suite manifest](<../../app/mobile/tsconfig.optimization172-test.json>)、[移动脚本](<../../app/mobile/package.json>)和[batch collector](<../../app/scripts/run_optimization_batch.py>)已纳入完整seal并统一执行；实际六模块92通过，完整client及受影响tool准确数字、失败、复用来源见[最终验证](<../quality/172-batch-functional-verification.md#本地最终结果准确回执口径>)。本次文档收口仅读取既有回执，不再次执行tests／build；进度投影不能替代terminal证据。

## 9. 各端区别与保留事项

| 客户端 | 这批只读说明的源码消费 | 写入／产物边界 |
| --- | --- | --- |
| Web | React能力、运行、草稿、生命周期、Office、模板说明 | Office可按原adapter与当前权限尝试新建／准确unit编辑；新增无更新权只读入口，不绕过服务端权限 |
| 微信 | shared-mobile同一读模型与普通入口 | Office始终只读；源码或未来mini构建都不是平台发布、真实样本或模型验收 |
| 抖音 | shared-mobile同一读模型与普通入口 | 与微信一样，Office始终只读，不声称平台已发布 |
| Android | shared-mobile读说明及既有原生Office adapter的源码目标 | 仅source-bound描述；本批Android JS／新APK延期，不称已装入用户APK或已验收 |

**源码进度172，部署身份仍171，两个层次不混用。** [当前台账](<../delivery/current-state.json>)采用172verified_partial／25partial9pending，deployed层不提升；[171最终回执](<../quality/evidence/batch-round-171/171-final-verification.json>)及[新鲜只读baseline](<../quality/evidence/batch-round-172/172-preactivation-readonly.json>)保持r-c1d3e58479d3c1880690524a／schema137／887files／local-server-171与批准的intranet HTTP。vault锁定后的172没有上传或activation，不将172本地产物称为线上可用。

真实provider／模型、broker≥255、复杂Office真实samples、公司政策、云／TG／平台正式验收保持开放；现broker249不启用，八源Skilldraft、23正式包open、五项exclude不变。OPT09—13仍需测量，不凭idle快照调pool／PG；OPT26／29属于后续独立完整波。零TLS／HTTPS／CA、零既有路径权限修改，不使用Docker／WSL／VM／模拟器。本稿不创建浏览器、截图或临时服务，不接触network、vault、SSH。


## 本地交付与媒体限界

[172本地最终回执](<../quality/evidence/batch-round-172/172-local-final-verification.json>)／[predeployment](<../quality/evidence/batch-round-172/172-predeployment-verification.json>)／[独立验包](<../quality/evidence/batch-round-172/172-independent-inspection.json>)分别固定结果及本地产物；[exact954＋35复用证明](<../quality/evidence/batch-round-172/172-reused-backend-runtime-inputs.json>)不意味着重跑171native164／runtime77。保留初始失败、mapping-amendment及repair1unknown／partial输出。

媒体：[171匿名登录](<../quality/evidence/batch-round-172/preactivation-login.png>)、[合成能力观察](<../quality/evidence/batch-round-172/synthetic-capability-observed.png>)、[合成读取失败隐藏旧profile](<../quality/evidence/batch-round-172/synthetic-capability-read-error.png>)、[草稿／模板unknown](<../quality/evidence/batch-round-172/synthetic-draft-template-unknown.png>)。初JobObject失败后按文档受管foreground恢复；合成button只click一次，工具临时input-state恢复失败后sync观察已生效，未重放。会话／loopbackserver／daemon全关闭，无生产登录／业务写入、provider调用或真实业务旅程验收；见[浏览器回执](<../quality/evidence/batch-round-172/172-synthetic-browser-verification.json>)。保留34OPT分项、23formalopen／8Skillsdraft；[173后续owned波](<../development/173-owned-operations-wave-design.md>)仍仅设计。
