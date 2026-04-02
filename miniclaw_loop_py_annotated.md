# Miniclaw `agent/loop.py` 逐段拆解源码批注文档

> 基于 MMJTT/Miniclaw 当前主分支 `miniclaw/agent/loop.py` 的结构进行精读整理。
> 本文不只是“解释代码做了什么”，而是同时回答：
>
> 1. 这一段在 **Agent runtime** 里扮演什么角色；
> 2. 它和 `context.py / memory.py / session / tools / channels / provider` 如何配合；
> 3. 为什么要这样设计；
> 4. 你在复现、二改、面试讲解时应该抓住什么重点。

---

## 一、先给结论：`loop.py` 在 Miniclaw 中到底是什么

如果只读一个文件来理解 Miniclaw，最值得读的就是 `miniclaw/agent/loop.py`。

它本质上是 **Agent 的运行时编排器（runtime orchestrator）**，负责把下面这些东西串起来：

- **输入**：来自 CLI / Telegram / Feishu / system / cron 的 `InboundMessage`
- **会话状态**：`SessionManager`
- **上下文拼装**：`ContextBuilder`
- **推理内核**：`LLMProvider`
- **动作空间**：`ToolRegistry` 及各类内置工具
- **扩展工具生态**：MCP servers
- **长期运行保障**：任务调度、消息分发、停止/重启、memory consolidate
- **输出**：`OutboundMessage`

所以，`loop.py` 不是普通意义上的“聊天循环”，而是一个轻量版 **agent kernel**。

你可以把它抽象成下面这个链路：

```text
InboundMessage
   ↓
Session / Memory / Context
   ↓
provider.chat_with_retry(...)
   ↓
是否返回 tool calls?
   ├─ 否：生成最终回答
   └─ 是：执行工具 → 把结果回填 messages → 继续推理
   ↓
_save_turn() 持久化
   ↓
OutboundMessage
```

---

## 二、阅读前先建立“七段式心智图”

你提到希望把 `loop.py` 拆成七个小节。这个拆法非常合理，因为当前 `loop.py` 的逻辑几乎就能稳定投影成这七个主题：

1. **构造函数**：把 Agent runtime 的依赖图搭起来
2. **tool 注册**：定义这个 Agent 能做什么
3. **MCP 连接**：把外部工具生态接到本地 runtime
4. **dispatch**：把消息路由到真正的处理流程
5. **run loop**：消息消费、并发任务、停止/重启控制
6. **session 持久化 + memory consolidate**：让 Agent 不是一次性回答，而是可持续运行
7. **progress streaming**：让用户感知“它在做什么”，提升交互体验

除此之外，建议额外补看两个辅助函数：

- `_strip_think()`：模型思维内容清洗
- `_tool_hint()`：把复杂 tool calls 压缩成用户能看懂的短提示

---

## 三、文件级总览：类、方法、执行顺序

`loop.py` 的核心类是 `AgentLoop`。主方法大致如下：

- `__init__`
- `_register_default_tools`
- `_connect_mcp`
- `_set_tool_context`
- `_strip_think`
- `_tool_hint`
- `_run_agent_loop`
- `run`
- `_handle_stop`
- `_handle_restart`
- `_dispatch`
- `close_mcp`
- `stop`
- `_process_message`
- `_save_turn`
- `process_direct`

其中最关键的四个方法是：

- `__init__`：建立运行时依赖
- `_run_agent_loop`：真正的 LLM ↔ tools 推理循环
- `_process_message`：单轮消息处理总入口
- `_save_turn`：把结果安全写回 session

如果你只想抓主线，阅读顺序建议是：

```text
__init__
→ _register_default_tools
→ _run_agent_loop
→ _process_message
→ _save_turn
→ run / _dispatch / _handle_stop / _handle_restart
→ _connect_mcp / process_direct
```

---

# 第一部分：构造函数 `__init__`

## 1.1 代码职责

构造函数不是“简单保存参数”，而是在做三件事：

1. 建立 **基础依赖**：bus、provider、workspace、sessions、context
2. 建立 **动作系统**：tools、subagents、cron、MCP 状态
3. 建立 **长期运行机制**：active tasks、processing lock、memory consolidator

换句话说，`__init__` 的真正任务是：

> 把一个“可运行的 Agent runtime”所需要的全部部件装配起来。

## 1.2 关键字段逐个解释

### `self.bus`

消息总线。所有输入从这里来，所有输出也回到这里。

这意味着 Agent 核心并不依赖某个具体平台。Telegram、CLI、Feishu 只是上游/下游接口，核心层只认 bus 事件。

### `self.provider`

模型调用抽象层。

`AgentLoop` 不直接写死 OpenAI / Claude / Gemini 的 SDK，而是通过 provider 接口进行统一调用。这样做的价值是：

