# 169：内网IP HTTPS与Local-server原生部署边界

> **最新目标已部署（正式验收仍partial）：** Local-server内网HTTP为http://192.168.196.204:18480，r-f1bca0c9715d9930cd4953d6／137迁移／806文件；DB＋四Go服务active-enabled，Web／API／内部ready200，public health404，无pending／gate。零TLS／CA／HTTPS、无既有权限改动；用户后配CF时须调整public／allowed origins而非盲信头。管理员密码验证通过但MFA待enroll。首次PGlib14误载失败后以新lib18副本／owned launcher准确人工续接，不冒称首次apply成功；旧服务／原权限保留。当前操作以[HTTP手册08](<08-http-local-server.md>)及HTTP回执为准，本文以下HTTPS与早期暂停只保留历史，不是当前目标指令。

> **169实际状态为partial。** 本机发布69pass／4Linux skip、bootstrap24，最终137／806服务器包构建验包通过；目标仅工具安装，DB／CA／app未初始化，部署ACL阻断。
> **fresh必须先root bootstrap成功取得prepared回执，之后才能创建任何/var/lib/copypaste-release目录，哪怕是空目录。禁止先mkdir全部release目录。**

## 当前状态：准备不等于上线

本手册是169完整代码批次的一部分，**没有写入测试／构建／应用部署成功**。主线最初SSH预检为Ubuntu22、systemd249、Node20、PG14；后续报告已原生安装Node22.23.4、Go1.27.3、PG18.6，不改系统默认工具。数据库／应用尚未启动，实际状态以[169验证登记](<../quality/169-batch-functional-verification.md>)及主线原始回执为准。本作者没有读取Vault、SSH或调用目标网络。

负责人已报告[原生root首次基础设施工具](<../../app/deploy/bootstrap/local_server.py>)及[17组合成夹具](<../../app/deploy/bootstrap/test_local_server.py>)源码写完、未运行。工具只建立独立PG18、TLS／CA、专用OS／普通运行与迁移DB角色、准确七份私有配置，默认拒绝覆盖已有不明目录，**不启动应用**；统一测试与部署仍pending，源码存在不是实际回执。

