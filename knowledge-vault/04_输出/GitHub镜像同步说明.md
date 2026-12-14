# GitHub 镜像同步说明

## 一、仓库与目录

- 仓库：`https://github.com/gongxinping751-sketch/ai-personal-profile`
- 镜像目录：`knowledge-vault/`
- 本地主库：`F:\新嵩公司资料\新嵩公司文件\Xinsong_FileSort\个人知识库_新嵩贸易`
- 原则：本地为主，GitHub 仅镜像备份；不覆盖仓库根目录原有文件。

## 二、同步方式

当前 SSH 22 端口不稳定，同步脚本固定使用 `ssh.github.com:443`，专用密钥为 `C:\Users\admin10\.ssh\github_knowledge_vault`。

采用独立临时克隆目录同步：

1. 克隆仓库最新 `main` 分支到临时目录。
2. 将本地 Vault 内容复制到临时目录的 `knowledge-vault/`。
3. 仅暂存 `knowledge-vault/` 下变化。
4. 提交并推送 `main`。
5. 回读远端，确认仓库根目录原文件未变化、`knowledge-vault/` 文件齐全。

## 三、Git LFS

`.gitattributes` 已配置 PDF、Office 压缩包、音视频和图片走 Git LFS。Markdown、Python 脚本与日志仍使用普通 Git。

## 四、GitHub Action

`knowledge-vault/.github/workflows/validate-vault.yml` 为随库校验模板。GitHub 只自动执行仓库根目录 `.github/workflows/` 下的工作流，因此该嵌套文件默认不会自动触发；如需启用，应由主理人确认后复制为仓库根目录的新工作流文件，不覆盖任何现有文件。

## 五、冲突处理

- 若远端 `knowledge-vault/` 已存在且与本地不同，先停止并对比，禁止强制推送。
- 若远端根目录文件变化，保留远端变化，仅更新子目录。
- 推送失败时保留本地提交，不删除临时同步目录，报告错误后重试。