- 便于切换模型
- 便于统一处理工具调用格式
- 便于统一做 retry、错误兜底、thinking content 适配

### `self.workspace`

Agent 的工作目录，也是文件工具和 shell 工具的默认作用域。

这说明 Miniclaw 的 Agent 不是纯对话式，而是带“工作区语义”的：它默认面向真实任务执行，而不只是闲聊。

### `self.context = ContextBuilder(workspace)`

上下文构造器。

这里体现出一个重要设计：

- `loop.py` 负责 **流程编排**
- `context.py` 负责 **prompt / message 结构构造**

这是一种非常好的解耦。否则 loop 很容易变成“既写业务流程，又写 prompt 拼接”的大杂烩。

### `self.sessions = SessionManager(workspace)`

会话状态管理器。

这里要特别注意：session 不是 memory 的替代品，而是 **推理轨迹 + 对话历史** 的直接存储层。memory consolidate 是在 session 基础上再做压缩与长期保留。

### `self.tools = ToolRegistry()`

动作空间注册表。

你可以把它理解成：

- provider 负责“想”
- tool registry 负责“能做什么”

LLM 返回的 tool calls 只有在 registry 中存在且可执行，才能真正转化为 Agent 行为。

### `self.subagents = SubagentManager(...)`

子代理管理器。

这说明 Miniclaw 的设计并不把“单一主代理”当成终点，而是预留了任务拆分、后台执行、spawn 子任务的能力。

对 Agent 应用岗位来说，这是非常值得讲的一点：

> Miniclaw 不是单轮 chat wrapper，而是支持 delegation 的 lightweight agent runtime。

### `self._mcp_servers / _mcp_stack / _mcp_connected / _mcp_connecting`

这一组字段组成了 MCP 生命周期管理状态机。

MCP 工具不是静态 Python tool，而是外部 server 动态接入，因此需要：

- 懒连接
- 连接状态跟踪
- 失败回滚
- 统一关闭

### `self._active_tasks`

记录每个 session 当前活跃的 asyncio task 列表。

这为 `/stop` 命令提供了基础，也说明 Miniclaw 在运行时层面考虑了“任务可取消性”。

### `self._processing_lock`

全局串行锁。

这一点很关键。尽管 `run()` 中会为每条消息创建 task，但 `_dispatch()` 又把真正处理放进一个全局 lock 里。说明当前设计是：

- 在消息接收层面保留并发壳子
- 在核心处理层面保持串行一致性

这是一种偏保守、但更稳定的设计。

### `self.memory_consolidator = MemoryConsolidator(...)`

这是当前 Miniclaw 非常重要的一层：

- 它把 `session history` 与 `long-term memory` 连接起来
- 它需要 provider（因为 consolidate 常常也要借助 LLM）
- 它需要 `build_messages` 和 `get_tool_definitions`，说明 consolidate 不是简单裁剪文本，而是和主推理上下文机制保持一致

## 1.3 为什么构造函数里不直接做 MCP 连接

注意：`__init__` 只保存 MCP 参数，不在初始化阶段真正连接；真正连接发生在 `run()` 或 `process_direct()` 里调用 `_connect_mcp()` 时。

这是一个典型的 **lazy initialization** 设计，原因有三个：

1. 启动更快
2. 某些 MCP server 可能不可用，不应阻塞整个 Agent 实例创建
3. CLI / 测试 / direct mode 未必每次都需要立即连接所有 MCP

## 1.4 面试里怎么讲

你可以这样表达：

> `AgentLoop.__init__` 不是简单注入依赖，而是在组装一个完整的 agent runtime：它把消息总线、LLM provider、上下文构造器、会话管理器、工具注册表、子代理管理器、MCP 生命周期状态以及 memory consolidator 统一挂到一个中心调度器上。这个设计让 Miniclaw 的主循环本身非常清晰，后续扩展 provider、tools、channels 时都不需要改动主流程框架。

## 1.5 建议你自己做的验证实验

1. 打印 `self.tools.get_definitions()`，观察默认工具集合
2. 不配置 MCP 启动，确认 Agent 正常工作
3. 配一个错误的 MCP 地址，确认实例仍能启动，只在连接阶段报错
4. 打开 `restrict_to_workspace=True`，验证文件工具访问范围是否收紧

---

# 第二部分：tool 注册 `_register_default_tools`

## 2.1 代码职责

这一段决定 **Agent 的默认能力边界**。

换句话说，模型是否能“做事”，本质不取决于 prompt，而取决于这里注册了什么工具。

## 2.2 注册顺序与能力谱系

当前默认注册的工具大致包括：

1. **文件工具**
   - `ReadFileTool`
   - `WriteFileTool`
   - `EditFileTool`
   - `ListDirTool`

2. **执行工具**
   - `ExecTool`

3. **Web 工具**
   - `WebSearchTool`
   - `WebFetchTool`

4. **消息工具**
   - `MessageTool`

