# 183：准确组件计划与显式细粒度构建

本批盘点34OPT／23GAP，声明旧包自校验／只读计划、opt-in matching构建、实际fresh-reuse对照校验及消费者工具四任务。完整四任务源码／调用方／用例／工具先齐后封存：initial3046，repair1／2／3各3047份。当前181、schema137、API、应用业务源码和观测off不变。

保留原`--reuse-components`五组件全匹配、不匹配即拒绝的契约。新`--plan-components`只读；新`--reuse-matching-components`显式选择一个独立pin的旧包，先完整自校验receipt／manifest／source／binding key／outputs，损坏即整个操作拒绝，不自动fallback。只有合法当前binding变化才判fresh，匹配的叶子准确复用。COMMON recipe、key format、保守来源范围、工具fingerprints、installed runtime依赖字节与最终recheck不放宽。

183工具源码变化使182旧组件全部失效，必须先fresh183基线。原生实验在新隔离源码树，对固定App.tsx追加声明注释，比较同一候选的1次Web编译／4复用与5次fresh完整产物字节；候选仅实验，完成恢复源码，正式交付是原始183基线。用编译次数与准确字节证据，不冒CPU／p95／生产性能。

## 实际验证与交付

- initial Windows26组530发现，4项Linux-only skip保持；集中修复后只复验受影响部分，latest26组533发现＝529pass＋4skip，不冒全533重跑。最终原生117条全部通过0fail/skip。
- 保留实际npm user/global双空设备冲突、readonlyCLI参数形式漏bytecode保护、Python隔离runner模块路径拒绝，以及一次调用wrapper缺导入。集中修复与source/execution attempt分别记录，不把工具纯用例通过当实际入口已验证。
- 修复后的真实等号plan入口不带-B验证未生成bytecode、不创建输出目录，并准确判定182→183五组件全fresh。完整原生实验通过5／0／1／5实际命令数；同候选manifest／archive／5组件输出一致，准确恢复原始源码。
- 正式交付是无实验注释的fresh183基线`r-34016da32f7cb910afa7cac8`／887files／schema137，独立原生Linux验包通过，未部署。实验candidate r-07aa9ef9fd12614b124a33bd只作对照，不交付为正式源码。
- 只记录避免四次编译，不冒CPU/p95/生产性能。单次candidate命令wall之和mixed18.112s／fresh21.051s，Web命令自身18.112s比17.397s更慢；精确等价与编译次数才是本批优化结论。

[最终回执](<../quality/evidence/batch-round-183/183-final-verification.json>) · [实际对照](<../quality/evidence/batch-round-183/183-native-component-experiment-repair3.json>) · [使用指南](<../operations/18-matching-component-build183.md>)。

不改当前181服务、unit、site、installed tools、数据库、配置、权限或TLS，不使用Docker／WSL／VM／emulator。旧182及之前的ZIP／回执／失败／tag／migration保留；32partial／2pending OPT13,28／23formalopen／8draft，AndroidJSAPK、公司／云／模型／TG／平台签署继续开放。
