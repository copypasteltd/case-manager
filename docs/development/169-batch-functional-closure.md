# 增量169：全编号盘点、受控生产者与Local-server部署（partial：内网HTTP已部署，正式验收开放）

## 当前交付：Local-server内网HTTP已部署，正式验收仍partial

入口：[http://192.168.196.204:18480](<http://192.168.196.204:18480>)。当前release为r-f1bca0c9715d9930cd4953d6（schema137／806文件），配置local-server-169；操作817256b1e3844fc89e5d229e63d3201a已committed，无pending／维护gate。独立DB和api／notification／subscription／report-export共五个服务active且enabled；Web／API／内部ready为200，公网health为404。部署前68个运行服务全部保留，之后为73个；服务器外客户端Node读取HTTP200并确认实际HTML。实际来源见[HTTP部署回执](<../quality/evidence/batch-round-169/169-http-deployment.json>)及[HTTP验证回执](<../quality/evidence/batch-round-169/169-http-verification.json>)。

PG18.6位于loopback18432，ssl-off／SCRAM，普通runtime与migrator独立且无高权；137项迁移name／hash全部吻合，pg_trgm可用。管理员已创建并验证密码，下一步为**mfa_enroll，尚未完成MFA绑定**；密码未打印、不使用dev-seed，仅保留root私有密码文件供批准渠道读取。

repair9先封存2878源码，发布88通过／4原生Linux跳过、bootstrap38通过及platform检查通过；repair8包的三个Go程序／Web／runtime构建通过，包输入未漂移。首次bootstrap在只创建五个OS用户、尚未建DB时因误载PG lib14失败；之后新增独立lib18工具副本与owned psql launcher，保留原二进制／权限并按准确阶段人工续接，不冒称首次apply一遍成功。

遵照用户要求，**零TLS／CA／HTTPS，未修改任何既有路径权限**；根0777与旧PG工具0700保持，旧PG14、80／443和无关服务保留。HTTP仅限批准内网、没有传输加密；CF由用户后配，须明确调整public origin和allowed origins，不能盲信代理头。23正式包仍open、八源码Skill仍draft、broker249不启用、cloud／TG／model未配置仍停用、Android延期；不声称Git commit／push或完整业务验收已完成。见[使用及续接边界](<../operations/08-http-local-server.md>)。

### 以下为部署前各批次／旧HTTPS设计的历史记录（当前状态以上述回执为准）


**六类确认代码／消费者／夹具／工具已补齐并完成所列本机验证；不是全部开发、业务或生产验收完成。** 全部23项正式包保持开放；五项移出范围不变。本文不把源码存在、预检信息或旧执行证据称为169实际成功。

## 补充C169-07（原验证之后，已完成本机验证）

补审确认AI项目计划首次提交含literal files时，执行Actor不能冒充原人类会话。已增加仅进程内的准确批准事件／原session解析，初始化attempt与外层Agent审计／权限分开，保留后续run、人工计划提交、旧无files和已提交回执行为。repair6封存2876份源码后六顶层／30结果通过；当前包`r-e83b85516908089bd0c654a9`（schema137／806文件）构建及独立验包通过。原repair5结果和旧包作为历史保留；补充产物及无凭据交接见[补充处置](<169-project-plan-followup.md>)，仍未部署。

## 1. 顺序与来源

[23份盘点](<169-audit/README.md>)分别列出implementation_locations与current_remaining。文件领域直接重读普通协议与支持边界；其他既有链明确复用[168审查](<168-audit/>)与[168修复记录](<168-batch-functional-closure.md>)，结合本轮项目／运行器／部署负责人确认的增量差异。完整计划由主线维护，代码任务C169-01至06按下表交付；先封存2873份原始源码，再统一检查和集中修复，initial／repair1–5及所有原始失败保留。

[批次约定](<00-batch-development-policy.md#L5-L11>)要求：先完成全部确认代码→封存原始源码→统一收齐结果→集中修复及新封存→只重跑受影响消费者。原计划、首个失败和所有后续实际回执不得倒写。

## 2. 本轮确认任务

| 编号 | 确认差异与完整消费链 | 当前状态 |
| --- | --- | --- |
| C169-01 | 项目模板新增有界字面TXT／Markdown文件，迁移137、不可变项目初始化依据／逐项状态／历史／重试，复用普通upload→verify→scan→promotion→Commit并原子关联正式首版本；独立原生worker／发布接线 | 源码及接线已补齐，单元／真实隔离HTTP-PG通过；真实cloud／公司模板未验收 |
| C169-02 | 共同契约及Web／微信／抖音／Android共享status／retry／history，完整当前权限、expected_version／basis_hash、明确人工重试和准确回执 | Web552／移动554＋14、类型／三客户端构建通过；无交互页面／新APK验收 |
| C169-03 | 独立Skill describe／promote／inspect与签批信任协议；只读新目录逐级生成可执行published候选；native runtime构建器显式消费；仓库draft不改 | 运行器77／packing8通过，最终包已消费；无真实签批／模型／published候选 |
| C169-04 | root发布helper解释协调器受管active指针，核对current／pending、release／configuration及摘要后用真实路径启动broker；第五安装工具完整随包 | 发布69通过／4原生Linux跳过；Go trusted及systemd>=255保持，目标未执行 |
| C169-05 | 显式私有IPv4／DNS、listen_address／HTTPS与loopback API／可选HTTP端口、准确Nginx site／maintenance输出和ready端口兼容 | 便携发布夹具通过；HTTPS／CA／目标启动未执行 |
| C169-06 | 全23记录、指南／漂移、root首次基础设施工具／24组夹具（独立PG18／TLS／角色／私有配置，仅启DB不启app）、统一工具、源码封存、批次检查及Local-server限定部署／回执 | 代码／本机夹具及包已验证；目标ACL阻断，未初始化DB／CA或启动应用 |
| C169-07 | 秘书带文件模板项目创建：精确approved回执／原人类session只供初始化，外层AI业务权限和审计保持；后续run、人工提交、旧无files兼容及撤权回归 | repair6六顶层／30结果通过；新包构建验包和交接检查通过，真实模型／云／部署仍开放 |

实现／目标安装详细操作：[内网IP HTTPS与首次部署](<../operations/06-private-https-local-server.md>)；原生bootstrap便携24项通过，真实目标apply仍未执行，默认拒绝未知既有目的地。

### 项目模板文件

模板正文是管理员审核的字面UTF-8，不做变量插值、模型调用、外部URL获取或Office二进制生成。每模板最多20份，单份1至48KiB，完整模板Schema按服务端Go转义JSON计≤256KiB；仅TXT／Markdown且扩展名与媒体类型相符；目录只可选择根、标准目录或该模板声明的一级目录。旧模板省略files继续保持旧快照／摘要，不回填历史项目。当前边界见[结构校验](<../../app/backend/internal/project/template_files_schema.go#L11-L47>)。

接口固定为GET /v1/projects/{id}/initialization、GET /v1/projects/{id}/initialization/history及POST /v1/projects/{id}/initialization/retry（expected_version、basis_hash、reason）。只有已完成准确普通文件提交的项可显示正式版本；扫描失败、原授权／目标／模板依据变化、缺配置和响应不确定都保留实际状态，不自动接管或无条件重试。最终路由、worker与四端实际行为以完成源码和检查回执为准。

### Skill候选与运行治理分开

缺的是受控独立可交付候选生产者，不是准确安装后的DB台账需要循环绕过。晋级输入须绑定源／输出摘要、SDK／配置／工具、评测集与结果、隔离／模型契约和公司批准；Ed25519信任策略与组织／经办人由外部真实签批控制。逐级draft→tested→pilot→published输出到新的只读目录；构建器只接收显式published候选。

准确晋级CLI／签批格式见[169 Skill设计](<169-skill-release-design.md>)。不手改仓库八包draft、不自动生成真实签名或模型结果、不新增draft／pilot执行后门。现有四端AgentRuntime台账继续治理准确安装后的配置／真实成功运行及外部评测，不新增Web／移动协议或数据库迁移。真实前置资料缺失时保持拒绝／待配置。

### broker与受控发布

旧unit的active路径含symlink，与[Go trusted逐祖先拒绝规则](<../../app/backend/internal/nativeruntime/linux_host.go#L32-L49>)冲突；修法在发布边界只解释root拥有的协调器受管指针并传入准确真实路径，不把Go规则改成允许任意symlink。[第五工具](<../../app/deploy/release/broker_service.py>)与安装版消费端、包清单和说明一起更新，不能按旧四文件清单安装。另新增准确pending下的静态stage及受控repair-forward，绑定失败target四个pins、新候选与同一数据库，保留原old及最多16份superseded_targets／事件，不手删维护或改历史；本机发布夹具已执行，原生Linux四项symlink明确skip；不代表目标已运行。

[原生门槛](<../../app/backend/internal/nativeruntime/linux_server.go#L37-L94>)仍需systemd>=255、cgroup控制器及准确可执行文件／依赖pin；Ubuntu22上的systemd249不满足，不能启用broker／agent worker。

## 3. Local-server部署边界（待实际执行）

主线最初SSH预检报告Ubuntu22、systemd249、Node20、PG14；随后已原生安装Node22.23.4／Go1.27.3／PG18.6，不改系统默认工具，数据库／应用尚未启动；本文作者未联网。独立DB18拟18432。最初Node20不能冒充仓库Node22.15至22.x构建基线；现存PG14不能执行[历史0035的UNIQUE NULLS NOT DISTINCT](<../../app/backend/migrations/0035_purchase_fulfillment.sql#L82>)，所以另准备独立PG18，不改旧迁移、不升级或接管既有PG14。

root首装[bootstrap工具](<../../app/deploy/bootstrap/local_server.py>)与[24组便携夹具](<../../app/deploy/bootstrap/test_local_server.py>)本机通过，未在目标apply；plan／dry-run后apply须带准确计划摘要和confirm，只启独立DB、不启应用，普通runtime DB凭据与迁移登录分离，各服务OS用户独立。PG18.6的pg_trgm尚未确认安装，后续扩展安装在本机凭据暂存ACL被拒、未发送远程；该部署前置阻断不记业务测试失败、不绕过。

拟启用的独立受管子集为API／Web／普通notification／subscription／report-export；模型、TG、cloud及相关worker在没有真实配置时不启用，模板文件也不能伪报已生成。拟私网入口为IP-SAN HTTPS的192.168.196.204:18443，loopback API18440，http_port:null；最终地址、证书／CA安装与实际单元由主线回执确认，不提前写上线。

必须保持客户端受信CA与IP SAN／SNI校验、verify-full数据库TLS、独立普通运行／迁移登录与私有凭据、精确包／配置指纹、只管理归属明确的单元及端口；不使用HTTP生产旁路、TLS跳验、共享管理员密码、Docker／WSL／虚拟化。现有80／443、PG14、开发PG100／原API、无关进程与用户页面保持不动。

## 4. 明确不扩展的文件范围

[FILE矩阵](<../requirements/06-files-and-search.md#L42-L50>)及[Q-14](<../governance/02-decisions-and-open-questions.md#L25-L28>)不承诺任意Office高级编辑／无损原版式。已有真实有界Office创建与准确unit修改、文本提取／比较／搜索、秘书相同适配器保留；安全页图预览只有明确需求后另定，不为全覆盖发明。

[旧外部派生结构](<../../app/backend/migrations/0004_storage.sql#L91-L97>)只有output_key，不能据此猜provider／bucket／原生version取得删除权。普通回收／恢复、已知原件／上传清理、准确终态坐标观察及DB文字独立清理保留；未知孤儿／外部派生需真实生产者、身份和保留制度。见[GAP-04](<169-audit/GAP-04.md>)、[GAP-05](<169-audit/GAP-05.md>)。

## 5. 当前结果与历史保留

[169验证记录](<../quality/169-batch-functional-verification.md>)为partial：Web552／mobile554＋14／runtime77／packing8通过，类型及Web／微信／抖音构建通过；HTTP85＋unit14逐例latest99通过，发布69pass／4Linux skip、bootstrap24／wave6／runner8。最终806文件／schema137包构建及独立验包通过；目标未部署，无本轮截图／录屏／GIF。既有[168检查／媒体](<../quality/168-batch-functional-verification.md>)和九个冻结／APK164保持原出处，不重标为169；APK164固定业务163／schema129，新Android JS／APK延期。137只作正常追加迁移目标，旧1–136保持不动。

[23项正式余项](<../delivery/05-functional-closure-169.md>)、八项源码draft、公司制度／真实云／Codex／TG／平台／正式签名与完整业务验收继续开放。五项移出不变；权限、审计、原生执行隔离、技术资源限制、普通PG升级与OSS＋R2普通恢复继续保留。

## 6. 最终交付与追加采集披露

[最终公开回执](<../quality/evidence/batch-round-169/169-final-verification.json>)固定repair5包：r-c2f2fccde9c6468ba419fe26，manifest c2f2fccde9c6468ba419fe260dba26bbc608fa76377fc65b0f4acc79c16caeb5，archive SHA256 49ca3ab62aa9fce72255026dbccd9ec214e840c7142868c8d084c35d69a9c7c1，70,899,573字节；deployed=false／linux_executed=false。阶段汇总保留旧r-c9d78...包，因Skill引用文档后改已过期。三处Skill版本漂移修正与旧段澄清改变包hash，八源码manifest仍draft；repair5运行器重新验证。

管理目录.ops/windows_native_integration.py是首封存Linux-only／Go路径启动失败后的显式补充采集包装器，不在初批2873源码内；业务／fixtures分别绑定repair1／2／3封存。包装器初次PGDATABASE错误未跑业务且自清理，原失败保留。初native-unit记录tests_executed标志过早、steps为空，实际未跑Go；repair1改为Popen成功后标记，不改旧记录。完整批次失败与受影响复测见[验证说明](<../quality/169-batch-functional-verification.md>)。

浏览器daemon因JobObject启动失败，未开tab、无媒体；实际组件合成SSR仅本地渲染，不是交互业务证据。临时server／隔离PG已停。fresh bootstrap必须先成功取得prepared回执，再创建任何/var/lib/copypaste-release目录，即使空目录也不可提前mkdir。