5. **任务拆分工具**
   - `SpawnTool`

6. **调度工具**
   - `CronTool`（仅当 `cron_service` 存在时）

这套默认组合其实已经很像一个完整 Agent：

- 能读写环境
- 能执行命令
- 能联网
- 能发消息
- 能派生子任务
- 能创建定时任务

## 2.3 `allowed_dir` 与最小权限思路

```python
allowed_dir = self.workspace if self.restrict_to_workspace else None
```

这个设计的含义是：

- 当启用限制时，文件系统访问被收紧到 workspace
- 当不启用限制时，能力更强，但风险也更高

这说明 Miniclaw 默认并不是“无限制代码代理”，而是在工程上显式考虑了 **安全边界**。

## 2.4 `extra_read = [BUILTIN_SKILLS_DIR]` 的意义

这是当前版本里一个很值得注意的细节。

当启用了 workspace 限制时，`ReadFileTool` 仍然允许额外读取 `BUILTIN_SKILLS_DIR`。这说明：

- skills 目录并不一定在 workspace 内
- 但 Agent 运行时又需要读取 bundled skills
- 所以单纯限制 workspace 会误伤技能系统

于是作者做了一个很实用的折中：

> 写权限仍收紧在 workspace，但某些只读系统目录被白名单放行。

这是工程里常见的“最小权限 + 必要例外”。

## 2.5 为什么 `MessageTool` 要传 `send_callback=self.bus.publish_outbound`

这说明 message tool 本质上并不是直接依赖某个平台 SDK，而是把“发送消息”再抽象回 bus 层。

好处是：

- tool 层不关心 Telegram/Discord/CLI 的差异
- 发送动作仍走统一出站通道
- 更方便做拦截、日志、统一格式化

## 2.6 为什么 `SpawnTool` 只拿 `SubagentManager`

因为 spawn 的核心不是“直接产生另一个循环”，而是通过一个受控 manager 去创建和管理子任务。

这意味着：

- 子代理创建受统一入口控制
- 可以按 session 取消
- 可以共享 provider / workspace / bus 等公共资源

## 2.7 为什么 `CronTool` 是条件注册

因为不是所有 Miniclaw 实例都需要调度服务。把它做成条件注册意味着：

- 主循环不依赖 cron 才能运行
- 调度能力是可选增强而不是硬依赖
- 便于轻量部署

## 2.8 这一节的核心思想

这一段最值得你学的不是“注册了哪些类”，而是：

> `ToolRegistry` 定义了 Agent 的 action space，而 Miniclaw 通过显式注册而不是隐式反射，把这个动作空间做成了安全、可控、可扩展的工程对象。

## 2.9 面试表达模板

> Miniclaw 的 tool system 不是把任意 Python 函数暴露给模型，而是用 `ToolRegistry` 做显式注册。默认能力覆盖文件、shell、web、message、spawn、cron 等高频 agent action。尤其值得注意的是访问边界控制：例如启用 workspace 限制时，文件工具收敛到指定目录，但又对白名单技能目录保留只读权限，这是一个典型的最小权限工程设计。

## 2.10 建议实验

1. 注释掉 `ExecTool`，观察 Agent 会如何退化
2. 自己新增一个 `SystemInfoTool`，注册后观察 LLM 是否会主动调用
3. 打开 workspace 限制，尝试读取外部目录，确认是否被拒绝
4. 打印 `tools.get_definitions()`，理解最终暴露给 LLM 的 schema

---

# 第三部分：MCP 连接 `_connect_mcp`

## 3.1 代码职责

`_connect_mcp()` 的任务不是“执行某个工具”，而是把 **外部工具生态** 动态接入当前 Agent。

这代表 Miniclaw 的工具系统有两层：

- **内置 Python tools**：启动时本地注册
- **外部 MCP tools**：运行时动态连接后注册

## 3.2 关键状态位

### `_mcp_connected`

表示是否已经成功连接过。

### `_mcp_connecting`

防止重复并发连接。

### `_mcp_stack: AsyncExitStack`

用于统一管理 MCP 连接生命周期。

`AsyncExitStack` 是这段代码非常专业的一个点。因为 MCP 连接可能涉及多个异步资源，统一压进 exit stack 后，关闭时只要 `aclose()` 一次即可完成资源回收。

## 3.3 为什么这是 one-time, lazy connect

函数 docstring 已经写明：

> one-time, lazy

含义是：

- **one-time**：成功后不重复建立连接
- **lazy**：等真正运行时再建立，而不是构造时就做

这是典型 runtime 设计，尤其适合：

- MCP server 比较慢
- 有些 server 不是每次都会用到
- 某些 server 临时故障不应拖垮主进程初始化

## 3.4 错误处理逻辑很有代表性

失败时它没有让 Agent 崩掉，而是：

