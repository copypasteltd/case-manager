# 增量169无凭据部署交接包

> **当前交接已更新至repair6：** 包含C169-07准确批准会话衔接修复的新交接包已核验，见下表。后文原repair5 ZIP和摘要不覆盖，明确保留历史，不含补充修复；不要混用来源。详见[补充记录](<../development/169-project-plan-followup.md>)。

## 当前repair6交接

[新的无凭据ZIP](<../../app/.local/batch-round-169/deployment-handoff-repair6/case-manager-169-repair6-handoff.zip>)包含修复后服务器包、首装工具、五份发布工具、指南、验证回执及只读校验器，共15份文件（另有manifest）。完整字节与四项拒绝路径共5项实际通过；不含凭据，不连接服务器，不执行部署。

| 项目 | 值 |
| --- | --- |
| 当前Release | `r-e83b85516908089bd0c654a9`，137迁移／806文件 |
| 交接ZIP SHA-256 | `f5caf38c896d705f57977d0d4319bfc3b9789b481c4d6cebc58060aacb1fcb5b` |
| 交接manifest SHA-256 | `0dc1f3468ff25ca1938781b88b986ffb5d0b299a431035269300203bdc858f61` |
| 交接ZIP实际长度 | 32,356,914字节 |
| 服务器manifest SHA-256 | `e83b85516908089bd0c654a9ef647d71fc8027612d32026228fd82ccba32f402` |
| 服务器archive SHA-256 | `5c7f2ce24a6b9a7357d8470b5bd89d1ea4cc0a16ed76b6992ad731d8eca852b1` |
| 服务器archive／payload字节 | 32,175,553／70,914,866（两种口径不可混用） |
| 回执 | [当前产物](<../quality/evidence/batch-round-169/169-followup-repair6-verification.json>) · [当前交接](<../quality/evidence/batch-round-169/169-handoff-repair6.json>) |

部署仍待本机凭据目录读取恢复；提交／推送仍待Git作者姓名、邮箱。以下为原repair5交接的历史记录。

本材料是已封存应用源码后的**补充交付包装**，不改变原始代码波次、验证记录或服务器包，也不表示已部署。

## 包含内容

- 已构建并独立验包的Linux服务器包：`r-c2f2fccde9c6468ba419fe26`，137份迁移／806个文件。
- 与已验证源码完全一致的首次基础设施bootstrap及其便携测试。
- 五份发布工具、两份操作指南、原始最终验证回执。
- 只读离线校验器及5项补充包装检查；不会连接服务器、执行归档内应用、解压或修改目标状态。
- 不含密码、DSN、CA私钥、签名私钥、生产配置或密码库条目；不会读取凭据暂存目录。

交接包位于[本机交接ZIP](<../../app/.local/batch-round-169/deployment-handoff-v2/case-manager-169-deployment-handoff.zip>)；该忽略目录不进入Git。可复制的独立摘要见[补充回执](<../quality/evidence/batch-round-169/169-deployment-handoff.json>)。

## 准确身份与大小口径

| 项目 | 值 |
| --- | --- |
| 交接ZIP SHA-256 | `612ddfe8b53c8d3fd39808fa84a75707d6d082385243642741ddec6235c4ca4c` |
| 交接manifest SHA-256 | `e6e199817b985558fe97b5c528e36bf57f9a01d49e3482c69213f83ede18fc95` |
| 交接ZIP实际长度 | 32,353,165字节 |
| 内含服务器archive SHA-256 | `49ca3ab62aa9fce72255026dbccd9ec214e840c7142868c8d084c35d69a9c7c1` |
| 服务器manifest SHA-256 | `c2f2fccde9c6468ba419fe260dba26bbc608fa76377fc65b0f4acc79c16caeb5` |
| 服务器压缩归档实际长度 | 32,174,372字节 |
| 服务器806个文件的payload字节合计 | 70,899,573字节，不包含归档内manifest本身 |

原[服务器构建器](<../../app/scripts/build_production_release.py#L128-L134>)的`bytes`字段是`sum(file.bytes)`，不是压缩archive长度。[既有最终回执](<../quality/evidence/batch-round-169/169-final-verification.json#L46-L60>)原字段保持不变；本文澄清语义，不改SHA或旧证明。

## 只读离线核验

从可信交付回执核对完整manifest摘要后，可使用交接包内已审阅的校验器：

```text
python -I -B verify-handoff.py case-manager-169-deployment-handoff.zip --manifest-sha256 e6e199817b985558fe97b5c528e36bf57f9a01d49e3482c69213f83ede18fc95
```

校验器固定目录和字节预算，拒绝重复项、链接、路径越界，检查外层完整成员摘要和内层807项实际字节（806文件＋manifest）、137迁移及最终回执身份。补充5项检查实际通过：正确完整包、错误摘要拒绝、修改README拒绝、目录穿越拒绝、重复项拒绝。内容一致性不是公司产物签名或生产验收。

## 权限恢复后的顺序

1. 用户恢复授权SSH凭据暂存目录的正常读取，主线重新只读确认目标身份、端口及服务；不绕过现有拒绝。
2. 先核对独立PG18.6与pg_trgm，再按[原生内网手册](<06-private-https-local-server.md>)执行准确bootstrap计划与人工确认。**bootstrap必须早于创建任何发布控制器状态目录，包括空的`/var/lib/copypaste-release`。**
3. 安装可信五工具和选定四个Go服务单元；Web由本应用专属Nginx配置提供，不抢80／443。
4. 使用准确manifest／configuration进行stage、TLS校验和受控activate；异常保留维护门、pending与事件，用受控恢复，不删除未知状态。
5. 初始管理员走私密密码stdin，不用生产dev-seed，不自动采纳公司审批／财务制度。用准确CA检查HTTPS、API ready、迁移和持久性后，才能记录部署成功。

当前Ubuntu22／systemd249仅已准备工具，**新数据库、CA和应用服务均未初始化**；broker最低255不降低，未配置cloud／model／TG不启用。Git作者姓名／邮箱未提供时不虚构提交身份。全部23正式包继续开放，目标和提交仍待用户前置条件。
