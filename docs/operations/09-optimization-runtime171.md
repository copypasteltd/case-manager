# 09：171优化首批运行与交付使用（partial）

> **当前171已完成首批限定源码验证、构建与HTTP部署；准确当前结果见本页末尾最终主集成收口及最终回执。下列草稿时点文字保留历史，不代表当前仍未部署。** 23正式包仍open，34项优化并非全部完成。

> **适用的是171封存源码，不是当前169线上已经具备或启用全部171能力。** 本稿只写使用契约、默认值和partial限制，不执行命令、不启用观察、不调参、不改服务。repair2受影响复验与新包构建结果由主集成人员收齐后更新[171验证记录](<../quality/171-batch-functional-verification.md>)；本稿不宣称171 deployed。

当前线上仍是r-f1bca0c9715d9930cd4953d6／schema137、已批准内网HTTP目标。保持169原服务、PG参数、TLS／CA及既有路径权限原样；现行基线见[169内网HTTP运行记录](<08-http-local-server.md>)。首批范围、34个OPT及后续依赖见[171源码闭环](<../development/171-batch-functional-closure.md>)与[完整代码计划](<../development/171-batch-code-plan.json>)。

## 1. 普通用户如何使用修复后的入口

### 1.1 任务清单

四个任务组“我的未完成／我的逾期／我参与／可安排的未分配”统一使用[共享清单URL契约](<../../app/packages/contracts/src/work-inventory.ts#L48-L51>)。Web进入已有项目页的准确task入口，移动仍进入准确task详情。链接不是写权限或参与授权，打开时继续由服务端核对当前范围；无效project／task标识拒绝，不能手改URL借权。

### 1.2 费用付款与费用编辑

[费用付款](<../../app/web/src/CostPayment.tsx>)及[费用编辑](<../../app/web/src/CostEditor.tsx>)使用[会话内财务意图](<../../app/web/src/finance-intent.ts>)与[当前会话核对](<../../app/web/src/useFinanceIntent.tsx>)：

| 状态 | 用户应做什么 | 不代表什么 |
| --- | --- | --- |
| pending | 等待准确回执；窗口busy阻止关闭／Esc及再次提交 | 不是已成功，也不可把中断当回滚 |
| unknown | 保留原永久来源、command key、入口、原依据与可用request ID；只读进入原记录或列表核对 | 没找到列表项不证明未入账；不能换source或幂等键重发 |
| confirmed | 从原记录继续；另一笔经济意图需显式选择“明确登记另一笔” | 导航／cache刷新失败不解锁旧写意图 |
| blocked | 重新核对权限、来源、版本或会话 | 不能沿用旧批准自动重试 |
| rejected | 服务明确拒绝后更正输入，仍保留原核对标识 | 不是连接中断／5xx／不完整回执的同义词 |

核对标识只存本标签页当前会话内存，不写localStorage／sessionStorage／IndexedDB，不保存请求body、附件内容、MFA批准或完整回执。离页把未决命令转unknown并终止本页网络所有权，不宣称数据库撤销。session epoch／用户／授权／有效期变化清理旧输入与回执，不让新会话继承旧写授权。准确现有费用修订需与已确认版本／revision／hash一致后显式继续；不是自动生成另一笔。

### 1.3 移动完整待办与首页

[完整待办控制器](<../../app/mobile/src/pages/home/inventory-controller.ts>)的核对窗口是从首次读取开始30秒，分页不延长：initial_loading／ready／paging／expired／error／cancelled分别显示，过期、隐藏、取消或身份变化收起旧资料。到期后可从首页重新核对；即使后台timer晚触发，实际时钟已到的响应仍拒绝回填。repair2对expiry与cancel终态原因的修正须按准确后续回执确认，不由本说明替代执行。

[首页控制器](<../../app/mobile/src/pages/home/home-controller.ts>)先读取共同/me，再分别读取任务、通知、业务待办、申请与交付四个只读区域；30秒[读取生命周期](<../../app/mobile/src/pages/home/read-lifetime.ts>)主动settle无限等待。普通500、超时或单区取消只影响该区，重试单区前必须刷新/me；401／403、session／authorization变化或共同/me失败则清空全部旧资料，不显示“旧权限成功卡片”。这是GET隔离，不扩展到任何写命令重试。

### 1.4 报表四类型

[报表查询](<../../app/backend/internal/finance/report_query.go>)及[导出列表](<../../app/backend/internal/finance/report_export_list.go>)统一接受incurred、cash、forecast、amortization。创建、列表过滤、状态、历史与准确CSV按同一kind走原流程；非法大小写／别名不自动转换。owner范围、当前权限、近期人类MFA、cursor绑定、固定快照和已完成CSV不因新增类型一致性而改变。

## 2. Web JSON／refresh的功能deadline

[Web API](<../../app/web/src/api.ts>)通过[request deadline](<../../app/web/src/request-deadline.ts>)限定请求和响应体读取，主动race settle并尝试中断transport；transport忽略abort时也不让UI无限busy。

- 普通JSON请求20秒；refresh10秒。它们是功能存活界限，不是性能指标、吞吐承诺或所有下载／上传超时的统一政策。
- GET的主动取消保留调用方取消原因；deadline为REQUEST_TIMEOUT。共享refresh为单flight，某个等待者取消不取消其他等待者；refresh超时报告SESSION_REFRESH_TIMEOUT并清除flight以允许以后新核对。
- 仅GET在401时允许一次受控refresh后重读。已派发POST／PATCH遇中断、timeout或缺失响应均可能RESULT_UNCONFIRMED，不自动refresh重放写入，也不制造新命令key。
- 取消请求或关闭页面不能证明服务端没有提交；财务窗口继续使用上节的unknown核对，不以客户端timer判断业务回滚。

## 3. 脱密HTTP与数据库观察

### 3.1 HTTP观察不是请求／正文录制

[HTTP观察器](<../../app/backend/internal/httpapi/observation.go>)记录服务端生成request ID、允许的方法名、ServeMux已注册route模板或unmatched、真实状态、受限业务error code、duration、是否已提交响应及release／configuration身份。它不记录原始path、query、headers、body、actor、tenant或resource ID。release／configuration只从当前进程显式环境读取并格式校验，缺失或不合法为unknown，不查询台账猜值。

HTTP模板／状态观察与可选DB采样是不同层：**CP_OBSERVABILITY_ENABLED默认false仅指额外数据库tracer／sample，并不表示HTTP正常request日志完全关闭。** middleware保留Flusher／Hijacker／Pusher／ReaderFrom等底层能力，不把写出的状态码按业务成功猜测。

### 3.2 DB采样配置与使用边界

[数据库观察源码](<../../app/backend/internal/platform/database_observation.go>)由[OpenDatabase](<../../app/backend/internal/platform/database.go>)在进程打开pool时装配。不是热更新开关；本稿不启用线上观察或重启任何服务。

| 显式环境名 | 默认／有效范围 | 语义 |
| --- | --- | --- |
| CP_OBSERVABILITY_ENABLED | 未设置或false；只接受true／false | 默认不安装DB tracer；未观察不是零延迟 |
| CP_OBSERVABILITY_SAMPLE_EVERY | 100；整数1–10000 | 各operation先取第一个，再每N个取样；Observed与Samples分母分开，不是随机全量追踪 |
| CP_RELEASE_ID | 格式r-加24位小写hex；缺失为unknown | 只作当前进程已知身份标签，不自动建立部署成功 |
| CP_CONFIGURATION_ID | 受限小写配置名；缺失为unknown | 只作当前进程已知身份，不读secret或推断启用配置 |

可信同进程调用ReadDatabaseObservation(pool)取得固定大小只读快照；采样HTTP请求可附固定聚合。没有公开metrics端点、后台exporter、采集goroutine或timer，不自动把跨组织诊断暴露给普通业务用户。

固定五类operation：pool_acquire、sql_client、transaction_client、copy_client、batch_client；累计Observed／Samples、error／canceled／deadline／incomplete／rollback及13桶直方图。上界1、5、10、25、50、100、250、500、1000、5000、15000、60000毫秒加溢出桶，桶非累计；总和／max截至60秒但溢出桶保留。事务追踪每连接最多一个top-level，map上界64，释放／丢弃未完成事务记incomplete。

**限制：** 不留SQL、args、connection、自由route／tenant标签或原始错误文本。SQL／transaction为客户端elapsed，可能含网络、取行、应用工作与服务端等待，不是纯PG执行／lock耗时。事务边界取server TxStatus，不解析SQL；nested savepoint及同batch内BEGIN+COMMIT不能单独恢复。无样本／低样本不生成p95，不拿空轮询rollback当经济业务失败率。

## 4. 池参数与只读连接预算：默认保持原样

[池配置源码](<../../app/backend/internal/platform/database_settings.go>)是每个进程的显式bounded override，不是硬件选型器；pool获取等待仍使用调用方context。部署前必须确认确切环境传递与配置审核，本稿不建议直接向既有生产环境加变量。

| 环境名 | 默认 | 允许值 |
| --- | --- | --- |
| CP_DB_POOL_MAX_CONNS | 10 | 整数1–64 |
| CP_DB_POOL_MIN_CONNS | 1 | 整数0–64且不大于max |
| CP_DB_POOL_MAX_CONN_LIFETIME | 30m | 1m–24h、整毫秒duration |
| CP_DB_STATEMENT_TIMEOUT | 15s | 1s–1m、整毫秒duration |
| CP_DB_IDLE_TRANSACTION_TIMEOUT | 15s | 1s–1m、整毫秒duration |

不合法值fail closed，不回显配置值或连接密码。ReportDatabaseConnectionBudget要求准确启用服务的1–32组pool settings、独立读取的PG max_connections及人工审核的reserve；只计算sum(max)+reserve是否在限内，不读取CPU／内存、不改参数、不代表实际连接利用率。当前169四普通进程的默认max合计40、min合计4；PG80／shared_buffers128MB保持不变。观察到低空闲流量没有扩池理由；SQL／CSV／lease／PG tuning仍需隔离固定合成数据control／rollback实验。

## 5. ConsumerLag：只读helper，尚非生产监控闭环

[ConsumerLag](<../../app/backend/internal/jobqueue/consumer_lag.go>)要求调用方给出**真实启用服务的Consumer descriptor**与显式DegradedAfter，不从events猜启用状态。只供可信本地跨组织聚合诊断，不是公开业务API；当前没有自动挂接所有worker周期采集、心跳、告警或修复动作。

- 每个consumer按自己的processed_events identity与声明event types计算未处理量，published_at刻意无关；已被A消费不代表B完成。
- 一条只读、无锁、至多5秒caller deadline的语句投影pending／processed、最老待处理年龄、最后processed、linked job各state、过期lease、claim delay、最后成功及missing job reference。不执行Build、不enqueue／claim／update／mark-published，不改幂等、fence、lease或事务边界。
- Disabled直接返回disabled，不访问DB。启用时要求schema version1–10000、1–64个不重复event types、1秒–24小时阈值。无DB／query失败返回unknown，部分scan计数不作空队列成功。
- 成功快照先为observed；没有历史又无pending或缺job reference仍unknown；达到显式年龄／claim阈值、出现expired lease或dead时可degraded。observed只代表有快照，不代表heartbeat／end-to-end送达；degraded不授权重试。

当前partial是“有只读准确投影与fixtures”，不是“所有ordinary worker都有持续consumer健康”。真实PG fixture先前失败与受影响复验单列于[验证草稿](<../quality/171-batch-functional-verification.md>)。

## 6. 原生PG目的地、六工具与CI证据层

### 6.1 六个release工具闭包

[固定目录清单](<../../app/deploy/release/catalog.py#L5>)及[拷贝工具逻辑](<../../app/scripts/build_production_release.py#L161-L165>)将下列六项一起纳入准确包，不允许“本机import到却未打包”的依赖缺口：

[ bundle工具 ](<../../app/deploy/release/bundle.py>)、[catalog](<../../app/deploy/release/catalog.py>)、[controller](<../../app/deploy/release/controller.py>)、[Telegram配置工具](<../../app/deploy/release/telegram_config.py>)、[broker服务工具](<../../app/deploy/release/broker_service.py>)、[pg_native](<../../app/deploy/release/pg_native.py>)。它们被打包不代表相应服务已启用；broker仍不能在systemd249上启动。

### 6.2 连接参数与可选toolchain manifest

[共享PG适配器](<../../app/deploy/release/pg_native.py>)把审阅连接解析成独立PGHOST／PGPORT／PGUSER／PGPASSWORD／PGDATABASE等allowlisted环境字段，清理ambient PG、loader及Python注入；不把URI／密码放argv。显式intranet模式只允许literal loopback且SSL-off，不建TLS／CA；其通用verified-TLS分支存在不构成当前启用许可。

可选toolchain manifest必须是有界本地绝对普通文件，包含format=1、binaries、libpq、extensions、loader_environment、service_identities。每文件固定path／SHA-256，拒绝symlink；可选LD_LIBRARY_PATH只能是声明libpq的父目录。核验只报告文件bytes、hash及POSIX mode可达性，不chmod／chown，不执行ldd、loader、extension或runuser。

**元数据不证明动态链接：** linkage_observed、root_execution_probed、service_execution_probed均false；mode bits不涵盖ACL／LSM／mount／实际有效身份。它不是动态库全闭包探针。仅在另有真实执行回执时可说“该精确psql在该隔离目标执行”；不能反向宣称所有服务身份／库已验证。

### 6.3 原生CI怎么读证据

[原生CI入口](<../../app/scripts/native_ci_release.py>)要求专用非root Linux、clean committed checkout、无开发身份的新目录、Node22.15–22.x与native PG18。完整run包含依赖安装、Python发现、全Go、客户端及build；**本稿没有执行它，局部契约检查也不等价完整CI。**

Python逐test ID记录pass／failure／error／skip／not-run，并把source hash／discover count／terminal outcomes绑定；Windows的4个Linux skips保持skipped，不变pass。scripts下历史scenario CLI只盘点、显式deferred，不以import时副作用代替unittest。Linux专属边界需真实发现ID且全pass；即便边界fixture通过，kernel broker／systemd隔离仍需另证。

隔离PG选择随机非5432端口，以显式loopback字段执行SQL并核对actual port／database／user；仅停止准确自有data／binary／PID，保留原DB及服务。现有[隔离PG18实证](<../quality/evidence/batch-round-171/linux-pgci-repair1.json>)为repair1source、58765端口且cleanup通过，不是full CI／model／生产DB执行。

## 7. 确定性gzip与source-bound组件组装

### 7.1 静态assets

[静态资源工具](<../../app/scripts/static_assets.py>)只对允许的flat hash-named文本assets生成gzip sidecar：level9、mtime0、空filename。保留原bytes与原hash，登记gzip bytes/hash；拒绝私有／source map／特殊文件／symlink／嵌套或孤儿gzip。已有sidecar必须与确定性原内容完全一致。根HTML、API、上传／下载与敏感正文不在本压缩范围。

linux-amd64初始artifact安全上限：被纳入文本assets清单的总原始16MiB／gzip8MiB、最大JS原始512KiB／gzip192KiB；这是artifact bytes ceiling，不是wire budget／UI耗时或性能改善。整个公共树另有文件数与byte上界。模板仅在/assets/启用gzip_static与Vary；保持原no-store HTML与API代理政策，未因此配置TLS／CF。

### 7.2 fresh默认；reuse必须显式pin

[生产打包入口](<../../app/scripts/build_production_release.py>)默认fresh，在新的本地输出目录封存source、准确工具指纹／版本、五组件和包manifest。以下仅为后续受控执行说明，**本轮文档编写没有运行**：

    python app/scripts/build_production_release.py --output app/.local/<new-fresh-directory>
    python app/scripts/build_production_release.py --output app/.local/<new-assembly-directory> --reuse-components app/.local/<exact-prior-build-directory> --reuse-components-sha256 <independently-retained-receipt-sha256>

五组件是platform、agent-native、status-bridge、web、runtime。[组件绑定器](<../../app/scripts/component_receipts.py>)将source路径／bytes／hash、Go或npm locks、工具二进制／compiler指纹、固定flags、linux-amd64 profile及Skill输入纳入key。runtime还用当前packager resolver与filter盘点**真正安装并被打入包的dependency bytes**，验证打包前／后不漂移，比较最终包内依赖，不只信lockfile或版本字符串。

reuse必须给出明确旧目录与独立保留的component receipt hash，核验旧包seal、准确五组件keys／输出hash／bytes及包内绑定，拷贝前后再校验；找不到或漂移即拒绝，不搜缓存、不退回旧dist、不在失败时悄悄重编译。当前是**五组件全部匹配才组装**，不是混合fresh／reused的通用DAG调度；published Skill overlays要求fresh。无关mobile-only source改变可更新整体source来源而不改变这些组件key，但不能据此复用受影响业务测试。

生成的component receipt是provenance，不是签名、信任背书、tests／Linux／部署证明；build report继续显式linux_executed=false、systemd_executed=false、deployed=false、production_ready=false。真实构建、assembly复用及最终archive inspection要分别留据。本稿不提供尚未完成的171release ID或大小计数。

## 8. 单一current-state离线投影

[结构化台账](<../delivery/current-state.json>)通过[离线验证器](<../../app/scripts/current_state.py>)管理code、local-test、deployed、config、accepted五层，以及fresh／reused／deferred、immutable source refs／pointer／exact value／source hash。计划与标题不是实现，aggregate pass不是目标启用，目标启用不是formal acceptance。

受控命令说明如下；当前文档授权**不运行、不修改台账、不render写入投影页**：

    python app/scripts/current_state.py validate
    python app/scripts/current_state.py plan
    python app/scripts/current_state.py render
    python app/scripts/current_state.py render --apply --expect-plan-sha256 <reviewed-plan-sha256>

validate／plan／默认render均只读。apply须相同plan hash与owned marker／预期bytes，唯一写目标是[优化状态投影页](<../delivery/06-optimization-progress-171.md>)；不改其他入口／历史回执，不执行tests／build／network。mutable计划as-of漂移提示warning，不自动提升事实；future未pin来源保持pending；immutable不匹配fail closed。23GAP继续open、5excluded不当pass、34OPT保持逐项partial／pending等诚实状态，由主集成人员以真实回执更新。

## 9. 运行前仍不可省略的边界

- 不凭低idle快照增加pool／PG／workers，不用新增采样制造“优化X%”或业务p95；固定control实验仍另行待做。
- 不把只读ConsumerLag helper当生产采集、默认off的DB观察当已启用、toolchain metadata当实际加载闭包、组件key当业务回归。
- 不重bootstrap既有DB，不动TLS／HTTPS／CA、既有权限、旧PG14、80／443或无关服务；未来CF origin由用户明确配置，不盲改proxy headers。
- 全四端目标、23正式包、8draft Skills保留；Android JS／新APK延期，真实cloud／TG／model／公司制度／正式旅程未完成。
- 不使用Docker／WSL／VM／emulator；临时PG／进程仅清理自有资源。任何未收齐terminal receipt的测试或build仍pending。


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