1. 记录错误日志
2. 尝试关闭已经打开的 stack
3. 把 `_mcp_stack` 置空
4. 保留后续重试机会

这说明作者把 MCP 看成 **增强能力**，不是主循环的单点依赖。

## 3.5 为什么 `except BaseException` 值得注意

当前版本这里用的是 `BaseException`，比 `Exception` 更宽。

这通常意味着作者在和某些第三方异步库交互时，遇到过更复杂的异常类型，希望最大程度确保 cleanup 路径能够走到。这是偏“工程稳妥型”的写法。

## 3.6 `close_mcp()` 与 `_connect_mcp()` 的配对关系

后面还有：

- `_connect_mcp()`：建立和持有资源
- `close_mcp()`：统一释放资源

这是标准资源生命周期闭环。

## 3.7 面试怎么讲

> Miniclaw 的 MCP 集成不是把外部 server 直接硬编码进主循环，而是把 MCP 看成一类延迟挂载的工具源。`_connect_mcp()` 通过 `AsyncExitStack` 管理多个异步连接的生命周期，连接失败不会导致主 Agent 崩溃，而是记录错误并保留后续重试能力。这种设计说明它把 MCP 当作增强型 capability，而不是系统启动的硬前置条件。

## 3.8 建议实验

1. 配一个能用的 MCP server，观察启动时并不会立刻全量报日志，首次运行时才连接
2. 故意把 MCP 配错，观察主循环是否仍然存活
3. 手动调用 `close_mcp()`，验证连接释放后再 direct process 是否可重连

---

# 第四部分：dispatch `_dispatch`

## 4.1 代码职责

`_dispatch()` 是消息从“异步任务壳子”进入“实际业务处理”的网关。

它的角色是：

1. 加锁，避免并发处理冲突
2. 调用 `_process_message()`
3. 统一做出站消息发送
4. 统一处理取消和异常

所以它是一个典型的 **control wrapper**。

## 4.2 为什么 `run()` 已经 `create_task` 了，这里还要加锁

这是理解 Miniclaw runtime 的关键点之一。

`run()` 里对普通消息做：

```python
task = asyncio.create_task(self._dispatch(msg))
```

看起来像并发处理，但 `_dispatch()` 里又：

```python
async with self._processing_lock:
```

这意味着当前系统策略是：

- **接收层** 尽量不阻塞，消息先入任务队列
- **核心执行层** 串行化，避免多个 session/工具/状态同时改写共享对象

这是一种“外层并发、内层串行”的稳健策略。

## 4.3 为什么 `response is None` 时 CLI 还要补发空消息

```python
elif msg.channel == "cli":
    publish_outbound(content="")
```

这是一个很工程化的小细节。

有些场景下，`_process_message()` 会返回 `None`，例如该轮已经通过 `MessageTool` 发出了真正消息，不应该再重复回复。但在 CLI 环境里，如果完全不返回任何东西，用户可能误以为程序卡住，所以这里补一个空的 outbound 作为流程完成信号。

这就是典型的“不同 channel 对交互反馈的要求不同”。

## 4.4 错误路径设计

- `CancelledError`：只记录日志，然后继续抛出，保持任务取消语义
- 普通异常：统一日志 + 给用户发送兜底错误消息

这是很标准的异步服务写法。

## 4.5 面试表达

> `_dispatch()` 相当于 Miniclaw 的消息执行包装层。虽然外层为每条消息创建 asyncio task 以保持响应性，但实际处理放在全局锁内，避免多个任务同时修改 session、tool context、memory 状态导致竞态问题。它还负责统一的异常兜底与 channel 适配反馈，是运行时稳定性的重要一层。

## 4.6 建议实验

1. 模拟两个消息连续到达，观察日志顺序是否仍近似串行
2. 让某个工具抛异常，观察是否能收到统一错误消息
3. 手工触发 `CancelledError`，观察 stop 后日志输出

---

# 第五部分：run loop `run`

## 5.1 代码职责

`run()` 是真正的主事件循环。它做的不是 LLM 推理，而是 **消息消费与任务调度**。

核心步骤：

1. 标记 `_running = True`
2. 尝试连接 MCP
3. 持续从 bus 消费 inbound message
4. 识别控制命令 `/stop`、`/restart`
5. 普通消息交给 `_dispatch()` 异步处理

## 5.2 为什么 `consume_inbound()` 要包 `wait_for(..., timeout=1.0)`

原因是：

- 避免永久阻塞在队列读取上
- 让 while 循环能周期性检查 `_running`
- 提高 stop/restart 等控制逻辑的可响应性

如果没有超时，某些关闭场景可能会卡在等待消息上。

## 5.3 异常处理为什么只 warning 后继续

```python
except Exception as e:
    logger.warning(...)
    continue
```

这说明 bus 消费异常被视为“可恢复错误”，而不是需要让整个 Agent 退出的致命错误。

