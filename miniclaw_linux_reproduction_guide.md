# Miniclaw Linux 复现操作文档

> 面向目标：在 Linux 服务器上，以“先跑通、再拆解、再扩展”的方式复现 MMJTT/Miniclaw。
>
> 推荐路线：**CLI 最小闭环 → Web/MCP 工具 → Chat Channel → systemd 常驻运行**。

---

## 1. 项目定位

Miniclaw 是 HKUDS 提供的一个 **ultra-lightweight personal AI assistant**，官方定位是受 OpenClaw 启发的“超轻量个人 AI 助手”，主打“用极少代码保留核心 Agent 能力”。官方 README 明确写到：它以 **99% fewer lines of code than OpenClaw** 的体量，提供工具调用、记忆、定时任务、MCP、频道接入等核心能力。

对于复现来说，这意味着：
- 它不是传统“聊天机器人 demo”，而是一个 **可扩展 Agent 内核**。
- 代码体量小，适合阅读源码、二次开发、写进简历。
- 非常适合你用来学习 Agent 运行时（runtime）而不是只学 prompt。

---

## 2. 官方当前状态（你复现前要知道）

截至 **2026-03-08**，GitHub README 显示 Miniclaw 最新发布为 **v0.1.4.post4**，这次更新重点包括：
- 更安全的默认访问控制
- 更好的 multi-instance 支持
- 更稳的 MCP / tool 可靠性
- 多种 channel 与 provider 的增强

因此，**Linux 服务器复现建议优先使用源码安装或 main 分支**，因为 README 还特别提示：**channel plugin support 在 main 分支可用，但尚未完全发布到 PyPI**。如果你只用 `pip install miniclaw-ai`，有些最新能力可能不在稳定版里。

---

## 3. 建议的复现策略

### 阶段 A：先只复现 CLI Agent
目标：证明最小闭环已经工作。

你只需要完成：
1. 安装 Python 环境
2. 安装 miniclaw
3. 初始化配置
4. 填 API Key 和模型
5. `miniclaw agent` 对话

这一步成功后，你已经真正复现了核心 Agent。

### 阶段 B：再加工具能力
目标：理解 Agent 不是“会聊天”，而是“会调用能力”。

建议依次打开：
1. Web Search
2. 文件读写
3. MCP Server
4. 定时任务 / heartbeat

### 阶段 C：最后接入聊天渠道
目标：从本地 Agent 升级为真正在线服务。

推荐优先级：
1. Telegram
2. Discord
3. Feishu / QQ / Slack / WhatsApp（按你需求）

### 阶段 D：systemd 常驻部署
目标：把它变成长期在线的个人 Agent 服务。

---

## 4. Linux 服务器推荐环境

### 最低建议
- Ubuntu 20.04 / 22.04 / 24.04 或 Debian 系 Linux
- Python 3.10+
- 能联网访问 LLM API
- 普通用户权限即可（不一定需要 root）

### 可选依赖
- `git`
- `python3-venv`
- `pip`
- `uv`（可选）
- `nodejs >= 18`（仅 WhatsApp / 某些 MCP 场景需要）

---

## 5. 最小闭环复现（推荐你先完全照着跑）

### 5.1 创建虚拟环境
```bash
python3 -m venv ~/venvs/miniclaw
source ~/venvs/miniclaw/bin/activate
python -V
pip install -U pip setuptools wheel
```

### 5.2 安装 miniclaw

#### 方案 1：源码安装（最推荐，适合学习源码）
```bash
git clone https://github.com/MMJTT/Miniclaw.git
cd miniclaw
pip install -e .
```

#### 方案 2：PyPI 安装（更省事，但不一定最新）
```bash
pip install miniclaw-ai
```

#### 方案 3：uv 工具安装（更快）
```bash
uv tool install miniclaw-ai
```

> 真正想“吃透项目”，建议你最终还是回到**源码安装**，因为后续你要看 `agent/loop.py`、`context.py`、`memory.py` 等核心模块。

### 5.3 初始化
```bash
miniclaw onboard
```

这一步会初始化：
- `~/.miniclaw/config.json`
- 默认 workspace
- HEARTBEAT 相关文件

### 5.4 编辑配置
官方最小配置的核心是两部分：provider 的 API key，以及默认 agent 的 model/provider。

可先写成：
```json
{
  "providers": {
    "openrouter": {
      "apiKey": "你的key"
    }
  },
  "agents": {
    "defaults": {
      "model": "anthropic/claude-opus-4-5",
      "provider": "openrouter"
    }
  }
}
```

如果你想换成其他模型，也可以把 provider/model 换掉。例如：
- OpenAI
- Gemini
- DeepSeek
- Zhipu
- Moonshot
- Ollama
- vLLM
- 自定义 OpenAI-compatible endpoint

### 5.5 启动最小 Agent
```bash
miniclaw agent
```

然后你可以先测：
- `你是谁？`
- `帮我列出当前工作目录文件`
- `帮我总结一下这个项目的结构`

如果能正常返回，说明最小复现成功。

---

## 6. 推荐的 Linux 实战配置模板

