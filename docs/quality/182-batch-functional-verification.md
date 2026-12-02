# 182：有界读状态与导出说明验证

本轮必须先全部application/consumer/fixture/tool齐再seal→统一客户端/工具/type/build→收齐失败集中修复→仅受影响复验。

| 范围 | 所需证据 | 不可外推 |
| --- | --- | --- |
| 共享展示 | 7既有中文label不改，description/tone闭集，unknown不泄露输入，frozenprojection无capability | 不新授下载/取消，不把succeeded写businessaccepted |
| Web读状态 | initial/paging/recheck/readyevidence及status/alert，fetching/error时旧资料/数量/link继续隐藏 | 不造Webexpired/新权限状态，不改mutation/分页authority |
| 移动/RN | Busy可指定label/Noticealert，H5/mini/RN真实属性投影，RN合法role/live承接，reportpath/parent/revision变更立即隐藏旧值和分页门 | 不是真机TalkBack/小程序读屏或AndroidJS/APK验收 |
| 构建与来源 | fullWeb/mobile既有测试+新nativeadapter/type/WebWeChatDouyinbuild，区分旧backend/runtime证据与当前 | 不因源码通过自动部署或正式签署 |

## 准确执行来源

- initial源码3039份，摘要`63f318a27c55bdfad74298fbe1725628d2f59c31e996e93f049a05621cba3c9d`；全客户端批次先执行，收齐类型／Web构建失败与微信startup阶段中止。已完成测试不是失败：Web773，移动244+314=558，优化92，导航30，native适配8，home53，初始化14均0fail/skip。
- 中央repair1仅两个文件：测试导出DTO补attempt/as_of；共享helper把Object.hasOwn换为既有ES2020支持的hasOwnProperty.call，保留typeof/ownkey与冻结安全fallback。修复后源码仍3039，摘要`5f8a9d292524d09f20b16f82d9430b13412f68c459b319ed320944d7286443cb`。
- repair1封存未完成时一次复验前置拒绝，未运行测试；不重复启动封存。限时typecheck和微信构建超时记录保留。独立typecheck以相同repair1源码通过（104s），Web773（54s）、mobile558（35s）、Web构建（29s）通过。未受影响的优化／导航／native适配／home／初始化与21组工具保留原始执行，不伪装全量重跑。
- 原生Python42条全部通过，验证当前state/wave/完整客户端清单，0errors/failures/skips。与Windows21工具组（release4项Linux-only skip）分开记，不能改写成182原生业务全量回归。
- initial与repair1实际Web组件在本机合成HTTP接口下完成ready/recheck/error/empty；current旧行／标题／计数／操作在fetching/error时隐藏，空页播报0；不连接生产、没有创建／取消／下载业务写命令。BrowserSkill自启动JobObject拒绝后，按支持路径开启受管理foregrounddaemon，核验后关闭owned会话和服务，不换浏览器后端绕过。

## 构建与平台限制

Web生产构建通过。Windows微信／抖音600秒超时结果保留，相同repair1封存源码在新隔离原生Linux目录使用锁定Node22.23.4／npm依赖构建微信80文件（20.902秒）、抖音77文件（18.544秒）通过；仅loopback-local profile，不是平台审核或发布。依赖先offline因缺缓存拒绝，随后按锁文件、ignore-scripts安装成功，锁文件SHA不变。Android新JS／APK与真机TalkBack、小程序读屏／平台审核保持开放。

准确五组件fresh服务包`r-eb69ecaec1d10b951a50dbc0`／887文件／schema137，manifest `eb69ecaec1d10b951a50dbc0b9b114d203cea0ffbaf5357883d2f1ef5f5ccde3`，archive `1b1b33cce656cbd29769bdda73a5d9e51edb0240e0a7abe0f89c080493f7ccf3`。在uid1000原生Linux独立验包通过，未部署。Windows首Go构建中止、原生首次输出目录拒绝、首次原生包输入含SWC缓存均保留；最终包在新输出目录生成，所有应用输入均匹配repair1封存，仅追加核对的CI workflow。隔离重建Git commit `9b8d5fa990b73f170b0f9d42ea4d75d76b8aa3b3`不是上游Git历史；实际上游base仍`6da7d2dfd23661ba31635882862a927f180bcf9f`，不混淆。

[最终回执](<evidence/batch-round-182/182-final-verification.json>) · [准确包输入准入](<evidence/batch-round-182/182-package-source-admission.json>) · [小程序原生构建](<evidence/batch-round-182/182-native-client-builds-repair1.json>) · [最终独立验包](<evidence/batch-round-182/182-independent-inspection-repair1-clean.json>)。

[首轮结果](<evidence/batch-round-182/clients-initial-interrupted.json>) · [首轮问题](<evidence/batch-round-182/182-initial-findings.json>) · [attempt来源](<evidence/batch-round-182/182-attempt-lineage.json>) · [原生工具](<evidence/batch-round-182/native-toolcontracts-repair1.json>) · [repair1界面核验](<evidence/batch-round-182/182-browser-repair1-verification.json>) · [当前181部署回执](<evidence/batch-round-181/181-final-verification.json>)。

当前181release/config/观察off保持；noTLS/permissions/PGpoolworker/noDockerWSLVMemulator。