这和服务型 Agent 的思路一致：

> 长跑进程应该尽量自愈，而不是因为一次读消息失败就退出。

## 5.4 `/stop` 与 `/restart` 是控制面，不是普通业务消息

这里体现了一个很清晰的区分：

- 普通自然语言请求 → 进入 Agent 推理流程
- 控制命令 → 直接由 runtime 自己处理

这很重要，因为 stop/restart 不应该依赖模型理解。如果靠 LLM 去“解释用户是不是想停掉任务”，那可靠性会很差。

## 5.5 `_active_tasks` 的作用

每当创建 `_dispatch()` task，就把它挂到 `self._active_tasks[msg.session_key]` 下。

这样 `/stop` 可以按 session 粒度取消当前所有任务，并进一步取消对应 subagent。

这说明 Miniclaw 的任务管理是 **session-scoped** 的，而不是全局一锅端。

## 5.6 `_handle_stop()` 的细节

它会做三步：

1. 从 `_active_tasks` 里拿出当前 session 的任务并取消
2. `await` 这些任务，确保真正结束
3. 调用 `subagents.cancel_by_session()` 取消子代理

这比单纯 `task.cancel()` 更完整，因为它等待收尾，不让后台任务继续泄漏。

## 5.7 `_handle_restart()` 的意义

它不是重建某个 Python 对象，而是：

- 先发一条 `Restarting...`
- 延迟 1 秒
- 用 `os.execv` 原地重启整个进程

这说明 Miniclaw 把 restart 当成 **进程级恢复动作**，不是会话级刷新动作。

## 5.8 为什么 restart 用 `python -m miniclaw`

注释已经说明：为了 Windows 兼容，避免 `sys.argv[0]` 只是一个不完整的可执行名。

这是一个很典型的跨平台工程细节。

## 5.9 面试表达

> `run()` 不是简单的 while-true 读消息，而是整个 agent service 的控制平面。它负责从 bus 拉取消息、识别控制命令、为业务消息创建任务、跟踪 session 级活跃任务，并通过 `/stop` 和 `/restart` 提供可中断与可恢复能力。这让 Miniclaw 从“脚本”升级成了一个可长期运行的 agent service。

## 5.10 建议实验

1. 在 Telegram/CLI 连续发送多条消息，观察 `_active_tasks` 的增长和回收
2. 执行一个长任务中途 `/stop`，确认任务和子代理都被取消
3. 触发 `/restart`，确认是进程级重启而非只清空会话

---

# 第六部分：session 持久化与 memory consolidate

这一部分是 `loop.py` 最容易被低估、但实际非常关键的地方。

因为一个 Agent 真正变成“长期可用系统”，靠的不是能调几个工具，而是 **状态如何积累、压缩、清理、重启后继续使用**。

这里主要涉及两段：

- `_process_message()`：在消息处理前后触发 consolidate
- `_save_turn()`：把新一轮消息安全写回 session

---

## 6.1 `_process_message()` 是单轮消息处理总入口

它处理两类输入：

1. **system message**
2. **普通用户消息**

### system message 路径

system message 的 `chat_id` 里可能编码了原始来源（例如 `channel:chat_id`），因此它会先解析 origin，再走普通上下文构建与 agent loop。

这类消息常用于后台任务、cron、spawn 回调等非直接用户聊天入口。

### 普通消息路径

普通消息的完整流程是：

1. 取 session
2. 处理 `/new`、`/help`
3. 先尝试 `maybe_consolidate_by_tokens(session)`
4. 更新 tool context
5. `message_tool.start_turn()`
6. 拿历史，构建 initial messages
7. 建立 progress 回调 `_bus_progress`
8. 执行 `_run_agent_loop()`
9. 没有 final content 时给默认提示
10. `_save_turn()`
11. `sessions.save(session)`
12. 再次 `maybe_consolidate_by_tokens(session)`
13. 如果本轮已经用 `MessageTool` 发送过消息，则返回 `None`
14. 否则返回最终 `OutboundMessage`

这其实就是 Miniclaw 的“单轮请求生命周期”。

## 6.2 为什么 consolidate 既在前面做，又在后面做

这是一种非常典型的状态维护策略：

- **前置 consolidate**：防止进入新一轮时上下文已经过大
- **后置 consolidate**：保证新产生的轨迹也能被及时压缩

它不是单次性的“聊天结束再整理”，而是把 memory maintenance 内嵌进每一轮主流程。

## 6.3 `/new` 的实现比看起来更严谨

`/new` 不是简单 `session.clear()`，而是：

1. 先归档尚未 consolidate 的内容 `archive_unconsolidated(session)`
2. 失败则拒绝清空，防止记忆丢失
3. 成功后才 `session.clear()`
4. `save()` 并 `invalidate()`