下面给你一份更适合服务器的配置骨架。

```json
{
  "providers": {
    "openrouter": {
      "apiKey": "sk-or-v1-xxxxx"
    }
  },
  "agents": {
    "defaults": {
      "provider": "openrouter",
      "model": "anthropic/claude-opus-4-5"
    }
  },
  "tools": {
    "restrictToWorkspace": true,
    "web": {
      "search": {
        "provider": "duckduckgo",
        "maxResults": 5
      }
    }
  }
}
```

### 为什么这样配
- `restrictToWorkspace: true`：更安全，避免 shell / file 工具越界。
- `duckduckgo`：零配置先跑通，后续再换 Brave / Tavily / Jina / SearXNG。
- 先不接聊天渠道：减少变量，便于排错。

---

## 7. 复现成功后的验证顺序

建议你按下面顺序验证，每一步都截图留作简历素材：

### 验证 1：CLI 基础问答
```bash
miniclaw agent -m "hello"
```

### 验证 2：指定 workspace
```bash
miniclaw agent -w ~/miniclaw_ws -m "summarize this workspace"
```

### 验证 3：查看状态
```bash
miniclaw status
```

### 验证 4：打开日志模式
```bash
miniclaw agent --logs
```

这一步很重要，因为你要观察：
- LLM 请求是否发出
- 是否发生 tool call
- 参数是否被自动转换
- 出错是在 provider、tool 还是 channel

---

## 8. Web Search 复现

Miniclaw 的 Web Search 支持：
- Brave
- Tavily
- Jina
- SearXNG
- DuckDuckGo

当缺少凭据时，官方说明会**自动 fallback 到 DuckDuckGo**。因此你可以先无 Key 跑通，再升级到付费搜索。

### 零配置方案
```json
{
  "tools": {
    "web": {
      "search": {
        "provider": "duckduckgo"
      }
    }
  }
}
```

### Brave 方案
```json
{
  "tools": {
    "web": {
      "search": {
        "provider": "brave",
        "apiKey": "你的brave key"
      }
    }
  }
}
```

### Jina 方案
```json
{
  "tools": {
    "web": {
      "search": {
        "provider": "jina",
        "apiKey": "你的jina key"
      }
    }
  }
}
```

### 推荐测试语句
```bash
miniclaw agent -m "Search the latest news about OpenAI GPT-5 and summarize it."
```

---

## 9. MCP 复现

MCP 是你简历里非常值得写的一部分，因为它体现你理解 **Agent 能力扩展协议**。

Miniclaw 支持两种 MCP 传输：
- `command + args`：本地 stdio 进程
- `url + headers`：远程 HTTP/SSE

### 本地 filesystem MCP 例子
```json
{
  "tools": {
    "mcpServers": {
      "filesystem": {
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-filesystem", "/home/yourname/work"]
      }
    }
  }
}
```

### 远程 MCP 例子
```json
{
  "tools": {
    "mcpServers": {
      "my-remote-mcp": {
        "url": "https://example.com/mcp/",
        "headers": {
          "Authorization": "Bearer xxxxx"
        }
      }
    }
  }
}
```

### 慢服务建议
```json
{
  "tools": {
    "mcpServers": {
      "my-slow-server": {
        "url": "https://example.com/mcp/",
        "toolTimeout": 120
      }
    }
  }
}
```

### 只启用部分工具
```json
{
  "tools": {
    "mcpServers": {
      "filesystem": {
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-filesystem", "/home/yourname/work"],
        "enabledTools": ["read_file", "mcp_filesystem_write_file"]
      }
    }
  }
}
```

### 常见坑
- 服务器没装 Node，`npx` 不存在
- 工作目录权限不够
- 远程 SSE 被代理或防火墙拦截
- tool 超时导致看起来像“模型笨”，其实是工具挂了

---

## 10. Heartbeat / 定时任务复现

Miniclaw 的 heartbeat 很适合写进简历，因为它不是被动对话，而是**主动周期唤醒**。

官方说明：gateway 每 30 分钟唤醒一次，检查 workspace 里的 `HEARTBEAT.md`，如果里面有任务，就执行并把结果发到最近活跃的聊天渠道。

### 编辑文件
```bash
vim ~/.miniclaw/workspace/HEARTBEAT.md
```

例子：
```markdown
## Periodic Tasks
- [ ] Check weather forecast and send a summary
- [ ] Scan inbox for urgent emails
```

### 启动 gateway
```bash
miniclaw gateway
```

### 注意
- 必须先和 bot 至少聊过一次，否则它不知道把结果发去哪里。
- heartbeat 更适合“持续服务”模式，而不是一次性 CLI 测试。

---

## 11. Telegram 渠道复现（最推荐的第一个外部渠道）

官方最推荐 Telegram。

### 步骤
1. 用 `@BotFather` 创建 bot，拿到 token
2. 找到自己的 Telegram User ID
3. 写配置
4. 启动 gateway

### 配置模板
```json
{
  "channels": {
    "telegram": {
      "enabled": true,
      "token": "YOUR_BOT_TOKEN",
      "allowFrom": ["YOUR_USER_ID"]
    }
  }
}
```

