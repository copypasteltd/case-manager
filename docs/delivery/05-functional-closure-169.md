# 当前23项未完成工作包（增量169，partial）

## 当前交付：Local-server内网HTTP已部署，正式验收仍partial

入口：[http://192.168.196.204:18480](<http://192.168.196.204:18480>)。当前release为r-f1bca0c9715d9930cd4953d6（schema137／806文件），配置local-server-169；操作817256b1e3844fc89e5d229e63d3201a已committed，无pending／维护gate。独立DB和api／notification／subscription／report-export共五个服务active且enabled；Web／API／内部ready为200，公网health为404。部署前68个运行服务全部保留，之后为73个；服务器外客户端Node读取HTTP200并确认实际HTML。实际来源见[HTTP部署回执](<../quality/evidence/batch-round-169/169-http-deployment.json>)及[HTTP验证回执](<../quality/evidence/batch-round-169/169-http-verification.json>)。

PG18.6位于loopback18432，ssl-off／SCRAM，普通runtime与migrator独立且无高权；137项迁移name／hash全部吻合，pg_trgm可用。管理员已创建并验证密码，下一步为**mfa_enroll，尚未完成MFA绑定**；密码未打印、不使用dev-seed，仅保留root私有密码文件供批准渠道读取。

repair9先封存2878源码，发布88通过／4原生Linux跳过、bootstrap38通过及platform检查通过；repair8包的三个Go程序／Web／runtime构建通过，包输入未漂移。首次bootstrap在只创建五个OS用户、尚未建DB时因误载PG lib14失败；之后新增独立lib18工具副本与owned psql launcher，保留原二进制／权限并按准确阶段人工续接，不冒称首次apply一遍成功。

遵照用户要求，**零TLS／CA／HTTPS，未修改任何既有路径权限**；根0777与旧PG工具0700保持，旧PG14、80／443和无关服务保留。HTTP仅限批准内网、没有传输加密；CF由用户后配，须明确调整public origin和allowed origins，不能盲信代理头。23正式包仍open、八源码Skill仍draft、broker249不启用、cloud／TG／model未配置仍停用、Android延期；不声称Git commit／push或完整业务验收已完成。见[使用及续接边界](<../operations/08-http-local-server.md>)。

### 以下为部署前各批次／旧HTTPS设计的历史记录（当前状态以上述回执为准）


> **补充C169-07本机验证通过：** repair6准确批准session衔接及受影响旧链六顶层／30结果通过，隔离PG已关闭；包含修复的新包`r-e83b85516908089bd0c654a9`构建验包通过。原repair5输入和结果保持历史口径；见[补充说明](<../development/169-project-plan-followup.md>)。不因此关闭任何正式工作包，目标部署仍未执行。

本轮先盘点全部有效编号、源代码缺口、既有修复与未定业务范围；确认代码及所有消费端／夹具／工具完成并封存后，才统一检查。**六类确认源码和所列本机验证已完成；最终服务器包构建／独立检查通过，目标部署仍因本机OS ACL暂停。所有23项正式工作包保持open（14P0／9P1），五项excluded不变。**

| 编号 | 工作包 | 本轮代码／部署归属 | current_remaining／尚待完成与验收 |
| --- | --- | --- | --- |
| [GAP-01](<../development/169-audit/GAP-01.md>) | 项目完整管理 | C169-01／02 | 有界TXT／Markdown初始化及权限／退出／MFA重试／不可变历史的本机单元和HTTP／PG已验证；公司真实模板、角色、结项制度、真实云及完整项目旅程仍待验收。 |
| [GAP-02](<../development/169-audit/GAP-02.md>) | 合同、采购、报销 | 无新增独立必修代码项 | 公司审批人、金额阈值、本人审批／撤回例外、合同签署及实际采购／报销样本和端到端业务验收仍开放。 |
| [GAP-03](<../development/169-audit/GAP-03.md>) | 费用、订阅与报表 | 无新增独立必修代码项 | 公司币种／汇率来源及日期、舍入、税费、摊销和完整实际财务旅程仍须采纳验收；当前服务器普通worker目标启动和读写尚待回执。 |
| [GAP-04](<../development/169-audit/GAP-04.md>) | 文件正文、预览与检索 | 无新增独立必修代码项 | Q-14格式／真实业务样本逐项验收、PDF／OCR准确性及目标原生引擎安装仍开放；复杂原件版式渲染和更广高级编辑未支持，未获得明确需求前不发明实现任务。 |
| [GAP-05](<../development/169-audit/GAP-05.md>) | 文件生命周期 | 无新增独立必修代码项 | 未知孤儿／外部派生的可信生成者、准确原生身份与存储域、完整覆盖清单及公司保留制度仍待明确；真实OSS／R2受控删除另属GAP-20验收。 |
| [GAP-06](<../development/169-audit/GAP-06.md>) | 账号生命周期 | 无新增独立必修代码项 | 公司开户／邀请可信交付、角色授予、MFA恢复及离职制度和实际管理员验收开放；新Local-server账户／凭据必须私有交付，不进入公开文档。 |
| [GAP-07](<../development/169-audit/GAP-07.md>) | 统一后台管理 | C169-03相关 | 实际组织管理员、审计／运行／TG／存储配置和完整治理验收仍开放；独立候选产物不是安装、运行或正式发布成功。 |
| [GAP-08](<../development/169-audit/GAP-08.md>) | 工作台与通知 | C169-06普通通知部署子集 | 真实群／个人收件人、跨渠道投递／未知状态对账和完整工作台业务验收仍开放；本机站内worker是否启用及运行需实际回执。 |
| [GAP-09](<../development/169-audit/GAP-09.md>) | 真实Codex秘书接入 | C169-03／04 | Codex供应商／模型／服务、精确已发布候选安装、目标原生运行及完整会话／工具执行验收仍开放。当前Ubuntu22/systemd249目标不满足broker门槛，不能启用模型执行。 |
| [GAP-10](<../development/169-audit/GAP-10.md>) | AI原生执行隔离 | C169-04 | 符合systemd>=255、cgroup-v2、可信root路径及精确Node／Codex／依赖pin的目标隔离、网络与资源限制仍待真实验收；当前systemd249主机不启用broker／agent worker。 |
| [GAP-11](<../development/169-audit/GAP-11.md>) | AI计划与授权 | C169-01普通授权消费 | 真实模型计划、人工批准、撤权／取消与原会话失效的端到端旅程待验收；公司L1／L2预授权范围仍按明确规则采纳。 |
| [GAP-12](<../development/169-audit/GAP-12.md>) | 秘书业务工具 | C169-01／03 | 真实Codex调用、公司业务样本与八项Skill逐项正式验收仍开放；超出现有受控参数协议的自由处理不默认支持。 |
| [GAP-13](<../development/169-audit/GAP-13.md>) | 八项Skill正式发布 | C169-03 | 八包源码仍draft；真实评测、签名／信任策略／公司批准、目标Linux／模型、准确安装与正式发布验收均开放。不得把本地替身签名／夹具或独立候选当真实发布。 |
| [GAP-15](<../development/169-audit/GAP-15.md>) | 股东TG入口 | 无新增独立必修代码项 | 真实群／Bot／绑定配置、入站／执行／结果披露及人工对账的实际验收仍开放。 |
| [GAP-16](<../development/169-audit/GAP-16.md>) | Android构建与发布 | C169-02共享源码；新包延期 | Android JS／新APK按用户加速指令延期，APK164仍固定业务163／schema129；正式签名／版本发布资料与产物验收开放。 |
| [GAP-18](<../development/169-audit/GAP-18.md>) | 四端业务覆盖 | C169-01／02／06 | 共同契约、Web552／移动554＋14、类型及Web／微信／抖音构建已通过；浏览器未启动、无交互媒体，完整真实四端旅程、平台准入及Android新包仍待验收。 |
| [GAP-19](<../development/169-audit/GAP-19.md>) | 微信／抖音平台接入与发布准备 | C169-02共享消费 | 微信／抖音AppID、私钥／Secret、受信域名／合法主体及审核材料和真实发布配置待提供；构建不代替平台准入。 |
| [GAP-20](<../development/169-audit/GAP-20.md>) | 实际OSS＋R2 | C169-01普通文件管线 | 真实OSS／R2账户、Bucket／CORS／原生版本与独立身份、扫描及复制／恢复／清理验收仍开放；Local-server无配置不启用cloud workers，模板文件不能伪报已生成。 |
| [GAP-23](<../development/169-audit/GAP-23.md>) | 服务监控与告警 | 无新增独立必修代码项 | 独立监控目标机、应用机、外部接收地址／通道及主机故障仍可送达的真实验收仍开放。 |
| [GAP-24](<../development/169-audit/GAP-24.md>) | 生产部署与发布工程 | C169-04／05／06 | 本机发布69通过／4项Linux跳过、首装24通过及最终137迁移／806文件包构建和验包已完成；目标部署因本机凭据目录权限拒绝暂停，实际数据库、CA、服务启动和HTTPS就绪未执行。 |
| [GAP-25](<../development/169-audit/GAP-25.md>) | 生产数据持久化 | C169-06 | Windows真实隔离PG18.6迁移和业务证据已取得；目标只有PG18.6工具，pg_trgm未确认，独立18432集群、TLS角色、137升级、业务读写和持久性待实际部署验证。旧PG14／PG100／原API不动。 |
| [GAP-26](<../development/169-audit/GAP-26.md>) | 依赖安全与产物 | C169-03／04／05／06 | repair5当前服务器包构建和独立验包通过，包含137迁移／806文件；Linux运行、正式签名、当前依赖风险签核及正式Android产物仍开放，旧审计不冒充本轮重跑。 |
| [GAP-28](<../development/169-audit/GAP-28.md>) | 当前范围完整验收 | C169-06 | 六类确认源码和所列本机检查完成，原始波次及失败保留；全部23正式包、适用30AC／72TC业务验收、真实制度／配置仍开放，部署权限阻断和交互媒体未完成。 |

## 已明确而不新增的任务

- 不重复报告168已修的完整来源指纹、小程序普通上传及原会话边界；旧证据保留原出处。
- 不把Office所有格式／原版式无损编辑变成承诺；Q-14仍按具体格式与真实样本冻结。
- 不增设自由外部键删除；外部派生／未知孤儿需可信生成者、精确存储身份及公司保留制度，缺事实继续阻止。
- 本轮无公司真实签批／模型结果／Bot／cloud配置时，不签署Skill正式发布或启用相关执行服务。

## 目标部署与旧产物

Local-server初始预检及原生Node22.23.4／Go1.27.3／PG18.6工具安装由主线报告；未启数据库／应用，pg_trgm扩展安装未确认，不改默认工具，准备不等于部署完成；后续调用在本机凭据暂存ACL被拒、未发远端，不记业务检查失败也不绕过。目标拟独立PG18集群18432＋API／Web／notification／subscription／report-export子集，使用客户端受信CA及IP SAN的HTTPS高端口；不占用原80／443，不变更旧PG14、开发PG100／原API或无关服务。broker保留systemd>=255，本机249不运行broker／模型执行。最终地址、schema、启用单元及实际ready／登录／读写／失败记录待回执。

九个既有冻结与APK164仍固定业务163／schema129；Android JS／新APK继续延期。当前137为正常追加迁移目标，旧1–136不改写。

[本轮审查索引](<../development/169-audit/README.md>) · [实现与使用边界](<../development/169-batch-functional-closure.md>) · [本机检查与部署阻断](<../quality/169-batch-functional-verification.md>)

最终当前包与数量以[169最终回执](<../quality/evidence/batch-round-169/169-final-verification.json>)为准：r-c2f2fccde9c6468ba419fe26／137迁移／806文件，未部署／未Linux执行。Web552、mobile554＋14、runtime77／packing8、HTTP85＋unit14 latest99通过，发布69pass／4Linux skips／bootstrap24／wave6／runner8；补充包装器／初次失败／无交互媒体边界见[验证记录](<../quality/169-batch-functional-verification.md>)。