主线后续明确：PG18.6的build／install不包含“已确认pg_trgm贡献扩展安装”；后续调用在本机凭据暂存ACL被拒，未发远程，中文路径诊断失败后停止。当前是部署前置阻断，不是业务代码／远端DB失败，不绕过拒绝；实际后续见[验证登记](<../quality/169-batch-functional-verification.md#部署前置阻断不是业务检查失败>)。

## 目标与禁止扩大项

| 项目 | 选定设计／限制 |
| --- | --- |
| HTTPS入口 | `https://192.168.196.204:18443`，准确IP SAN＋客户端受信私有CA，不是HTTP开发模式 |
| API | `127.0.0.1:18440`，只loopback；public origin与准确HTTPS地址及端口一致 |
| PostgreSQL | 独立PG18集群拟18432，保留既有PG14／业务，不改历史迁移 |
| 受管Go服务 | api、notification、subscription、report-export；独立OS身份，运行DB身份与迁移登录分离；逐服务DB登录以完成首装配置为准，不虚报 |
| Web | Nginx提供包内静态资源，不是第五个platform服务 |
| 既有80／443与系统工具 | 不抢端口、不改默认Node／Go／PG、不接管无关服务 |
| broker／agent | 最低systemd255不降低；本机249不运行agent-native／agent／agent-reconcile |
| cloud／TG／model | 无真实配置不启用，如实显示未配置／不可用，不制造成功 |
| 范围 | 禁止Docker／WSL／虚拟机／模拟器，不新增真机、性能／实网120GB、历史迁移／容灾、AI费用控制 |

端点仅支持DNS或规范单播IPv4；IPv6字面当前拒绝。HTTPS、API、可选HTTP端口不能重复，非默认值须为1024–65535整数。高端口明确http_port:null，不监听80。见[端点校验](<../../app/deploy/release/catalog.py#L5-L48>)。

## 先盘点，再准备私有基础设施

**首装顺序不可颠倒：先完成首次基础设施bootstrap并保留prepared回执，之后才创建`/var/lib/copypaste-release`等发布控制器状态目录。bootstrap会拒绝已存在的release-state（包括空目录）、current／active指针或其他配置；不能提前按旧清单mkdir全部目录，也不能删除未知状态绕过检查。**

由root盘点当前systemd、Nginx、占用端口、已有copypaste单元／手工进程、服务UID及目录／证书权限。Nginx完整配置可能包含其他私有站点，只保私有检查记录。拟18443／18440／18432必须确认空闲；只停止明确属于本应用的旧进程，保留用户原业务。

生产数据库要求PG18以上。[发布控制器](<../../app/deploy/release/controller.py#L135-L152>)先查server_version_num，再检测迁移台账；[历史0035](<../../app/backend/migrations/0035_purchase_fulfillment.sql#L82>)不兼容PG14，不能删改历史SQL或台账。正常追加137不是历史迁移／容灾专项。

- root拥有冻结发布根、静态资源、独立版本目录，普通服务不可改写；秘密配置新编号目录0700／普通文件0600，拒绝symlink和额外文件。
- 普通运行账号禁止superuser／createdb／createrole／replication／bypassrls，迁移登录独立且不授普通服务。本次经主线指定为copypaste_app普通LOGIN与copypaste_migrator两类DB身份，各Go服务OS用户独立、只拿runtime凭据；不是逐服务DB登录隔离。历史迁移固定向copypaste_app限权，不能事后GRANT ALL TABLES破坏约束或扩大到迁移身份。
- 迁移登录只给普通升级权限；pg_trgm可由DBA预装，不为扩展给应用superuser。收紧PUBLIC的CONNECT／schema CREATE，pg_hba仅允许明确来源hostssl＋SCRAM。
- 运行／迁移连接同hostname／port／database、不同用户名，verify-full校验证书和SAN；普通服务不取得迁移连接。四个进程连接池预算分别核对。
- 初次随机MFA密钥与cursor key分开生成写root私有文件；已有部署不要重生MFA密钥导致旧密文不可解。DSN密码URI编码，不放argv／日志／manifest。

## 安装版工具与可信broker路径

完整安装[固定五工具](<../../app/deploy/release/catalog.py#L5>)：[bundle.py](<../../app/deploy/release/bundle.py>)、[catalog.py](<../../app/deploy/release/catalog.py>)、[controller.py](<../../app/deploy/release/controller.py>)、[telegram_config.py](<../../app/deploy/release/telegram_config.py>)、[broker_service.py](<../../app/deploy/release/broker_service.py>)。目标root目录0755、源码0644；root不能从普通用户可改checkout运行。完整manifest摘要应来自独立可信build回执，不自动信任同下载目录附带hash。

第五helper只解释root拥有的current／active两个受管指针，核对立即目标、current／pending记录、完整release／configuration指纹和enabled units，再用与候选preflight相同的真实broker命令。它不接受任意路径／环境覆盖；[Go trusted](<../../app/backend/internal/nativeruntime/linux_host.go#L32-L49>)仍逐祖先拒绝symlink。修复不消除[systemd>=255及精确pins](<../../app/backend/internal/nativeruntime/linux_server.go#L37-L94>)要求，本机249仍不可启动broker。

## 最小配置与停用服务

仅API也必须有四份固定配置：deployment.json、api.env、migration.env、telegram-ingress.json（无TG内容明确`[]`）。本次另加notification.env、subscription.env、report-export.env。禁止未知键／空值／重复键／引号或反斜线式shell语法；**不要source环境文件**，以可信parse_env和清理后的子进程环境使用。准确集合由[配置检查](<../../app/deploy/release/controller.py#L251-L310>)决定。

目标deployment.json结构（设计示例，不是已部署回执）：

```json
{"format":1,"hostname":"192.168.196.204","listen_address":"192.168.196.204","https_port":18443,"api_port":18440,"http_port":null,"units":["api","notification","subscription","report-export"]}
```

API必需CP_ENV=production、CP_HTTP_ADDR=127.0.0.1:18440、CP_PUBLIC_ORIGIN=https://192.168.196.204:18443、独立verify-full普通DB连接和MFA／cursor key。三个DB-only worker只拿普通运行DB连接、TLS参数及CP_ENV，不拿浏览器密钥／迁移连接／提供商凭据；本次首装按主线批准共用copypaste_app普通登录，各服务OS用户独立，不声称已具逐服务DB凭据隔离。通知fallback三个CP_NOTIFICATION_CONTRACT_*同时省略，不改变DB已发布提醒制度。

无云时显式disabled：CP_STORAGE_DRIVER、CP_DOWNLOAD_PROVIDERS、CP_AGENT_FILE_PROVIDERS、CP_AGENT_DRAFT_DRIVER、CP_MULTIPART_CLEANUP_PROVIDERS、CP_ORIGINAL_CLEANUP_PROVIDERS。入站文件明确空数组，不用env覆盖CP_TELEGRAM_INGRESS或其_FILE。停用upload、verify／promote／replica／restore各车道、file-text、original-observation／cleanup、multipart-cleanup、project-template、TG各sender及agent相关单元，不安装active模型profile。缺配置返回实际STORAGE_NOT_CONFIGURED／RUNTIME_UNAVAILABLE等边界，不填假成功。

## TLS／站点与受控激活

证书／私钥使用固定root路径，私钥无group／other权限、所有祖先无symlink；证书当前有效且IP SAN含准确192.168.196.204。预检校验notBefore／notAfter、checkend及checkip／checkhost；**本机预检不证明客户端信任CA**。客户端导入已核对CA，或明确使用cacert验证，禁止-k／insecure；Secure cookie不降级。

安装与包摘要一致的四个systemd单元，Web由Nginx提供；只新增本应用专属站点，不改全局／其他站。以下仅待批准模板，真实release／configuration／hash取可信回执，不原样使用占位：

```text
python3 -B /usr/local/lib/copypaste-release/controller.py stage --archive /ABSOLUTE/PACKAGE.tar.gz --manifest-sha256 TRUSTED_FULL_SHA256
python3 -B /usr/local/lib/copypaste-release/controller.py status
python3 -B /usr/local/lib/copypaste-release/controller.py site --configuration EXACT_CONFIG_ID
python3 -B /usr/local/lib/copypaste-release/controller.py activate --release-id r-EXACT_ID --manifest-sha256 TRUSTED_FULL_SHA256 --configuration EXACT_CONFIG_ID --expected-current none --migrate
```

site只打印不安装／reload；root审阅后写专属conf，协调器核对精确原字节并执行nginx -t。仅选定IP18443及上游loopback18440，http_port:null无80／443监听；API与DB端口不公网开放，HTTPS只允许获准内网来源。已有版本用status准确current而非none，没有schema变化不加migrate。

保留pending／维护／事件链；迁移核对精确前缀与逐文件摘要，成功才切双指针、启动每个单元并逐项is-active及API ready。中断先status取准确operation，用原recover协议；previous只在旧schema完全一致时可用，不回滚DB、不删维护／事件解锁。工具不自动识别外部旧worker、不自动将start的单元enable开机；归属与开机策略由root明确确认。若首次失败没有旧版且需更换候选，169增加受控repair-forward，不修改原失败包／配置／事件。先用stage --operation-id在原关闭维护门下静态暂存新包，再用status精确失败目标四个pins选择新target；要求相同DB、当前schema精确匹配或明确追加升级，保留original old与最多16个superseded_targets不可变事件，停止旧／历次失败／新服务并集。中断仍可recover；不能借该入口接受已改历史或未知phase。实现见[受控前向修复](<../../app/deploy/release/controller.py#L598-L636>)，夹具尚未执行。

### root首次基础设施CLI（源码已写、执行pending）

下列模板只用于准备新的受管基础设施；先逐字审阅plan输出及其完整摘要，dry-run与plan同为无写入资格盘点。apply须带匹配摘要和confirm；不安装软件、不改系统PG／Nginx、不全局信任CA、不建应用用户／制度／应用单元、不启动应用。匹配pg_trgm必须已存在，否则前置拒绝，不自动安装。

```text
python3 -I -B /TRUSTED/ABSOLUTE/local_server.py plan
python3 -I -B /TRUSTED/ABSOLUTE/local_server.py dry-run
python3 -I -B /TRUSTED/ABSOLUTE/local_server.py apply --plan-sha256 EXACT_REVIEWED_PLAN_SHA256 --confirm
```

root完整receipt保存在`/var/lib/copypaste-bootstrap-local169/receipt.json`，随机初始应用密码只在同目录`bootstrap-password`私有文件，公共CA为`/etc/ssl/copypaste/ca.pem`。输出只给非秘密路径／摘要，不能打印或提交私密文件正文。不完整操作保留owned receipt并停止，工具没有reset／adopt／密码轮换／递归删除后门。

### 受控更换失败候选（源码已写、执行pending）

```text
python3 -B /usr/local/lib/copypaste-release/controller.py stage --archive /ABSOLUTE/REPAIRED_PACKAGE.tar.gz --manifest-sha256 TRUSTED_REPAIRED_SHA256 --operation-id EXACT_PENDING_OPERATION
python3 -B /usr/local/lib/copypaste-release/controller.py repair-forward --operation-id EXACT_PENDING_OPERATION --expected-target-release-id r-FAILED_ID --expected-target-manifest-sha256 FAILED_MANIFEST_SHA256 --expected-target-configuration-id FAILED_CONFIG_ID --expected-target-configuration-sha256 FAILED_CONFIG_SHA256 --release-id r-REPAIRED_ID --manifest-sha256 TRUSTED_REPAIRED_SHA256 --configuration NEW_CONFIG_ID
```

新schema确为当前精确前缀后的追加升级时才增加migrate；新配置必须新ID，不能编辑旧失败配置来匹配。以上不代表自动批准修复或绕过维护门。

## 初始管理员与私密交付

已有bootstrap入口仅在组织不存在时经事务／advisory lock建system_admin；密码从root私有文件经stdin，不argv／echo／日志公开，不运行生产dev-seed或admin/admin。system_admin只授配置能力，**不自动授业务全权**；本人登录完成MFA并独立保管恢复码后，再明确授必要业务角色。

公开交付只记录地址、准确源／包／配置非秘密摘要、schema、启用单元及真实就绪。登录、密码、DSN、私钥、恢复码走批准私密渠道。当前测试／迁移／登录／应用启动均pending，不在手册制造凭据或结果。

## 后续cloud／模型接入

真实OSS／R2有独立用途身份、桶／CORS、扫描及复制配置后，按[首次存储安装](<05-initial-storage-and-agent-install.md>)初始化元数据，不自动建桶／IAM，不把API身份给cleanup／模型。模板worker另用PROJECT_TEMPLATE_DRAFT_WRITER且driver与主端一致，仍须普通verify／scan／promotion／Commit，不直接标clean。

模型先在systemd>=255目标完成隔离，再由真实公司策略／评测／签批形成[独立published候选](<../development/169-skill-release-design.md>)及准确安装配置，最后读取四端真实运行／发布台账。源码八包draft不改，本机249或缺真实事实继续停用。

[总发布手册](<03-native-release-runbook.md>) · [169设计](<../development/169-batch-functional-closure.md>) · [23包仍开放](<../delivery/05-functional-closure-169.md>)