这说明作者明确把“清空会话”与“记忆归档”绑定了，避免用户一条 `/new` 直接把未处理上下文扔掉。

## 6.4 `_save_turn()` 的作用不是简单 append

这是一个很值得逐行读的方法。

### 1）跳过空 assistant 消息

```python
if role == "assistant" and not content and not entry.get("tool_calls"):
    continue
```

原因很明确：空 assistant message 进入 session 以后会污染后续上下文。

### 2）截断超长 tool result

```python
if role == "tool" and len(content) > _TOOL_RESULT_MAX_CHARS:
    truncate
```

这体现了一个核心工程原则：

> 工具结果应该服务于后续推理，而不是无限膨胀上下文。

Miniclaw 当前把 tool result 上限设为 16,000 字符，这比早期版本更宽，说明最近版本更重视保留足够多的工具观测信息。

### 3）剥离 runtime context tag

用户消息在送给模型时，可能前面有 runtime context 前缀。这个前缀对本轮推理有用，但不应原样持久化进 session，否则会导致会话历史越来越“系统化”，污染后续轮次。

所以 `_save_turn()` 会把这些 runtime wrapper 从 user content 中剥离，只保留真正的用户文本。

### 4）处理 multimodal content

如果是多模态消息列表：

- 去掉 runtime context text block
- base64 图片替换成 `[image]`

这两个动作都非常重要：

- 防止 session 历史被大块系统注入文本污染
- 防止把超大的 data URL 永久写进会话文件

### 5）补时间戳

每条 entry 都补 timestamp，说明 session 不只是“聊天字符串数组”，而是带时间语义的运行轨迹。

## 6.5 `MessageTool` 与“本轮已发消息”标记

```python
if mt._sent_in_turn:
    return None
```

这个判断特别关键。

它解决的问题是：

- 某些任务里，模型已经通过 message tool 主动把消息发出去了
- 若主循环再返回最终文本，就会重复发送

所以这里通过 turn-level 状态防止双重回复。

这也说明 message tool 在 Miniclaw 中不只是“一个普通工具”，而是和主消息输出通道有明确协同关系。

## 6.6 面试表达

> Miniclaw 的状态管理并不等于简单保存聊天记录。`_process_message()` 在一轮推理前后都会触发 memory consolidation，确保上下文不会无限膨胀；而 `_save_turn()` 负责把新轨迹安全写回 session，同时清理 runtime context、截断超长工具结果、压缩多模态负载并补充时间戳。这样 session 既能支撑短期推理，又不会因为历史污染导致模型逐轮退化。

## 6.7 建议实验

1. 连续多轮调用 web / shell 工具，观察 session 文件增长情况
2. 故意制造超长 tool result，查看是否被截断
3. 发送图片消息，检查 session 中是否存成 `[image]`
4. 运行 `/new` 前后比较 session 与 memory 归档结果

---

# 第七部分：progress streaming

## 7.1 为什么这一部分很重要

很多人学 Agent 只盯着“能不能调工具”，但在真实产品里，用户更在意：

> 它现在是不是在工作？在做什么？卡住了吗？

`loop.py` 的 progress streaming 正是解决这个问题的。

Miniclaw 并不把推理过程完全黑箱化，而是把一部分可展示的中间状态通过 bus 发回前端/channel。

## 7.2 `on_progress` 的设计

`_run_agent_loop()` 接收一个：

```python
on_progress: Callable[..., Awaitable[None]] | None
```

这意味着主循环并不直接依赖“打印到终端”或“发到 Telegram”，它只负责在适当时机吐出 progress event；至于这些 event 如何展示，由调用方决定。

这是标准的 callback decoupling 设计。

## 7.3 当前 progress 主要分两类

### 1）thought

```python
thought = self._strip_think(response.content)
```

若模型内容里夹带 `<think>...</think>` 或其他可清理的思维块，会先被清理，再作为中间进度发送。

这里要注意：Miniclaw 不是完整暴露内部 chain-of-thought，而是做了清洗和裁剪，只保留适合用户看到的部分。

### 2）tool hint

```python
_tool_hint(response.tool_calls)
```

比如把复杂的结构化 tool call 压缩成：

```text
web_search("Miniclaw MCP docs")
```

这能让用户立刻知道 Agent 正在做什么，而不需要看一大坨 JSON 参数。

## 7.4 `_bus_progress()` 的 metadata 设计

`_process_message()` 里定义：

- `meta["_progress"] = True`
- `meta["_tool_hint"] = tool_hint`

这说明 progress 不是和普通最终回答混在一起，而是通过 metadata 做显式标记。channel 层可以基于这些标记选择：

- 临时显示
- 草稿流式显示
- 特殊样式渲染
- 不写入正式聊天记录

这是一种很好的协议设计。

## 7.5 为什么 progress 对 Agent 很重要

因为 Agent 的工具执行常常比普通聊天慢得多：

