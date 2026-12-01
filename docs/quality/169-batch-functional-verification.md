# 增量169统一验证与部署边界（partial）

## 当前交付：Local-server内网HTTP已部署，正式验收仍partial

入口：[http://192.168.196.204:18480](<http://192.168.196.204:18480>)。当前release为r-f1bca0c9715d9930cd4953d6（schema137／806文件），配置local-server-169；操作817256b1e3844fc89e5d229e63d3201a已committed，无pending／维护gate。独立DB和api／notification／subscription／report-export共五个服务active且enabled；Web／API／内部ready为200，公网health为404。部署前68个运行服务全部保留，之后为73个；服务器外客户端Node读取HTTP200并确认实际HTML。实际来源见[HTTP部署回执](<../quality/evidence/batch-round-169/169-http-deployment.json>)及[HTTP验证回执](<../quality/evidence/batch-round-169/169-http-verification.json>)。

PG18.6位于loopback18432，ssl-off／SCRAM，普通runtime与migrator独立且无高权；137项迁移name／hash全部吻合，pg_trgm可用。管理员已创建并验证密码，下一步为**mfa_enroll，尚未完成MFA绑定**；密码未打印、不使用dev-seed，仅保留root私有密码文件供批准渠道读取。

repair9先封存2878源码，发布88通过／4原生Linux跳过、bootstrap38通过及platform检查通过；repair8包的三个Go程序／Web／runtime构建通过，包输入未漂移。首次bootstrap在只创建五个OS用户、尚未建DB时因误载PG lib14失败；之后新增独立lib18工具副本与owned psql launcher，保留原二进制／权限并按准确阶段人工续接，不冒称首次apply一遍成功。

遵照用户要求，**零TLS／CA／HTTPS，未修改任何既有路径权限**；根0777与旧PG工具0700保持，旧PG14、80／443和无关服务保留。HTTP仅限批准内网、没有传输加密；CF由用户后配，须明确调整public origin和allowed origins，不能盲信代理头。23正式包仍open、八源码Skill仍draft、broker249不启用、cloud／TG／model未配置仍停用、Android延期；不声称Git commit／push或完整业务验收已完成。见[使用及续接边界](<../operations/08-http-local-server.md>)。

### 以下为部署前各批次／旧HTTPS设计的历史记录（当前状态以上述回执为准）


**补充C169-07已验证：** repair6封存2876源码后，准确批准session衔接、跨device后续run、撤权拒绝、人工提交及旧无files等六顶层／30条结果通过，隔离PG18.6已关闭。补充包`r-e83b85516908089bd0c654a9`（schema137／806文件）构建和独立验包通过，新的无凭据交接5项检查通过；[补充回执](<evidence/batch-round-169/169-followup-repair6-verification.json>)、[交接回执](<evidence/batch-round-169/169-handoff-repair6.json>)及[原批准会话说明](<../development/169-project-plan-followup.md>)为准。下文repair5统计和包保留原输入口径；30与原99有重复组，不直接相加。未受影响的客户端／运行器等原结果准确复用。目标部署仍未执行。

**当前确认的六类代码／消费者／夹具／工具已补齐并完成所列本机验证；这不是全部开发或正式验收完成。** 2873份源码按initial、repair1至repair5分别封存，首次失败与每次受影响复测原件保留。全部23项正式工作包仍open（14P0／9P1），五项excluded不变。

最终数量、逐阶段来源与当前服务器包以[最终公开回执](<evidence/batch-round-169/169-final-verification.json>)为准；[阶段汇总](<evidence/batch-round-169/verification-summary.json>)保留当时旧计数／旧包，不覆盖或冒充最终回执。本文依据主线实际执行回执更新，文档作者没有另跑测试／构建／部署。

## 实际本机结果与准确覆盖

| 检查 | 实际结果 | 限制／来源 |
| --- | --- | --- |
| 原始代码波次 | initial＋repair1至repair5，每批2873份源码 | [首次封存](<evidence/batch-round-169/freeze-code-initial.json>)、[repair5封存](<evidence/batch-round-169/freeze-code-repair5.json>)；原始ZIP／失败／回执均保留，不追补改写首批 |
| Web | 552通过 | [repair1客户端回执](<evidence/batch-round-169/clients-repair1.json>)；含初始化共同契约及实际组件SSR断言，不等于交互页面验收 |
| 共享移动 | 默认554（240＋314）通过，新增初始化14通过，共568 | [initial客户端回执](<evidence/batch-round-169/clients-initial.json>)；不推断新Android APK或小程序平台准入 |
| 类型及客户端构建 | 全workspaces类型、Web／微信／抖音构建通过 | 初次Web／类型失败在repair1仅复测受影响步骤；未变输入沿首次实际结果复用 |
| 运行器／Skill打包 | repair5运行器77通过，Python Skill packing8通过 | [repair5回执](<evidence/batch-round-169/runtime-repair5.json>)；合成签名／外部证据夹具，不是实际模型或公司批准 |
| Go新增单元 | 3个顶层／14条结果通过 | [unit repair1](<evidence/batch-round-169/native-unit-repair1.json>)；该14已包含在下述合并99，不能重复相加 |
| Windows真实原生PG18.6 HTTP及单元 | 逐例latest合并99条全通过：HTTP85（10顶层）＋unit14（3顶层），共13顶层 | [HTTP首批](<evidence/batch-round-169/native-windows-repair1-fixture2.json>)、[repair2](<evidence/batch-round-169/native-windows-repair2.json>)、[repair3](<evidence/batch-round-169/native-windows-repair3.json>)；真实隔离PG／HTTP，云／扫描传输为受控夹具，不是Linux或真实云验收 |
| 发布工具 | 73项中69通过、4项原生Linux symlink用例在Windows明确skip | [release repair1](<evidence/batch-round-169/release-repair1.json>)；不写73全部执行通过，不证明Linux启动 |
| root基础设施夹具 | 24通过 | 同一[release repair1](<evidence/batch-round-169/release-repair1.json>)；受控effects／私有临时目录，不在Local-server实际apply |
| 批次门禁／采集调度器 | wave6通过，runner最终8通过 | [首次门禁](<evidence/batch-round-169/release-initial.json>)、[runner repair4](<evidence/batch-round-169/release-repair4.json>) |
| 最终服务器包 | repair5构建及独立bundle inspect通过：schema137／806文件 | release `r-c2f2fccde9c6468ba419fe26`，完整manifest `c2f2fccde9c6468ba419fe260dba26bbc608fa76377fc65b0f4acc79c16caeb5`；[最终回执](<evidence/batch-round-169/169-final-verification.json>)，deployed=false、linux_executed=false、八源码Skill仍draft |
| 浏览器／截图／录屏／GIF | 未完成；没有本轮交互媒体 | bsk Agent Window daemon受宿主JobObject限制启动失败，未开tab、未捕媒体；组件SSR合成渲染不是交互或实际业务证据 |
| Local-server应用／数据库部署 | 暂停，未启DB／apps | 凭据暂存目录的本机OS ACL拒绝，用户尚未确认修复／恢复；禁止绕过 |

## 先封存后检查、首次失败与集中修复

先完成确认代码／消费者／前置夹具／工具并封存，再收齐初批结果；每批集中修复后新封存，仅重跑实际受影响输入。initial与repair1至repair5原字节保留，不把后来的包装器或修复写回首个快照。

- 首次客户端类型／Web断言和Web构建失败保留，repair1只重跑相关三步骤；默认移动、新初始化移动、微信／抖音构建保留未受影响的原执行。旧UploadQueue／UploadControl两处小程序断言按168既定支持范围进行fixture-only精确修正，没有弱化生产权限。
- 首次Go采集没有运行到Go测试：[native-unit-initial](<evidence/batch-round-169/native-unit-initial.json>)的steps为空。其tests_executed=true是Popen启动失败前置标志过早；repair1改为进程真实启动后才标记，旧记录不改。不能把该true当已执行证明。
- Windows真实PG补充采集使用管理目录.ops/windows_native_integration.py；[最终包装器原字节副本](<evidence/batch-round-169/windows-native-wrapper-final.py>)仅保留最终版本，早期variant不冒称已保存。它是首封存运行器Linux-only／Go路径启动失败后的**显式追加采集包装器，不在initial的2873份源码内**。业务源码／fixtures按repair1／2／3封存绑定；不伪称首批已包含。
- 补充PG包装器初次PGDATABASE连接用法错误，未跑业务，隔离PG已停止；[该失败回执](<evidence/batch-round-169/native-windows-repair1.json>)保留。随后HTTP首次85结果为77pass／8fail，repair2受影响19结果为17pass／2fail，repair3仅scanner两结果通过。合并latest99全pass不是对全部85反复重跑或抹去旧fail。
- 当前模板字面内容经普通字节上传→完整摘要→扫描→promotion→准确first version；扫描disabled拒绝、logout停止原授权、最近MFA下新attempt／upload重试、不可变历史均有实际HTTP／PG通过记录；没有直接标clean、制造正式版本或放宽权限。
- 运行器final repair5包含本轮三处Skill文档版本漂移修正（file-update1.7.0、project-briefing1.2.0、oa-assist1.6.0）及旧段澄清。引用文档属于包摘要输入，所以八包hash变化，源码manifest仍draft；按repair5重跑77及packing8，不复用过期摘要声称当前。
- 首次服务器build网络proxy失败保留日志；cache重试曾构建并独立检查806文件／137迁移旧包`r-c9d78e97b9cf0093e34f099a`，但该包因之后Skill引用文档变动已过期，仅保留历史。最终当前交付身份为repair5包，不覆写旧包／旧receipt。

## 目标准备、部署阻断与正确顺序

Local-server最初预检Ubuntu22／systemd249／Node20／PG14；主线已原生安装Node22.23.4／Go1.27.3／PG18.6，不改系统默认工具。匹配pg_trgm尚未确认，独立DB18拟18432、API loopback18440、IP-SAN HTTPS18443；这些不是已上线地址／就绪证明。

部署因本机.ops/private凭据暂存ACL的OS拒绝暂停，扩展安装调用未发远端；用户未确认修复／恢复。不是业务测试失败，不通过换shell、复制凭据或其他路径绕过。目标未启DB／apps，旧PG14、80／443和无关服务不动。

**fresh首装必须先运行root bootstrap并获得prepared回执，之后才能创建任何发布协调器状态目录（包括空的/var/lib/copypaste-release）。** 不要先mkdir全部release目录，否则fresh bootstrap按保守规则拒绝；具体步骤见[ops06](<../operations/06-private-https-local-server.md>)。

broker最低systemd255不放宽；本机249只计划API及notification／subscription／report-export四个Go服务，Web由Nginx静态提供。无真实cloud／TG／model配置不启用相应服务；普通模板生成在缺配置时也不能伪报complete。

## 未执行／复用／正式验收

- 原生Linux symlink、目标HTTPS／CA信任／PG持久性／服务启动、真实OSS＋R2／Codex／TG／平台／正式Android均未执行，保留明确缺口；浏览器失败未改称SSR媒体通过。
- 全部自建隔离PG已停止，临时SSR服务已kill；浏览器daemon未启动，没有遗留本轮tab／browser／临时server。
- 九个冻结与APK164保持业务163／schema129，Android JS／新APK继续延期。121完整回归和旧证据按原出处复用，不称169重跑；开发PG100／原API及目标PG14不动。
- 全23正式工作包、八项源码draft、公司制度和真实样本／服务／平台／签名验收开放；保留五项excluded。没有Docker／WSL／虚拟机／模拟器，没有重新引入真机、网络性能／实网120GB、历史迁移／容灾或AI费用控制。

[169开发与使用](<../development/169-batch-functional-closure.md>) · [全23余项](<../delivery/05-functional-closure-169.md>) · [运维顺序与边界](<../operations/06-private-https-local-server.md>)
