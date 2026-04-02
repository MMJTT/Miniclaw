# Miniclaw 源码逐段批注整合文档

> 版本基准：基于 `MMJTT/Miniclaw` 当前主分支公开仓库结构与源码页面整理，重点覆盖 `miniclaw/agent/loop.py`、`miniclaw/agent/context.py`，并把 `memory.py`、`session/manager.py`、`skills.py`、README 中的运行时说明一起串成一条完整主执行流。README 当前把 `loop.py` 标为 “Agent loop (LLM ↔ tool execution)”、`context.py` 标为 “Prompt builder”、`memory.py` 标为 “Persistent memory”、`skills.py` 标为 “Skills loader”、`subagent.py` 标为 “Background task execution”，这也正是本文档的组织主线。  
> 参考：README 项目结构、Heartbeat、Linux Service、MCP/Security 配置说明，以及主分支源码页面。([github.com](https://github.com/MMJTT/Miniclaw))

---

## 0. 先给结论：Miniclaw 到底是什么

从源码视角看，Miniclaw 不是“聊天机器人外壳”，而是一个轻量 Agent runtime：

1. **总线层**接收外部消息。  
2. **会话层**拿到某个 `session_key` 对应的历史。  
3. **上下文层**把 identity、bootstrap 文件、memory、skills、runtime metadata、用户消息拼成一次 LLM 调用输入。  
4. **主循环层**调用 provider，如果模型返回 tool call，就执行工具并把结果继续喂回模型。  
5. **持久化层**把 user / assistant / tool 轨迹追加到 session。  
6. **记忆层**把会话增量压缩进 `MEMORY.md` 与 `HISTORY.md`。  
7. **调度层**通过 heartbeat / cron / channel 把它从“被动回复”变成“可长期运行”的 agent。  

这条链路和 README 对项目核心目录的定义完全一致：`agent`、`bus`、`channels`、`session`、`cron`、`heartbeat`、`providers` 各司其职。([github.com](https://github.com/MMJTT/Miniclaw))

---

## 1. 你应该怎样读这份源码

最好的阅读顺序不是按目录，而是按一次消息的生命周期：

`run()` → `_dispatch()` → `_process_message()` → `Session.get_history()` → `ContextBuilder.build_messages()` → `_run_agent_loop()` → `tools.execute()` → `_save_turn()` → `MemoryConsolidator` / `MemoryStore`

这样读的好处是：

- 先抓住主执行流，不会在一开始陷入零散工具实现。
- 能清楚分辨 **瞬时上下文**、**会话历史**、**长期记忆** 三者的边界。
- 很容易把工程设计讲成“runtime pipeline”，适合简历和面试表达。

---

## 2. 整体架构图（文字版）

```text
InboundMessage
   ↓
AgentLoop.run()
   ↓
_dispatch(msg)
   ↓
_process_message(msg)
   ├─ SessionManager.get_or_create()
   ├─ Session.get_history()
   ├─ ContextBuilder.build_messages()
   ├─ _connect_mcp()   (lazy / retryable)
   ├─ _set_tool_context(channel, chat_id, message_id)
   └─ _run_agent_loop(messages)
         ├─ provider.chat_with_retry()
         ├─ assistant tool_calls?
         │    ├─ ToolRegistry.get_definitions()
         │    ├─ tools.execute(...)
         │    └─ context.add_tool_result(...)
         └─ final assistant content
   ↓
_save_turn(...)
   ├─ session.add_message(user)
   ├─ session.add_message(assistant / tool / tool_result)
   └─ sessions.save(...)
   ↓
MemoryConsolidator / MemoryStore
   ├─ MEMORY.md
   └─ HISTORY.md
   ↓
OutboundMessage
```

---

## 3. `loop.py` 文件级精读

README 直接把 `loop.py` 定义为 “Agent loop (LLM ↔ tool execution)”，这说明它就是 Miniclaw runtime 的心脏。([github.com](https://github.com/MMJTT/Miniclaw))

下面按你希望的粒度拆成若干小节。

### 3.1 构造函数：把 runtime 所有关键子系统接起来

`AgentLoop.__init__()` 里最关键的不是参数多，而是它把所有长期运行 agent 需要的对象一次性组起来：

- `bus`：消息输入输出总线
- `provider`：模型调用抽象
- `workspace`：一切状态与文件的物理根目录
- `ContextBuilder`：system prompt + messages 的组装器
- `SessionManager`：会话历史持久化
- `ToolRegistry`：动作空间
- `SubagentManager`：后台任务/子代理
- `MemoryConsolidator`：把长会话压缩到持久 memory
- `_mcp_servers / _mcp_stack`：外部工具服务器连接
- `_processing_lock`：全局串行化保护
- `_active_tasks`：支持 `/stop` 等控制面命令

源码里很值得注意的一点是：`MemoryConsolidator` 初始化时并不是“自己去找世界”，而是被注入了 `build_messages=self.context.build_messages` 和 `get_tool_definitions=self.tools.get_definitions`。这说明作者把 memory consolidation 也看作一次特殊的 agent / LLM 调用流程，而不是单独写一套平行的 prompt 逻辑。([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/loop.py))

**设计意图**

这是典型的 runtime composition：主循环自己不直接实现一切，而是装配 bus、context、session、tools、memory、subagent、provider。

**你该记住的面试表达**

> `AgentLoop` 不是单一函数，而是整个 agent runtime 的 orchestrator。它把消息路由、工具注册、会话状态、长期记忆、MCP 连接和模型调用统一调度起来。

---

### 3.2 tool 注册：定义 Agent 的 action space

`_register_default_tools()` 会注册默认内建工具：

- 文件读写编辑列目录
- Shell 执行
- Web Search / Web Fetch
- Message 回传工具
- Spawn 子代理工具
- 可选 Cron 工具

而且这里有个非常关键的安全细节：

- 如果 `restrict_to_workspace=True`，会把 `allowed_dir` 设为当前 workspace。  
- 读取工具还额外允许访问 `BUILTIN_SKILLS_DIR`，从而让 agent 在受限文件沙箱内依旧能读取内置 skill 文档。([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/loop.py))

这说明作者不是简单“全禁全放”，而是做了一个很工程化的折中：

- 默认时 agent 能动系统；
- 开沙箱后 agent 只在 workspace 内活动；
- 但为了保留 skill 机制，额外给了 builtin skills 只读口子。

README 的安全部分也和这个实现一致：它明确建议生产环境打开 `restrictToWorkspace`，并说明这会把 shell、文件读写编辑、list 工具都限制在 workspace 内。([github.com](https://github.com/MMJTT/Miniclaw))

**设计意图**

`ToolRegistry` 决定了模型“能做什么”。没有它，agent 只是一个会回复文本的聊天模型；有了它，才有明确 action space。

**易错点**

很多人读 agent 项目时只看 prompt，不看 tool registration。实际上工程里真正决定能力边界的是这里。

**面试怎么讲**

> Miniclaw 的工具能力不是写在 prompt 里的“你可以搜索网页”，而是通过 `ToolRegistry` 显式注册成可执行动作，这比纯 prompt-based agent 更可控、更可审计。

---

### 3.3 MCP 连接：把外部工具服务器接入本地动作空间

`_connect_mcp()` 体现了 Miniclaw 近期版本的重要方向：MCP。README 也把 MCP 作为正式能力列出，支持 stdio 和 HTTP 两种接入模式，并允许选择只注册部分工具。([github.com](https://github.com/MMJTT/Miniclaw))

代码层面它做了几件很对的事：

1. **惰性连接**：只有有配置才连。  
2. **幂等保护**：`_mcp_connected` / `_mcp_connecting` 防止重复连接。  
3. **资源托管**：用 `AsyncExitStack` 持有连接生命周期。  
4. **失败可恢复**：连接失败只打日志并清理栈，后续消息还能重试。([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/loop.py))

**设计意图**

MCP 工具不是“启动必须成功”的硬依赖，而是可选增强能力。这样 agent 核心 loop 不会因为外部工具服务器短时异常整体瘫痪。

**面试表达**

> Miniclaw 对 MCP 的处理偏向生产工程思路：连接失败不阻塞主 loop，而是记录错误并允许后续消息触发重连，降低单点外部依赖对 agent 可用性的破坏。

---

### 3.4 `_set_tool_context()`：把路由信息注入需要感知会话来源的工具

这段逻辑容易被忽略，但很关键。它会给 `message`、`spawn`、`cron` 这些工具注入当前的 `channel`、`chat_id`，其中 `message` 还会拿到 `message_id`。([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/loop.py))

**为什么重要**

因为工具执行不是纯本地函数调用。像 `message` 这类工具，本质上是“往哪个聊天线程发回去”的路由操作。没有上下文绑定，模型即使决定“发送消息”，也不知道该发到哪里。

**本质理解**

这里反映出 agent 工具分两类：

- **环境无关工具**：读文件、搜网页、执行 shell  
- **环境相关工具**：回消息、起子代理、建 cron  

后者必须在执行前绑定“当前会话环境”。

---

### 3.5 `_strip_think()` 与 `_tool_hint()`：progress streaming 的前处理

`_strip_think()` 会去掉模型有时夹带的 `<think>...</think>` 块；`_tool_hint()` 会把工具调用压缩成简短提示，例如 `web_search("xxx")` 这种形式，再用于进度流。([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/loop.py))

这两个函数小，但透露出作者很在意“用户看到的中间过程”是否干净：

- 不把 provider 的思维块原样泄漏给用户。  
- 不把复杂 JSON 参数整个刷屏，而是压缩成可读提示。

**工程价值**

progress streaming 不是“有没有都行的 UI 糖”，而是 agent 可观测性的组成部分。尤其工具调用较慢时，用户需要看到 agent 正在做什么。

---

### 3.6 `_run_agent_loop()`：Miniclaw 的推理—执行闭环

这是全仓库最该吃透的函数之一。

它的主逻辑是：

1. 取当前 `messages` 作为上下文。  
2. 用 `self.tools.get_definitions()` 导出工具定义。  
3. 调用 `provider.chat_with_retry()`。  
4. 如果返回 tool calls：  
   - 可选触发 progress 回调；  
   - 把 assistant tool_call 消息写入消息链；  
   - 逐个执行 `self.tools.execute()`；  
   - 把 tool result 再写回消息链；  
   - 继续下一轮。  
5. 如果不再有 tool calls：  
   - 清洗最终文本；  
   - 作为最终回复结束。([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/loop.py))

源码里还有两个细节很值得你记：

- 遇到 `finish_reason == "error"` 时，不把这类错误回复继续持久化进会话，以避免历史被“错误上下文”污染，造成持续 400 循环。源码注释直接写了这是为了避免 poison context。([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/loop.py))
- 如果达到 `max_iterations` 还没完成，会返回一个明确的“超过最大工具迭代次数”的提示，而不是无限跑下去。([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/loop.py))

**设计意图**

这是标准 ReAct / tool-augmented agent loop 的工程实现，但作者明显更偏“可恢复、可中断、可观测、可限制”。

**你最该问自己的问题**

- 为什么 tool defs 每轮都重新取，而不是只在开始取一次？  
- 为什么 assistant 的 tool_call 消息也要入链？  
- 为什么 tool result 必须再回灌模型，而不能只执行不反馈？

**答案要点**

因为 LLM 后续步骤必须看到自己刚刚发起了什么动作、动作返回了什么 observation，才能继续计划下一步。

---

### 3.7 `run()`：主守护循环，不是单次请求处理

`run()` 明确写的是“dispatching messages as tasks to stay responsive to /stop”。它会：

- 设置 `_running = True`
- 启动时连接 MCP
- 循环 `consume_inbound()` 拉消息
- 用超时防止永久阻塞
- 保持响应 `/stop` 等控制命令

这说明 Miniclaw 设计成一个**长期运行的 agent service**，而不是“来一条消息就新建一次完整进程”的一次性程序。([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/loop.py))

README 里的 Linux Service 章节也和这个定位一致：推荐把 gateway 作为 `systemd --user` 服务常驻运行，并给出了 restart、journalctl、auto-start 的配置。([github.com](https://github.com/MMJTT/Miniclaw))

**面试表达**

> Miniclaw 不是简单命令行脚本，而是支持 channel/gateway 常驻运行的 agent runtime，因此 `run()` 的职责是维护消息消费循环和控制面命令，而不是只处理一次请求。

---

### 3.8 `_dispatch()`：外层并发、内层串行

README 没直接展开它，但源码很值得讲。`run()` 会把处理调度为 task，以便 loop 对 `/stop` 更敏感；而 `_dispatch()` 又在“全局锁”下处理消息。([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/loop.py))

**这意味着什么**

- **外层**：Agent 不会因为某条消息慢就完全失去响应。  
- **内层**：实际的消息处理仍受 `_processing_lock` 保护，避免并发修改 session、tools、memory 时产生竞态。

这是一个典型的“对外看并发、对内保持关键区串行”的工程妥协。

---

### 3.9 `_process_message()`：一次消息处理的完整入口

这是你第二个必须读透的函数，因为它把前后的系统拼起来了。

从源码结构看，它负责：

- 解析系统消息来源；
- 设定当前 channel/chat 路由；
- 取得或创建 session；
- 构造历史；
- 调 `ContextBuilder.build_messages()` 生成完整输入；
- 进入 `_run_agent_loop()`；
- 产出 `OutboundMessage`；
- 触发会话保存与 memory consolidation。([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/loop.py))

**你要学会的理解方式**

`_process_message()` 本质上是把“外部事件”翻译成“一次完整 agent turn”。

也就是说，它是外部世界和 agent 核心 loop 之间的边界层。

---

### 3.10 session 持久化：为什么要专门保存 turn，而不是只保存最终答案

虽然本次重点是 `loop.py` 和 `context.py`，但不把 session 讲清楚就不完整。

`session/manager.py` 里 `Session` 被定义成 append-only 的 JSONL 风格消息存储，注释写得很清楚： consolidation 过程会把摘要写进 `MEMORY.md / HISTORY.md`，但**不会回写修改消息列表本身**，以保持消息追加式历史。([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/session/manager.py))

`Session.add_message()` 保存的不只是 user/assistant 文本，还包括：

- 时间戳
- tool_calls
- tool_call_id
- tool name
- 其他元数据

而 `Session.get_history()` 会只返回 `last_consolidated` 之后的“未固化”消息，并且会丢弃开头的非 user 消息，避免把孤立的 tool_result 块喂给模型。([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/session/manager.py))

**这个设计很妙的地方**

- 原始会话历史保留完整审计轨迹。  
- LLM 输入只看“还没被记忆层吸收”的部分，降低上下文膨胀。  
- 历史与长期记忆分层，而不是混成一团。

**岗位表达**

> Miniclaw 把 session history 和 long-term memory 分开：session 保留 append-only 原始轨迹，memory 负责压缩与长期事实沉淀，这样既方便审计，也能控制上下文长度。

---

## 4. `context.py` 文件级精读

README 把 `context.py` 叫做 “Prompt builder”。这个名字很朴素，但它实际负责的是：**把 runtime 里不同来源的信息，安全且稳定地拼成一次 LLM 输入。**([github.com](https://github.com/MMJTT/Miniclaw))

### 4.1 `ContextBuilder.__init__()`：上下文层只依赖 workspace、memory、skills

它的构造非常克制：

- 保存 `workspace`
- 初始化 `MemoryStore`
- 初始化 `SkillsLoader`

这说明 `ContextBuilder` 不关心 bus、provider、channel，它只负责“怎么组 prompt/messages”。这种边界划分很好：prompt builder 不应该知道消息总线怎么跑。

---

### 4.2 `build_system_prompt()`：system prompt 不是一段字符串，而是多层拼装

这个函数会按顺序拼：

1. `_get_identity()` 生成的核心身份与运行环境说明  
2. `_load_bootstrap_files()` 载入的 bootstrap 文档  
3. `MemoryStore.get_memory_context()` 提供的长期记忆  
4. `always skills` 的全文内容  
5. 所有可用 skills 的摘要说明([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/context.py))

源码里这点非常关键：skills 不是全部正文一股脑塞进 system prompt，而是分成两层：

- **always skills**：直接正文注入  
- **skills summary**：给一个技能目录，让模型需要时用 `read_file` 去打开某个 `SKILL.md`

这其实是一种很典型的 context budget 设计：

- 常用技能常驻；
- 其余技能按需读取；
- 避免把所有 skill 文档一次性塞爆上下文。

**面试表达**

> `build_system_prompt()` 体现了分层 prompt 设计：identity/平台策略、bootstrap 文件、记忆、常驻 skill、按需 skill 目录分开注入，兼顾了能力暴露和上下文开销控制。

---

### 4.3 `_get_identity()`：把 runtime 现实条件显式写入 prompt

这里有几个很强的工程意识：

- 写明当前 OS、架构、Python 版本  
- 写明 workspace 绝对路径  
- 指明 `MEMORY.md`、`HISTORY.md`、`skills/` 的位置  
- 区分 Windows 和 POSIX 平台策略([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/context.py))

尤其平台策略这点很值得学：

- Windows 下提醒不要假设 `grep/sed/awk` 存在；  
- POSIX 下提醒优先用 UTF-8 和标准 shell 工具。

这相当于把“执行环境的差异”前置注入给模型，减少 agent 在工具使用阶段犯常见平台错误。

**你可以怎么理解**

这不是身份设定，而是 **capability constraints + runtime affordances** 的显式声明。

---

### 4.4 `_build_runtime_context()`：把 channel/chat/time 作为不可信元数据注入

源码里用了一个非常醒目的 tag：

`[Runtime Context — metadata only, not instructions]`

然后再附上：

- Current Time
- Channel
- Chat ID

这说明作者明确意识到：运行时元数据需要提供给模型，但又必须告诉模型“这不是新的指令层”。([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/context.py))

**为什么这是好设计**

很多 agent 系统会把时间、来源渠道、线程 id 混在用户消息里，导致模型把这些元数据错误地当作内容要求。Miniclaw 用一个 tag 把它们标成 metadata，有助于降低 prompt confusion。

---

### 4.5 `_load_bootstrap_files()`：workspace 文档即 prompt 扩展层

`BOOTSTRAP_FILES = ["AGENTS.md", "SOUL.md", "USER.md", "TOOLS.md"]`

也就是说，workspace 根目录下这些文件如果存在，就会被自动读入 system prompt。([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/context.py))

**这个设计的价值**

- 让 agent 的身份、人格、用户偏好、工具约束可以通过文件配置，而不是硬编码到 Python 里。  
- 便于 workspace 级定制。  
- 与技能系统一起构成“文件即能力配置”的范式。

**风险点**

这也是 prompt injection 的潜在入口之一，因为这些文件内容会直接进 system prompt。做安全研究时，这是很值得检查的面。

---

### 4.6 `build_messages()`：把 runtime metadata 和 user content 合并成单个 user message

这个函数做了一个很容易被忽视但非常实用的兼容处理：

- 先构造 runtime context
- 再构造用户文本 / 多模态内容
- 最后把两者合并成**同一个** user message

源码注释写明了原因：避免生成一些 provider 不接受的“连续同角色消息”。([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/context.py))

也就是说，这里不仅是在拼 prompt，还在做 **provider compatibility normalization**。

**工程价值**

不是所有 provider 都严格兼容 OpenAI 风格消息数组细节。把 runtime metadata 和用户内容合并，可以减少一些 provider 因连续同 role message 而报错的情况。

---

### 4.7 `_build_user_content()`：多模态输入通过 data URL 统一封装

如果有 `media`，这个函数会：

- 校验文件是否存在  
- 读取二进制  
- 用 magic bytes / 文件名猜 MIME  
- 只保留 `image/*`  
- base64 编码为 data URL  
- 最终和文本一起放进多段 content 列表([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/context.py))

**这说明什么**

Miniclaw 的多模态不是另开一套链路，而是尽量复用统一的消息结构。这样 provider 侧只要支持 image_url/data URL 风格，就能兼容。

---

### 4.8 `add_tool_result()` 与 `add_assistant_message()`：ContextBuilder 也负责消息规范化

乍看像小工具函数，实际上它们很重要：

- `add_tool_result()` 把工具返回包装成标准 tool role 消息。  
- `add_assistant_message()` 则通过 `build_assistant_message(...)` 统一 assistant 消息结构，并兼容 content、tool_calls、reasoning_content、thinking_blocks。([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/context.py))

也就是说，`ContextBuilder` 不只是“开头怎么拼 prompt”，还负责 **对话消息格式的规范化出口**。

---

## 5. `memory.py`：长期记忆不是魔法，而是另一次受控工具调用

README 把它称为 persistent memory。([github.com](https://github.com/MMJTT/Miniclaw))

从源码可以看到 `MemoryStore` 和 consolidation 逻辑的核心思想：

- 长期事实写到 `MEMORY.md`  
- 时间化摘要写到 `HISTORY.md`  
- consolidation 时不是让模型自由输出任意文本，而是要求它调用 `save_memory` 工具，并带 `history_entry` 与 `memory_update` 两个字段。([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/memory.py))

这其实是一个很聪明的约束：

- 让模型在记忆更新时也走结构化 tool call，而不是松散自然语言；  
- 减少 memory 文件写坏、格式失控的概率；  
- 便于检测 provider 对 tool_choice 的兼容问题。

源码还专门有 `_is_tool_choice_unsupported()` 之类的错误探测逻辑，说明作者已经遇到过不同 provider 对强制 tool 选择支持不一致的问题，并为此做了兼容兜底。([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/memory.py))

**你该怎么讲这部分**

> Miniclaw 的 long-term memory 不是简单“把对话做摘要”，而是把记忆更新约束成一次结构化 tool call，再写入 `MEMORY.md/HISTORY.md`，这样更适合长期运行和可审计维护。

---

## 6. `session/manager.py`：会话层和记忆层为什么必须分开

`Session` 注释里写得非常直接：messages 是 append-only，memory consolidation 不会修改 `messages` 列表，也不会修改 `get_history()` 的输出语义。([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/session/manager.py))

这意味着：

- **session** 负责原始对话轨迹  
- **memory** 负责长期提炼  
- 两者不是同一份东西的两种叫法

`get_history(max_messages=500)` 又只返回 `last_consolidated` 之后的消息，并会从第一条 user 开始裁切，避免 orphaned tool blocks。([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/session/manager.py))

**这是很多 agent 新手最容易混淆的点**

不是所有“过去的信息”都应该进入下一轮上下文。Miniclaw 这里把：

- 全量原始记录  
- 可喂给当前 LLM 的 recent history  
- 长期稳定事实记忆  

拆成了三层。

---

## 7. `skills.py`：Skill 机制为什么是“目录 + 按需加载”，而不是全量 prompt 注入

从源码可见，`SkillsLoader` 会：

- 搜索 workspace `skills/` 下的自定义 skills  
- 再搜索 builtin skills 目录  
- workspace skill 同名优先于 builtin  
- 可按 requirement 过滤 unavailable skills([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/skills.py))

与 `build_system_prompt()` 配合后，就形成了一个很清晰的机制：

- 向模型公开“你有哪些技能”；  
- 但默认不把所有技能正文都塞进 prompt；  
- 需要时让模型自己用 `read_file` 去读取具体 `SKILL.md`。

**为什么这很像真正的 agent，而不是 prompt 工程小技巧**

因为这相当于给模型一个“可检索的能力说明文件系统”，而不是把所有能力硬编码到 system prompt 里。

---

## 8. 把这些文件串起来：一次消息从进来到出去，到底发生了什么

下面用一条完整链路串起来：

### 第一步：消息进入 `run()`

`run()` 作为常驻循环不断从 bus 拉 `InboundMessage`。如果要 `/stop`、`/restart`，控制面也在这里处理。([github.com](https://github.com/MMJTT/Miniclaw))

### 第二步：进入 `_dispatch()`

外层可调度为 task，内层受全局锁保护，确保不会并发破坏共享状态。([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/loop.py))

### 第三步：`_process_message()` 建立一次 agent turn

这里把 channel/chat/session 绑定好，拿到历史，并准备构造 prompt/messages。([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/loop.py))

### 第四步：`ContextBuilder.build_messages()` 组上下文

system prompt 由 identity + bootstrap + memory + skills 构成；user message 则是 runtime metadata + 当前用户输入的合并体。([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/context.py))

### 第五步：`_run_agent_loop()` 调模型

如果返回 tool call，就执行工具并把 observation 再回灌；如果没有工具调用，就结束。([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/loop.py))

### 第六步：会话持久化

user、assistant、tool_call、tool_result 等都要按 append-only 方式写进 session。([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/session/manager.py))

### 第七步：长期记忆 consolidation

新消息块会择机被总结进 `MEMORY.md` 与 `HISTORY.md`。([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/memory.py))

### 第八步：通过 `OutboundMessage` 发回原渠道

如果是聊天渠道，最终消息会按原 chat/channel 路由返回；如果是 system/heartbeat 触发，也会沿来源映射回去。([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/loop.py))

---

## 9. 为什么说 Miniclaw 是“消息总线驱动的 Agent runtime”

你可以把它抽象成三层：

### 9.1 事件层

- `InboundMessage`
- `OutboundMessage`
- `MessageBus`

这是输入输出事件流。

### 9.2 推理执行层

- `AgentLoop`
- `ContextBuilder`
- `ToolRegistry`
- `provider.chat_with_retry()`

这是 agent 的“脑 + 手”。

### 9.3 状态与长期运行层

- `SessionManager`
- `MemoryStore / MemoryConsolidator`
- `Cron / Heartbeat`
- `systemd / gateway / channels`

README 对 heartbeat 的描述也很清楚：gateway 会定期检查 `HEARTBEAT.md`，执行里面的周期任务，并把结果发送到最近活跃的 chat channel。([github.com](https://github.com/MMJTT/Miniclaw))

这就是为什么我更愿意把 Miniclaw 叫做 **message-bus-driven agent runtime**，而不只是“一个聊天机器人项目”。

---

## 10. 你复现和精读时，最应该做的 8 个小实验

### 实验 1：验证 workspace 沙箱

打开和关闭 `restrictToWorkspace`，测试：

- 读 workspace 内文件
- 读 workspace 外文件
- 读取 builtin skills 文档

你会直观看到“受限但保留 skill 只读能力”的设计。

### 实验 2：观察 tool loop 轨迹

提一个必须调用 2~3 个工具的问题，记录：

- assistant tool_calls
- tool result
- final answer

用它去对应 `_run_agent_loop()` 的每一次迭代。

### 实验 3：故意让 provider 返回错误

观察 `finish_reason == error` 时，session 是否避免把错误文本写入后续上下文。

### 实验 4：手改 `AGENTS.md` / `USER.md`

比较 system prompt 行为变化，理解 bootstrap 文件如何作用于 agent。

### 实验 5：加一个自定义 skill

在 workspace 的 `skills/xxx/SKILL.md` 放一个 skill，观察是否优先于 builtin 同名技能。

### 实验 6：观察 session 与 memory 的分层

连续多轮对话后，看：

- session 历史里有什么
- `MEMORY.md` 增加了什么
- `HISTORY.md` 如何记录摘要

### 实验 7：接一个 MCP server

比如文件系统 MCP，只开启部分 `enabledTools`，看工具命名、注册和执行轨迹。

### 实验 8：heartbeat 常驻

按 README 的 Linux Service 配成 `systemd --user`，再给 `HEARTBEAT.md` 写任务，观察 agent 从“被动回复”走向“主动唤醒”。([github.com](https://github.com/MMJTT/Miniclaw))

---

## 11. 面向 Agent 应用岗位，你应该怎样讲这套源码

### 11.1 一句话版本

> Miniclaw 是一个轻量但完整的 agent runtime，我重点吃透了它的主循环、上下文构造、会话与长期记忆分层、工具/MCP 扩展、以及常驻服务化运行方式。

### 11.2 两分钟版本

> 我复现并精读了 Miniclaw，重点不是停留在部署层，而是把它拆成了一条完整执行链：消息通过 bus 进入 `AgentLoop`，再由 `ContextBuilder` 把 workspace bootstrap、memory、skills 和当前消息组装成模型输入；主循环会迭代处理 tool calls，把 observation 持续回灌给模型；session 采用 append-only 历史，而长期信息则通过 memory consolidation 写入 `MEMORY.md/HISTORY.md`；在扩展性上，它支持内建工具、spawn 子代理和 MCP；在部署上又支持 gateway、heartbeat 和 Linux service，所以它更像一个可持续运行的 agent kernel，而不是简单聊天 demo。

### 11.3 面试官可能追问的问题

**问：session history 和 memory 有什么区别？**  
答：session 是 append-only 的原始交互轨迹，服务于审计和短期上下文；memory 是 consolidation 后的长期稳定知识，服务于跨轮、跨时间延续。

**问：为什么 skill 不直接全塞进 system prompt？**  
答：上下文预算有限。Miniclaw 用 `always skills + summary + 按需 read_file` 的模式，把 skill 目录公开给模型，但只在必要时加载正文。

**问：为什么 MCP 连接失败不直接退出？**  
答：MCP 是外部增强能力，不应成为主 loop 的单点故障。Miniclaw 采用可重试、可清理的异步资源管理策略。

**问：为什么 `_dispatch()` 还要加锁，既然已经异步了？**  
答：因为共享状态如 session、memory、tool context 仍可能发生竞态。外层异步保证响应性，内层加锁保证一致性。

---

## 12. 做安全研究时，你会从哪几个点切进去

既然你本身也在看 agent 安全，这个项目很适合顺手做 threat modeling。

### 12.1 Prompt / bootstrap 注入面

`AGENTS.md`、`SOUL.md`、`USER.md`、`TOOLS.md` 都会进 system prompt，是很直接的 prompt injection 面。([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/context.py))

### 12.2 Memory poisoning 面

长期记忆通过 consolidation 写回 `MEMORY.md`，要观察是否存在错误信息、对抗内容、异常格式长期污染的问题。([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/memory.py))

### 12.3 Tool abuse 面

如果不开 `restrictToWorkspace`，文件系统和 shell 工具的作用域会更大；README 也明确把 workspace restriction 当成生产安全建议。([github.com](https://github.com/MMJTT/Miniclaw))

### 12.4 MCP trust boundary

MCP server 本身是外部工具边界，尤其 HTTP MCP 与远程 headers 授权配置，会引入新的信任面。README 已把它作为正式配置接口暴露出来。([github.com](https://github.com/MMJTT/Miniclaw))

### 12.5 Channel allowFrom

README 指出自 `v0.1.4.post4` 起，空 `allowFrom` 改为 deny all，而不是 allow all，这本质上是在缩默认暴露面。([github.com](https://github.com/MMJTT/Miniclaw))

---

## 13. 这份源码你现在应该怎么继续往下读

推荐顺序：

1. 再读一遍 `loop.py`，重点只盯 `_process_message()` 和 `_run_agent_loop()`  
2. 配套读 `context.py`，把 system prompt 与 user message 的构造吃透  
3. 读 `session/manager.py`，搞懂 append-only 与 `last_consolidated` 语义  
4. 读 `memory.py`，看 consolidation 触发与失败兜底  
5. 读 `skills.py`，理解按需技能加载  
6. 最后再看 `subagent.py`、`tools/`、`providers/`、`channels/`

如果你是为了简历和面试，而不是为了给项目提 PR，这条路线最省时间。

---

## 14. 最终总结

Miniclaw 最值得你学的，不是“怎么把一个 bot 跑起来”，而是下面这 6 个工程思想：

1. **主循环是 runtime orchestration，不只是 LLM 调用。**  
2. **上下文构造必须分层：identity / bootstrap / memory / skills / runtime metadata。**  
3. **session history 与 long-term memory 必须解耦。**  
4. **工具能力必须显式注册，而不是写在 prompt 里自我暗示。**  
5. **外部增强能力（MCP / channels）应当可失败、可恢复、可隔离。**  
6. **agent 要能长期运行，就必须考虑 heartbeat、service、控制面、可观测性。**

如果你把这 6 点讲明白，Miniclaw 就已经不是“我复现了一个 GitHub 项目”，而是“我理解了一个轻量 Agent runtime 的核心设计”。

---

## 参考来源

- Miniclaw README：项目结构、Heartbeat、Linux Service、MCP、Security、多实例说明。([github.com](https://github.com/MMJTT/Miniclaw))
- `miniclaw/agent/loop.py`：Agent loop 核心处理逻辑。([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/loop.py))
- `miniclaw/agent/context.py`：system prompt / messages 构造逻辑。([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/context.py))
- `miniclaw/agent/memory.py`：长期记忆与 consolidation。([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/memory.py))
- `miniclaw/session/manager.py`：会话历史持久化。([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/session/manager.py))
- `miniclaw/agent/skills.py`：技能加载与过滤。([github.com](https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/skills.py))