### 运行
```bash
miniclaw gateway
```

### 为什么我推荐先 Telegram
- 配置简单
- 不需要额外 Node 依赖
- 故障面小
- 非常适合你做最小线上 Agent demo

---

## 12. 多实例运行

Miniclaw 已经明确支持多实例。

### 典型场景
- Telegram 一个 bot
- Discord 一个 bot
- 测试环境一个实例
- 生产环境一个实例

### 示例
```bash
miniclaw gateway --config ~/.miniclaw-telegram/config.json
miniclaw gateway --config ~/.miniclaw-discord/config.json
miniclaw gateway --config ~/.miniclaw-feishu/config.json --port 18792
```

### 关键原则
- 不同实例要用不同端口
- 最好用不同 workspace
- 否则 memory / session / skills 可能互相污染

---

## 13. Linux 常驻部署（systemd --user）

官方 README 已给出 user service 方式，适合你在服务器长期挂着跑。

### 创建 service
```bash
mkdir -p ~/.config/systemd/user
cat > ~/.config/systemd/user/miniclaw-gateway.service <<'SERVICE'
[Unit]
Description=Miniclaw Gateway
After=network.target

[Service]
Type=simple
ExecStart=%h/venvs/miniclaw/bin/miniclaw gateway
Restart=always
RestartSec=10
NoNewPrivileges=yes
ProtectSystem=strict
ReadWritePaths=%h

[Install]
WantedBy=default.target
SERVICE
```

> 如果你的 `miniclaw` 安装在 `~/.local/bin/miniclaw`，把 `ExecStart` 改成那个路径。

### 启动
```bash
systemctl --user daemon-reload
systemctl --user enable --now miniclaw-gateway
```

### 常见操作
```bash
systemctl --user status miniclaw-gateway
systemctl --user restart miniclaw-gateway
journalctl --user -u miniclaw-gateway -f
```

### 登出后继续运行
```bash
loginctl enable-linger $USER
```

---

## 14. 最容易踩坑的问题清单

### 问题 1：`miniclaw: command not found`
原因：虚拟环境没激活，或 PATH 中没有安装目录。

解决：
```bash
source ~/venvs/miniclaw/bin/activate
which miniclaw
```

### 问题 2：模型一直报 provider 错误
原因：`config.json` 中 provider 名和 model 路由不匹配。

解决：
- 用 OpenRouter 时，显式写：
```json
"provider": "openrouter"
```
- 不要只写 model 不写 provider 然后猜自动路由一定正确。

### 问题 3：Agent 会说但不会用工具
原因：工具没配置、工具被 workspace 限制、MCP 启动失败。

解决：
- 打开 `miniclaw agent --logs`
- 看是没有 tool schema，还是 tool 调用失败
- 单独检查 `npx`/Node/MCP 进程

### 问题 4：gateway 启动了但聊天平台没响应
原因：channel 配置有误，或者 `allowFrom` 没填对。

解决：
- 先把 `allowFrom` 改成你自己的账号
- 看日志里识别出来的 user id/open id/staff id
- 再精确收紧 allow list

### 问题 5：改完 service/config 不生效
解决：
```bash
systemctl --user daemon-reload
systemctl --user restart miniclaw-gateway
```

### 问题 6：WhatsApp / MCP 报 Node 相关错误
原因：Node.js 不存在或版本过低。

解决：
```bash
node -v
npm -v
```
确保 Node >= 18。

---

## 15. 你应该如何记录复现过程（非常适合简历）

建议你把以下材料保存成 `reproduce_log/`：
- 环境信息：OS / Python / provider / model
- `config.json`（敏感信息打码）
- 成功启动截图
- CLI 测试样例
- MCP 接入示例
- Telegram 在线对话截图
- systemd 日志截图
- 你对源码的结构图和理解笔记

---

## 16. 推荐的复现里程碑

### Milestone 1：最小闭环
- [ ] `pip install -e .`
- [ ] `miniclaw onboard`
- [ ] 填 API key
- [ ] `miniclaw agent` 正常对话

### Milestone 2：工具能力
- [ ] Web Search 可用
- [ ] 文件工具可用
- [ ] MCP server 可用

### Milestone 3：服务化
- [ ] `miniclaw gateway` 正常启动
- [ ] Telegram 可收发
- [ ] systemd 保持在线

### Milestone 4：深入理解
- [ ] 阅读 `agent/loop.py`
- [ ] 阅读 `context.py`
- [ ] 阅读 `memory.py`
- [ ] 阅读 `channels/` 与 `providers/`
- [ ] 自己加一个小工具或小 skill

---

## 17. 一句简历描述参考

你可以先写成：

> Reproduced and analyzed HKUDS Miniclaw, an ultra-lightweight autonomous agent framework, on Linux servers; completed end-to-end deployment with LLM provider integration, tool/MCP extension, multi-channel gateway setup, and systemd-based persistent service, while reverse-engineering its agent loop, memory, context construction, and channel runtime design.

