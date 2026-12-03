# 185：只读保守测试影响计划

## 来源与范围

全34项当前进度、原170定义和23个有效GAP逐项登记，保留32partial／2pending（OPT13、28）、23formalopen及8draft。185仅实现OPT30的保守计划子层，并关联OPT27输入闭包／OPT31分层解释／OPT33四端义务；不修改业务应用、nativeCI执行、当前181配置、183服务器包或184失败记录。

限定两组源码审查各6文件：现有Wave绑定当前存在的源码，runner只接受显式steps；原生CI具备Python逐ID发现与四Linux＋一POSIX必测证明，但非systemd现场执行。现有机制继续保留，185不重造执行器。

## 三项整批任务

1. 两份显式SHA固定的完整freeze元数据，校验原始字节、规范路径、无重复键／大小写冲突、完整path-NUL-hash摘要后确定added／modified／deleted集合；只读比较，不打开源码ZIP、不推断历史提交真实性。
2. 版本化检查目录与保守映射：已知Web／移动源选择相关检查，共享契约覆盖Web／微信／抖音／Android与运行器；删除、未知路径、manifest／lockfile／整批计划变化选全套。所有未执行状态保留，Android构建政策延期、systemd现场无当前runner，Linux5必测不能因Windows静默省略。
3. 显式Wave impact入口只校验当前整批after来源并输出JSON，只以git ls-files只读枚举当前源码，除此不启动测试／构建命令、不创建fixture／receipt／缓存、不自动将计划用于裁剪已有checks；新增CLI／collector消费者用例同批完成后封存再统一验证。

精确记录是计划，不是fresh结果、可复用证据或完整传递依赖图。输入闭包使用整份declared seal的保守超集，不据同键／无改动把历史失败、skip、不完整或缺ID转成复用。原生执行结果仍须由既有collector独立收集、校验。

## 未变与开放项

不调度Docker／WSL／VM／emulator，不触碰TLS／HTTPS／CA、既有模式／owner／xattr、PGpool／worker参数。185没有应用／服务构建或部署必要性；184原生SSH因vault锁定在凭据返回前拒绝、小程序600秒超时原记录继续开放，不能被本批工具通过覆盖。真实公司／平台／模型／Bot／Bucket／正式签署仍独立。
