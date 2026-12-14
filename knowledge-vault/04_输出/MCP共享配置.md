# MCP 共享配置

> 本库为本地 F 盘 Obsidian Vault。MCP 文件服务负责暴露目录，写权限边界由 `AGENTS.md` 约束。

## 一、WorkBuddy 用户级配置

文件：`C:\Users\admin10\.workbuddy\mcp.json`

```json
{
  "mcpServers": {
    "xinsong-knowledge": {
      "command": "npx",
      "args": [
        "-y",
        "@modelcontextprotocol/server-filesystem",
        "F:/新嵩公司资料/新嵩公司文件/Xinsong_FileSort/个人知识库_新嵩贸易"
      ]
    }
  }
}
```

保存后需在 MCP 管理页信任并启用 `xinsong-knowledge`。

## 二、Codex 配置命令

```bash
codex mcp add xinsong-knowledge -- npx -y @modelcontextprotocol/server-filesystem "F:/新嵩公司资料/新嵩公司文件/Xinsong_FileSort/个人知识库_新嵩贸易"
```

## 三、其他 Agent

任何支持 MCP Filesystem 的 Agent 均可挂载同一目录。接入后首先读取：

1. `README.md`
2. `AGENTS.md`
3. `00_索引.md`

## 四、权限边界

- 01 只追加，不修改、不删除。
- 02/03/04 可按规范写入。
- `_scripts` 仅允许运行脚本和写日志。
- 禁止访问或修改 `.git`、密钥、数据库和服务配置。
