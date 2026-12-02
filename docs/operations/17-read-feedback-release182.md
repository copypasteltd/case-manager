# 182读反馈版本：使用与交付边界

## 当前运行版本不变

当前[内网HTTP](<http://192.168.196.204:18480>)仍为`r-bb05ec0a483ec096175bf0ec`／`local-server-181`／schema137；数据库与consumer观测仍关闭。182是新的客户端源码／构建交付，不是182部署。保留[181一次发布和独立后验回执](<../quality/evidence/batch-round-181/181-final-verification.json>)，不得重放181apply。

## 新客户端行为

1. 完整待办明确初次读取、后续页和重新核对；数量仅表示当前已列事项，不表示总量或业务结束。读取中、当前失权或校验错误时继续隐藏旧标题、数量和入口；重新打开或重新核对仍按当前权限读取。
2. 报表导出的七种中文标签原本已有，本轮只补领域说明。**已生成不是业务审核通过**，下载仍需当前权限、有效期和fresh detail／完整摘要核验；取消仍取服务器can_cancel事实，不从展示文字推断。
3. 移动端等待与错误提示提供H5、小程序、RN分别适配的status／alert属性；RN的status映射polite live region而不是无效role。平台读屏、TalkBack和真机实际效果仍需独立验收。
4. 移动报表来源／父Scope／revision变更，在effect启动前即隐藏旧观察；迟到响应及旧validator不可应用到新来源；加载时分页按钮禁用。不增加写入重试、权限或新的业务状态。

## 检查和构建

3039源码整批封存，初始失败与集中repair1均保留。首轮Web773／移动558／优化92／导航30／native适配8／home53／初始化14通过，Windows工具21组（release4项Linux-only skip）与原生工具42条分开记录。repair1类型、Web773／mobile558及Web生产构建通过；WebSSR与本机实际组件合成读取交互不等于平台／业务／读屏验收。

Windows微信／抖音600秒超时保持原记录；相同repair1源码已在原生Linux隔离目录构建微信80文件、抖音77文件通过。两包均是loopback-local profile，未配置正式平台签名／生产API，不能声称新小程序发布。[182最终回执](<../quality/evidence/batch-round-182/182-final-verification.json>)绑定服务包r-eb69ecaec1d10b951a50dbc0／887files/schema137及独立验包，所有应用输入匹配封存；隔离重建仓库的Git身份明确不是上游历史。Android新JS／APK仍延期。新服务器包保持schema137、准确五组件输入与独立原生验包；future unit／工具只作为包内内容，未安装到当前181。不得把新包直接套181旧manifest/configpins执行，后续若部署应单独声明兼容清单、先只读基线和零写计划，再一次计划绑定发布及独立后验。

[实现范围](<../development/182-batch-functional-closure.md>) · [验证来源](<../quality/182-batch-functional-verification.md>) · [attempt记录](<../quality/evidence/batch-round-182/182-attempt-lineage.json>)。

## 保留约束

No TLS／HTTPS／CA，不修改既有mode／owner／xattr／权限，不提高PG／pool／Worker参数，不运行Docker／WSL／VM／emulator。23formalopen、8draft、32partial和OPT13／28 pending继续保留，真实公司／云／模型／TG／平台与CF域名仍是独立输入；不把用户移出的真机／实网120GB／历史迁移灾备／AI费用控制重新加入发布门槛。
