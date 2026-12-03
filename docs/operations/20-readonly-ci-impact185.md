# 185：只读检查影响计划 / Read-only CI impact plan

## 用途与边界

比较两份调用者明确固定SHA-256的完整source-freeze元数据，得到added／modified／deleted路径、对应检查义务和保守理由。计划不会导入测试模块、运行构建／测试／SQL、读取凭据／源码ZIP、创建PG或服务，不会自动改runner的steps。它不是fresh执行、复用回执、完整传递依赖图或原生证明。

纯planner只读两份元数据，校验raw-byte SHA和path-NUL-hash摘要。Wave impact另用git ls-files只读枚举当前整批after范围并读取其源码校验当前hash，不创建fixture／receipt／pycache；调用者可以把stdout另存为新证据。元数据pin不是上游提交／ZIP真实性证明，修改基线前必须自行审阅。

## 命令

从仓库根执行；固定准确元数据文件SHA，不能填source_sha256代替文件SHA。下面尖括号是明确占位符，不可直接复制执行。

```bash
python app/scripts/ci_impact185.py --before <before-freeze.json> --before-sha256 <before-file-sha256> --after <after-freeze.json> --after-sha256 <after-file-sha256> --mode affected
python app/scripts/development_wave.py --increment 185 impact --before <before-freeze.json> --before-sha256 <before-file-sha256> --after <complete-current-freeze.json> --after-sha256 <after-file-sha256> --impact-mode affected
```

`full`显式表示周期全量义务，即使无改动也选全目录；`affected`表示本次改动影响计划，不创建定时任务。不能给impact传入执行steps，也不能将impact输入误传给freeze／release等执行phase。实际执行仍由既有source seal、runner、测试发现和逐条outcome证明各自负责，不能把planner stdout当执行计划直接eval／shell运行。

## 解释输出

- 19项检查目录分别标记`required`、`selection_state`、`execution_state:not_run`和`evidence_state:not_assessed`；`automatic_reuse:false`。`plan_sha256`覆盖除自身以外的canonical JSON。
- Web源选择Web tests／build与types；共享mobile源选择所有明确mobile测试、微信／抖音构建及Android义务。shared packages同时覆盖Web／微信／抖音／Android、runtime与backend全套，不能把共享源归为单客户端。
- 删除（包括已知fixture）、未知路径、workspace manifest／lockfile、整批plan变化均保守选全目录；不尝试细Go依赖裁剪。无变更affected可无新义务，但不意味着旧失败／skip／未知可复用。
- 每项输入hash使用**整份declared source seal的保守超集**；这是影响选择，不是精确import闭包，不据它裁剪强授权边界。
- Linux release-boundaries始终声明四个Linux pointer用例加一个POSIX权限用例，只有真实Linux发现完整ID且逐条pass、无skip后才能产生原native proof；Windows不会静默省略或替代。systemd现场执行没有本批可用runner，保持deferred，不伪造service-live通过。
- Android JS构建按既有政策deferred，不启用emulator，不把AST／primitive检查标成新JS／APK；本批也不调度四端构建。

## 当前事实

当前服务仍181／local-server-181／schema137／观测off。183准确服务器包与184准确本机Web包保持原身份；184两小程序构建限时失败和vault锁定导致的原生SSH未执行原记录保留。本批只优化工具计划与解释，不借本机工具检查声称解决这些外部或产物层问题。

[185实现范围](<../development/185-batch-functional-closure.md>) · [验证契约与结果](<../quality/185-batch-functional-verification.md>) · [原优化定义](<../development/170-optimization-backlog.json>)。NoTLS／既有权限／PGpoolworker参数变更，无Docker／WSL／VM／emulator；32partial／2pending OPT13,28／23formalopen／8draft不变。
