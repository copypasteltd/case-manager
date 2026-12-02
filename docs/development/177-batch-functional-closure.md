# 177：准确组件兼容打包与受控发布（已部署并独立核验）

[最终回执](<../quality/evidence/batch-round-177/177-final-verification.json>)固定当前目标：**r-cd0058a1f2acbd84cfb6e0ca / local-server-177 / 888文件 / schema137**；操作675f8701415e4cb292041e73a1adad55已committed，无pending/gate、双指针一致。入口：[内网HTTP](<http://192.168.196.204:18480>)。

## 完整批次与准确来源

按[177三任务声明](<177-batch-code-plan.json>)先完整盘点34OPT/23GAP与全部工具、调用方和用例，再封存initial/repair1–4各3006份源码、统一检查、集中修复和受影响复验。应用、四端、runtime/Skills、schema137不变，业务和性能证据准确复用[176结果](<../quality/evidence/batch-round-176/176-final-verification.json>)，不宣177重新执行业务旅程。

1. [兼容assembler](<../../app/scripts/compatible_release177.py>)核验准确176 build、五组件receipt、当前生产输入及每个output，选取172准确旧manifest的四unit字节。生成新manifest和compatibility元数据，不改176或172旧tar。五组件全部reused，compiler commands为空；包多1个兼容metadata而为888文件。
2. [零写plan/apply](<../../app/scripts/owned_deploy177.py>)在六个installed172工具先pin再import后，核对current/config/pointers、四unit loadedidentity、site/tool/mode、DB18身份与137项schema、archive和新config不存在性；plan不取锁或创建文件。apply重算同一planSHA、加原控制器锁后再核，exclusive新配置仅替换api.env的release/config两行，调用原stage→activate(migrate=False)，只重启四普通服务。
3. [独立只读观察器](<../../app/scripts/verify_owned_deploy177.py>)检查旧config7文件/owner/mode/xattr、四unit/site/installedtools、DBPID、75个原运行服务、Web/匿名API/ready/gzip/schema/roles及发布身份日志。不会写业务或修服务。

## 实际部署

- Manifest：cd0058a1f2acbd84cfb6e0ca03da98f88ec6e7b229299fbd452380e80e27a8aa；archive SHA：99af911b332791d5455353fbfbf441891cbe95ec28f561f5272d355fe19ce495。
- 配置SHA：bd4e8e94d5186625c73ec3d26478eb335cecf1abc30c27537773d3b58eeeb675；新config只有API两条发布identity变化，旧172配置原样保留。
- [准确零写计划](<../quality/evidence/batch-round-177/177-deployment-plan-repair2.json>)与[单次激活回执](<../quality/evidence/batch-round-177/177-activation-repair2.json>)分开；[独立验包](<../quality/evidence/batch-round-177/177-independent-inspection-repair2.json>)在non-root原生Linux执行，不是目标安装。
- 原75服务全部仍运行，DB PID899938不变；DB/API/notification/subscription/report-export均active/enabled。无DBrestart或migration，不替换四unit、site或installed172工具，不daemon-reload；root0777及既有模式/owner/xattr保持。
- Web/匿名API no-store、内部/health/ready、外部health404、3个静态资源原文与gzip SHA和解压、双低权限数据库角色/137项schema hash、PG18.6/80连接/128MB/三项durability on和结构化新发布身份日志均核对通过。

## 初失败与观察器修复

Windows fixture用write_text改变site换行，以及禁止所有os.open误拒只读tar读取；集中repair1修fixture后11条通过。native repair1在Ubuntu Python缺TestCase.enterContext导致12个组装用例准备失败，repair2用ExitStack/addCleanup后原生65条通过、0skip。各旧attempt和产物保留。

首次postverify拒绝来自额外要求旧site没有的immutable指令，静态原/gzip内容实际全吻合；repair3只修观察器，保max-age=31536000，单列immutable_directive_present=false。随后PG inet文本为127.0.0.1/32，repair4只规范精确loopback主机掩码，拒宽子网或其他地址。最终观察器10条定向通过、[目标只读核验](<../quality/evidence/batch-round-177/177-deployment-verification-repair4.json>)及[后续只读复观测](<../quality/evidence/batch-round-177/177-deployment-readonly-reobservation.json>)通过。

**产物来源repair2，当前工具/观察器来源repair4。** 观察器修复后不重组装、不重启、不重放激活；旧false回执不改。原生latest coverage为57条未受影响+10条fresh=67，不是67条整批重跑。旧产物所嵌修复前observer来源诚实保留，实际执行observer有独立SHA和封存。

## 尚未完成

32partial/2pending（OPT13无调参收益证据、OPT28未知CF域名）；23formalopen/8Skillsdraft。未来173的DB依赖unit和tools未安装，本轮采用明确legacy兼容策略。noTLS/HTTPS/CA、noexistingmodechange、noDocker/WSL/VM/emulator，PG/pool/worker参数不提高。Android新JS/APK、慢速HTTP中途撤销/跨DB碰撞ID及真实公司/云/模型/TG/平台正式验收保持开放。浏览器守护进程启动在受控session创建前失败，[无新截图](<../quality/evidence/batch-round-177/177-browser-unavailable.json>)，不宣visual/business acceptance。
