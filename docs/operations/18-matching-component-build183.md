# 183：只读组件计划与显式matching构建

## 当前边界

当前[内网HTTP](<http://192.168.196.204:18480>)仍是`r-bb05ec0a483ec096175bf0ec`／`local-server-181`／schema137，观测保持off。183仅修改构建工具，新准确包`r-34016da32f7cb910afa7cac8`／887文件／schema137未部署。包内future unit与工具不是current181兼容发布清单，不得重放181apply或直接套旧manifest/configpins。

## 三种模式

默认fresh仍执行全部五组件。旧严格复用仍要求五组件全部匹配，任一漂移拒绝，不自动转fresh。新matching必须显式选择一个旧包目录并提供独立保留的receipt SHA；旧包完整准入通过后，合法当前binding差异才判fresh。损坏的旧包、文件、meta、ownkey或不完整输出会拒绝整个操作，不能降格成“重新编译兜底”。

```bash
# Fresh default: new output only
python -B app/scripts/build_production_release.py --output app/.local/new-fresh

# Strict all-five exact reuse, unchanged contract
python -B app/scripts/build_production_release.py \
  --output app/.local/new-strict \
  --reuse-components app/.local/selected-prior \
  --reuse-components-sha256 <independently-retained-components-sha256>

# Read-only plan: no --output, no saved plan as execution authority
python -B app/scripts/build_production_release.py \
  --plan-components app/.local/selected-prior \
  --reuse-components-sha256 <independently-retained-components-sha256>

# Explicit partial matching: revalidates all current and prior facts itself
python -B app/scripts/build_production_release.py \
  --output app/.local/new-matching \
  --reuse-matching-components app/.local/selected-prior \
  --reuse-components-sha256 <independently-retained-components-sha256>
```

以上路径为操作模板，不能用未pin的当前目录／搜索缓存代替选择。新输出必须不存在；matching与strict／plan互斥，readonly plan禁止输出与Skill覆盖。发布Skill覆盖仍只走fresh验证路径，不自动把draft发布。

## 计划与复用证据

- 计划读完整source、全工具fingerprints、runtime installed dependency字节及旧包manifest/tree；并非零I/O或轻量服务。它不创建包、source archive、输出目录，不copy／clean／compile。受控零字节npm user config与global空设备分离，CLI在本地模块导入前关闭bytecode写入；真实等号参数、不带`-B`也验证未生成bytecode。
- COMMON recipe、组件scope、锁文件、FLAGS、平台、编译工具fingerprints、runtime依赖与Skill绑定不放宽。183工具变化导致182全部5个组件失效；必须fresh183基线，不能跨recipe复用造收益。
- 目前是五叶保守图：任意backend变更仍使三个Go组件失效；Web来源只影响Web，shared packages／Node lock影响Web＋runtime，runtime installed依赖影响runtime。更细Go包依赖图尚未实现。
- 执行时重新读取source／tools／runtime依赖并重新校验旧包与计划；显示或保存的plan不是copy授权。selected输出先校验、copy后再校验；后续失败保留partial staging且不生成成功build回执，不声称自动回滚。

## 实测结果与准确交付

原生Linux使用相同recipe／锁定工具：fresh基线5命令；未变matching0命令且同包。只在隔离实验树给固定Web文件追加声明注释后，matching1个Web命令＋4组件复用，与同候选fresh5命令的manifest、archive和全部组件outputs完全相等；完成后恢复源码。这个候选不是正式交付，也未部署。

单次已记录命令wall之和：候选mixed18.112秒、fresh21.051秒；Web命令自身mixed18.112秒反而高于fresh17.397秒。不能据此声称CPU／p95／端到端构建或生产时延收益；可确认的是避免4次编译与准确字节等价。

正式交付为无实验注释的fresh183基线，manifest `34016da32f7cb910afa7cac8b5b22903e4ca1c203de8683d6ad784f0e2e62add`，archive `ff58ed240ac98db791ddcad934e06052a0a7a01d8182f0b05c7b06a7d25cfe88`。独立原生uid1000验包通过。隔离重建Git commit`4d81a78ca5f4f615f21e410a6d597acb16bf30fd`不是上游历史；上游base`f57f0d9f5d089be08c06b770254b63d86ff84002`单独记录。

[最终回执](<../quality/evidence/batch-round-183/183-final-verification.json>) · [原生实际对照](<../quality/evidence/batch-round-183/183-native-component-experiment-repair3.json>) · [验证与失败来源](<../quality/183-batch-functional-verification.md>) · [实现范围](<../development/183-batch-functional-closure.md>)。

NoTLS／HTTPS／CA／既有权限变更，不改PG／pool／worker或业务API/schema，不使用Docker／WSL／VM／emulator。应用182及既有业务／性能证据按未变源码保留，不冒183新回归。32partial／2pending OPT13,28／23formalopen／8draft及公司／真实外部／平台验收继续开放。