- web search
- shell command
- file edit
- MCP remote call
- spawn background task

如果没有 progress，用户只会感觉“它怎么不回我”。

所以 progress streaming 本质上是：

> 提升可解释性、交互透明度和产品可用性。

## 7.6 这里和 `response.has_tool_calls` 的关系

只有当模型决定调用工具时，progress 才尤其有价值，因为这是“开始行动”而非“马上回答”的信号。

所以 `_run_agent_loop()` 在检测到 tool calls 后，会先发 thought / tool hint，再真的执行工具。

这让前端有机会第一时间显示“正在搜索 / 正在编辑文件 / 正在运行命令”。

## 7.7 面试表达

> Miniclaw 在主循环里设计了 `on_progress` 回调，把工具调用前的中间状态通过 bus 回传给 channel。progress 数据被打上 `_progress` 和 `_tool_hint` 元数据标签，这样前端可以把它当作临时状态而不是最终答复展示。这个设计对 Agent 产品特别重要，因为工具执行往往有明显时延，progress streaming 能显著改善用户对 agent 行为的可见性和信任感。

## 7.8 建议实验

1. 执行一个需要 web search 的任务，观察 progress 是否先于最终答案出现
2. 修改 `_tool_hint()`，比较不同提示格式对可读性的影响
3. 让 channel 层对 `_progress` 消息使用不同样式，体会协议解耦的价值

---

# 第八部分：真正的核心——`_run_agent_loop()` 该怎么理解

虽然你要求按七小节拆，但如果要“精读”，必须单独把 `_run_agent_loop()` 再拎出来讲透。

## 8.1 它是 Agent 的 act-observe 循环

伪代码可以概括成：

```python
messages = initial_messages
while iteration < max_iterations:
    response = provider.chat_with_retry(messages, tools)
    if response.has_tool_calls:
        add assistant message with tool_calls
        for each tool_call:
            result = execute(tool)
            add tool result to messages
    else:
        add assistant final message
        break
return final_content, tools_used, messages
```

这就是最经典的 agent execution loop：

- 模型先决定是“说话”还是“行动”
- 如果行动，就执行工具并把 observation 回填
- 再让模型基于 observation 继续推理
- 直到产出最终自然语言回答

## 8.2 为什么 `messages` 会不断增长

因为 Agent 不是 stateless function call。

每一轮 tool call 都需要把：

- assistant 的工具调用意图
- tool 的执行结果

重新注入消息历史。否则下一轮模型根本不知道自己刚才做了什么，也无法基于 observation 继续决策。

## 8.3 `tool_call_dicts = tc.to_openai_tool_call()` 的意义

这说明内部虽然支持多 provider，但在消息轨迹中仍倾向于采用一种兼容 OpenAI 风格的 tool call 表示。

这是一种常见工程策略：

- 外部 provider 各有格式差异
- 内部 message history 统一成一种相对通用的结构

## 8.4 为什么 `tools_used` 要单独记录

虽然当前 `_process_message()` 没有直接用它做最终输出，但把它作为返回值保留是很有价值的，因为它可用于：

- telemetry / analytics
- 调试轨迹
- 任务总结
- 安全审计
- 将来做 tool frequency 统计

## 8.5 `chat_with_retry()` 的价值

这里不是直接 `provider.chat()`，而是 `chat_with_retry()`。

这说明当前版本已经把 provider 调用当成“会失败”的外部依赖，并在主循环层面增强了鲁棒性。

## 8.6 为什么要清理 `<think>`

很多模型会把内部推理块混进可见内容里。如果原样：

- 发给用户会显得混乱
- 存进 session 会污染上下文
- 做 progress 会暴露不合适的内部文本

所以 Miniclaw 选择在展示与持久化前做清洗。

## 8.7 最大迭代数的作用

`max_iterations=40` 是一个非常重要的安全阀。

否则一旦：

- 工具结果无法让模型收敛
- 提示导致工具循环
- provider/tool 格式异常

Agent 可能无限 act-observe 下去。

这本质上是在做 **availability protection**。

## 8.8 错误 finish_reason 为什么不写入 session

源码里注释已经非常明确：

> 不要把 error response 持久化进 session history，否则可能 poison context，导致永久性 400 循环。

这是一个很强的工程经验结晶。说明作者已经遇到过“坏历史污染后续上下文”的真实问题，并在 loop 层做了抑制。

---

# 第九部分：`process_direct()` 的价值

`process_direct()` 看起来很简单，但它很重要，因为它暴露了 **不经 bus 主循环也能复用 Agent 核心能力** 的入口。

典型用途：

- CLI 单次消息模式
- cron 触发
- 测试代码直接调用
- 嵌入式场景

它做了三件事：

1. 确保 MCP 已连接
2. 手动构造 `InboundMessage`
3. 直接调用 `_process_message()`

