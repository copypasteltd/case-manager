# 183：组件计划、混合构建与来源验证

| 约束 | 整批验证入口 | 不可外推 |
| --- | --- | --- |
| 全旧包准入 | 独立pin／canonical shape／source digest／5个ownbinding key／whole manifest tree／outputs metadata／copy前后hash | 坏旧包不自动编译兜底；签名／安全保证未建立 |
| 逐叶计划 | Web1、backend3、shared2、mobile0、runtime dependency1、COMMON5；全32组合与closed plan digest | 不放宽现有scope／recipe／工具键，不宣完整通用DAG |
| 实际caller | plan零输出写／零编译／零copy／零clean；旧strict drift拒绝；matching实际fresh/reused＋command counts；失败无成功receipt | 保留partial staging不是rollback guarantee |
| 原生对照 | 新183fresh5→unchanged0；隔离固定Web候选matching1＋reuse4 vs同候选fresh5 exactarchive/manifest/output equality | 实验候选不是交付源码或线上性能 |
| 台账与交付 | oldhistory/current181 unchanged，exactsource seal／native tool/contracts／independentartifactinspect／source reconstruction identity | notdeployment、notfullCI、notbusiness/formalacceptance |

## 首轮与集中修复来源

initial3046源码摘要`42815b4a0b67ca8ec74be3e2e0fdc8876392cedfc0962bff4d83be15e062a767`，Windows26组530发现（526pass／4Linux-onlyskip），native114条通过。实际plan入口因npm user/global同空设备拒绝，尚未编译；不能从mocked纯用例通过推断真实npm配置可用。repair1引入封存零字节userconfig，与global空设备分离，六组受影响检查通过。

限定源码复核发现CLI参数等号／缩写形式可能漏早期bytecode保护；repair2使全部builderCLI在本地模块import前关闭pyc写，补AST用例。真实等号入口无-B已观察0bytecode／0输出目录、对182五组件全fresh；原生116条通过。调用wrapper缺导入先停止，检查确认依赖／隔离Git已完成后只续接未执行阶段；runner随后因-I本地模块路径拒绝、0编译。repair3仅补runner显式受控脚本路径与用例，封存3047源码摘要`34998a5e7b5b450acde73087f56a6b5fe95c4d018e87668113ae131f5e96e5eb`，runner定向7条通过。

最终原生117条0errors/failures/skips；Windowslatest26组533发现＝529pass／4skip，来自initial＋repair2六组＋repair3一组，不是全533新执行。所有失败与source ZIP／raw logs保持。

## 实际原生构建对照

| 构建 | 实际编译命令 | 结果 |
| --- | --- | --- |
| 准确183fresh基线 | 5 | 正式交付r-34016da32f7cb910afa7cac8，887files/schema137 |
| 未变matching | 0 | 与fresh基线同manifest／archive／components receipt |
| 隔离App.tsx注释候选matching | 1 Web＋4复用 | 与同候选fresh字节相等，不是正式交付 |
| 同候选fresh | 5 | 同manifest／archive／全部5组件输出 |

所有原生构建在uid1000新隔离目录完成，source精确pin、离线ignore-scripts依赖安装、锁文件不变；实验后恢复App.tsx，原源码仍匹配封存。COMMON、SCOPES、FLAGS、keyformat及旧strict准入／copy原前缀字节不改。实际只读计划仍读取工具／依赖／整旧包，非零I/O；失败可能留partial staging，不冒rollback。

候选命令wall之和mixed18.112s／fresh21.051s，Web自身mixed18.112s反而比fresh17.397s慢。单次命令wall不是总构建时间、CPU／p95或生产性能；明确收益为少4次编译和精确产物等价。

正式包独立原生验包通过、未部署。manifest `34016da32f7cb910afa7cac8b5b22903e4ca1c203de8683d6ad784f0e2e62add`／archive `ff58ed240ac98db791ddcad934e06052a0a7a01d8182f0b05c7b06a7d25cfe88`。重建Git身份`4d81a78ca5f4f615f21e410a6d597acb16bf30fd`非上游历史，上游base`f57f0d9f5d089be08c06b770254b63d86ff84002`分开记录。

[最终回执](<evidence/batch-round-183/183-final-verification.json>) · [首轮问题](<evidence/batch-round-183/183-initial-findings.json>) · [CLI复核](<evidence/batch-round-183/183-readonly-cli-review.json>) · [runner入口拒绝](<evidence/batch-round-183/183-repair2-native-entry-finding.json>) · [原生实际对照](<evidence/batch-round-183/183-native-component-experiment-repair3.json>) · [最终独立验包](<evidence/batch-round-183/183-independent-inspection-repair3.json>)。

原应用182验证与后端实测按准确未变来源保留，不重跑冒新执行；本批只改构建工具。当前181／schema137／obsOFF未变，无TLS／既有权限／PGpoolworker改变，无Docker／WSL／VM／emulator；AndroidJSAPK、真实公司／外部／平台签署仍开放。