这说明 Miniclaw 的主逻辑复用性比较好：

- `run()` 面向长期服务
- `process_direct()` 面向单次调用
- 二者底层都复用 `_process_message()`

这是一种非常值得学习的架构方式。

---

# 第十部分：把 `loop.py` 讲成“Agent 岗位能听懂的话”

如果面试官问你：**Miniclaw 的 `loop.py` 核心做了什么？**

你不要只说“处理消息、调用工具”。更好的回答是：

> `loop.py` 是 Miniclaw 的 agent runtime 编排层。它负责从消息总线接收请求，基于 session history 和 context builder 组装模型上下文，通过 provider 调用 LLM 获取 tool calls 或最终回复，再把工具执行结果作为 observation 回填，形成多轮 act-observe 推理闭环。与此同时，它还管理工具注册、MCP 生命周期、session 持久化、memory consolidation、progress streaming 以及 stop/restart 等控制面能力，所以它本质上是一个轻量级 agent kernel，而不是普通聊天循环。

如果面试官继续问：**它的工程亮点是什么？**

你可以答：

1. bus / provider / context / tools / session 解耦明确
2. 支持 MCP 与内置工具并存
3. session 持久化与 memory consolidate 内嵌到主流程
4. progress streaming 提高可解释性
5. stop / restart / max iterations 提高长期运行稳定性
6. runtime context 清理、tool result 截断、防 poison session 都是很实用的可靠性设计

---

# 第十一部分：你复现时最容易忽略的 10 个细节

## 1. 不是所有“并发任务”都真的并发执行

因为 `_dispatch()` 里有 `_processing_lock`。

## 2. tool schema 才是 Agent 能力边界，不是 prompt

没注册就不会调用。

## 3. MCP 是动态接入，不是初始化时固定绑定

这是能力扩展层。

## 4. session 不等于 memory

session 是近场轨迹，memory consolidate 是长期摘要/归档层。

## 5. `/new` 不是简单清空，而是先 archive 再 clear

这是防数据丢失。

## 6. `MessageTool` 会影响最终是否还要回复一条主消息

不理解这个就容易误判“为什么有时返回 None”。

## 7. progress 不是最终答案

channel 层应该基于 metadata 区分展示。

## 8. tool result 需要截断

否则上下文会被 observation 撑爆。

## 9. runtime context 不应直接写回持久历史

否则会越来越像系统 prompt 污染。

## 10. error response 不持久化是为了避免会话中毒

这是非常重要的稳定性细节。

---

# 第十二部分：你接下来最值得继续精读的文件

读完 `loop.py` 以后，建议继续按这个顺序：

## 1. `context.py`

重点看：

- system prompt 如何构建
- history / memory / media 如何组织
- `add_assistant_message()` / `add_tool_result()` 的实现

## 2. `memory.py`

重点看：

- `MemoryConsolidator` 的触发条件
- 归档格式
- 如何和 session 配合

## 3. `tools/registry.py`

重点看：

- tool schema 暴露方式
- execute 的参数分发

## 4. `subagent.py`

重点看：

- spawn 子任务时如何共享 bus / provider / session 语义

## 5. `session/manager.py`

重点看：

- session 文件格式
- `get_history()` / `save()` / `invalidate()`

---

# 第十三部分：最后给你一个“真正吃透 loop.py”的学习任务单

你可以按下面这份 checklist 自学/复现：

## A. 结构理解

- [ ] 能口头复述 `loop.py` 的总执行链路
- [ ] 能解释 `run()`、`_dispatch()`、`_process_message()` 的分工
- [ ] 能解释 session 和 memory consolidate 的区别

## B. 动手验证

- [ ] 增加一个自定义 tool 并成功被模型调用
- [ ] 观察 progress 消息的 metadata
- [ ] 故意制造超长 tool result，验证 session 截断
- [ ] 触发 `/stop` 并验证任务终止
- [ ] 触发 `/new` 并验证 archive 再 clear

## C. 工程表达

- [ ] 能解释为什么需要 `_processing_lock`
- [ ] 能解释为什么 MCP 采用 lazy connect
- [ ] 能解释为什么 error response 不应写入 session
- [ ] 能解释为什么 runtime context 要在持久化前剥离

## D. 面试表达

- [ ] 用 1 分钟讲清 `loop.py`
- [ ] 用 3 分钟讲清 Miniclaw 的 agent runtime 架构
- [ ] 用 5 分钟讲清你做过的一个 loop 级源码改动或实验

---

# 十四、最简总结

如果你只记住一句话，那就是：

> `loop.py` 是 Miniclaw 的 runtime heart，不仅实现了 LLM ↔ tools 的主推理循环，还同时承担了消息控制面、会话持久化、memory consolidate、MCP 生命周期、progress streaming 和任务可取消性管理，因此它更像一个轻量级 agent kernel，而不是简单聊天机器人循环。

