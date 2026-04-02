# Miniclaw 源码精读讲解文档

> 面向目标：边复现边吃透源码，并且能把项目讲成一个“你真正理解的 Agent runtime”。
>
> 版本与时效：本文基于 `MMJTT/Miniclaw` 主仓库公开信息整理；截至 2026-03-08，PyPI/项目版本已到 `0.1.4.post4`，README、release notes 与当前仓库结构一致显示其近期重点在安全默认值、多实例、MCP、provider/channel 稳定性与 memory 可靠性。  
> 参考：仓库主页、README、release notes、memory discussion、核心源码文件。  
> 仓库：<https://github.com/MMJTT/Miniclaw>

---

## 1. 先给出一句话结论：Miniclaw 到底是什么？

Miniclaw 不是“又一个聊天机器人 demo”，而是一个**超轻量的个人 Agent runtime**。它试图用非常少的核心代码，把一个可工作的智能体系统拆成几个工程上真正必要的层：

- **输入层**：CLI / Telegram / Feishu / Discord / WhatsApp / Matrix 等 channel
- **路由层**：message bus
- **推理层**：LLM provider 抽象
- **执行层**：built-in tools + MCP tools + subagent
- **状态层**：session + memory
- **调度层**：cron + heartbeat
- **配置层**：workspace / config / multi-instance

README 直接把项目定义为“受 OpenClaw 启发的超轻量个人 AI assistant”，并强调其以远小于 OpenClaw 的代码体量保留核心 agent 功能；项目结构也明确把 `agent/loop.py`、`context.py`、`memory.py`、`skills.py`、`subagent.py`、`channels/`、`providers/`、`cron/`、`heartbeat/`、`session/` 暴露为一等模块。这个结构本身就说明它在做的是 **runtime engineering**，不是单纯 prompt 拼装。  
参考：README / Project Structure / News。  
<https://github.com/MMJTT/Miniclaw>

---

## 2. 先从仓库结构看设计意图

README 给出的项目结构是你理解源码的最佳入口：

```text
miniclaw/
├── agent/          # Core agent logic
│   ├── loop.py     # Agent loop (LLM ↔ tool execution)
│   ├── context.py  # Prompt builder
│   ├── memory.py   # Persistent memory
│   ├── skills.py   # Skills loader
│   ├── subagent.py # Background task execution
│   └── tools/      # Built-in tools (incl. spawn)
├── skills/         # Bundled skills
├── channels/       # Chat channel integrations
├── bus/            # Message routing
├── cron/           # Scheduled tasks
├── heartbeat/      # Proactive wake-up
├── providers/      # LLM providers
├── session/        # Conversation sessions
├── config/         # Configuration
└── cli/            # Commands
```

这几个目录对应了一个标准 agent 的最小工程闭环：

1. **接收输入**：channels / CLI
2. **投递消息**：bus
3. **组织上下文**：context + session + memory + skills
4. **调模型**：providers
5. **调用动作**：tools / MCP / spawn subagent
6. **异步调度**：cron / heartbeat
7. **输出结果**：回到 bus，再回到 channel

这就是你读源码时要始终抓住的主线。别把它看成很多零散功能，而要看成一个“输入—决策—执行—记忆—再输入”的闭环。  
参考：README Project Structure。  
<https://github.com/MMJTT/Miniclaw>

---

## 3. 运行入口：从 CLI 开始，而不是一上来读最复杂的地方

`pyproject.toml` 把 CLI 入口注册为：

```toml
[project.scripts]
miniclaw = "miniclaw.cli.commands:app"
```

这意味着你在 Linux 上输入的所有：

```bash
miniclaw onboard
miniclaw agent
miniclaw gateway
miniclaw status
```

最后都会汇入 `miniclaw/cli/commands.py`。README 也把 `miniclaw onboard`、`miniclaw agent`、`miniclaw gateway`、`miniclaw status` 列为核心命令，并明确了 `agent` 可指定 workspace/config，而 `gateway` 是渠道接入与长期运行的主进程。  
参考：README Quick Start / CLI Reference；`pyproject.toml`。  
<https://github.com/MMJTT/Miniclaw>

### 你应该怎么理解这一层？

CLI 在 Miniclaw 里不是“附属工具”，而是**runtime bootstrapping layer**：

- `onboard` 负责初始化配置和工作目录
- `agent` 负责单机交互式/一次性消息式运行
- `gateway` 负责长期运行、接多个 channel、触发 heartbeat 与 cron
- `status` 负责观察系统状态

也就是说，**CLI 不是和 Agent 核心平行的东西，而是 Agent runtime 的启动器和控制平面**。

### 学习重点

你看 `commands.py` 时，不要纠结每个选项本身，而要看三件事：

1. 它如何加载 config / workspace
2. 它如何创建 provider / bus / agent loop / channels
3. 它如何区分一次性命令和常驻服务

### 面试可讲点

> 我不是只会运行 `miniclaw agent`，而是理解它的 CLI 其实是 runtime bootstrapping：负责把 provider、workspace、session、channel manager、gateway 这些运行时对象装配起来。

---

## 4. Miniclaw 的“心脏”：`agent/loop.py`

### 4.1 这个文件为什么最重要

`loop.py` 中的 `AgentLoop` 被源码直接定义为“core processing engine”，并说明它负责：

1. 接收消息  
2. 构建上下文  
3. 调用 LLM  
4. 执行 tool calls  
5. 返回响应

这已经把整个系统的执行流讲明白了。  
参考：`miniclaw/agent/loop.py`。  
<https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/loop.py>

### 4.2 初始化时到底装配了什么

从构造函数与导入关系看，`AgentLoop` 一上来就装配了：

- `ContextBuilder`
- `SessionManager`
- `ToolRegistry`
- `SubagentManager`
- `MemoryConsolidator`
- 可选 `CronService`
- 可选 MCP servers
- 可选 channel config

这意味着 Miniclaw 的主循环不是“单次 prompt 调用器”，而是一个**状态化 orchestrator**。它在对象层面持有上下文构造器、会话状态、工具集合、后台子代理、内存压缩器与调度器。  
参考：`AgentLoop.__init__` 的依赖装配与构造参数。  
<https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/loop.py>

### 4.3 默认工具集合说明了它想成为什么样的 Agent

`_register_default_tools()` 注册的工具非常关键。源码片段和 raw 内容显示，默认会注册：

- 文件读取/写入/编辑/列目录
- shell exec
- web search
- web fetch
- message
- spawn
- 可选 cron

这组工具说明 Miniclaw 的默认角色是：

- 能读写工作区
- 能执行系统命令
- 能访问网络信息
- 能给外部聊天渠道发消息
- 能派生子任务
- 能管理定时任务

也就是说，它不是纯 QA agent，而是一个**以工作区为中心的通用行动型 agent**。  
参考：`_register_default_tools()` / README MCP & Security & Features。  
<https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/loop.py>
<https://github.com/MMJTT/Miniclaw>

### 4.4 主循环逻辑：这是你必须真正吃透的部分

根据 `loop.py` raw 内容，`_run_agent_loop()` 的结构大致是：

1. 用当前 `messages` 和 `tool_defs` 调 provider 的 chat 接口
2. 如果模型返回 tool calls：
   - 把 assistant message 连同 tool call 记录进 messages
   - 逐个执行 tool
   - 把 tool result 再塞回 messages
   - 继续下一轮迭代
3. 如果模型直接返回最终文本：
   - 清洗 think 内容
   - 追加 assistant message
   - 结束
4. 如果超出最大轮数：
   - 返回“达到最大 tool iterations”的终止信息

这其实就是标准的 **ReAct / tool-augmented chat loop**，但 Miniclaw 做了几件很工程化的事：

- 有 `max_iterations`，防止无限工具循环
- 会剥离部分模型的 thinking / think block 内容
- 对 provider 错误响应做保护，不把错误内容写进 session history，避免历史上下文被“错误响应污染”
- 给 progress 流留了接口，支持把中间进度外发到 channel

这几件事都不是“论文概念”，而是**线上 Agent 必须补的坑**。  
参考：`loop.py` raw 片段、release notes 中关于 tool reliability / provider robustness 的更新。  
<https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/loop.py>
<https://github.com/MMJTT/Miniclaw/releases>

### 4.5 你该如何理解它的本质

`AgentLoop` 的本质可以总结成一句话：

> 它不是“调用一次模型”，而是在维护一个不断增长、可被工具结果反馈修正的 message state machine。

这是 Agent 和普通聊天应用的根本区别。

### 4.6 你复现时最该做的实验

1. 用 `miniclaw agent --logs` 跑一次简单任务，观察一轮 tool call
2. 让它先 `read_file` 再 `edit_file`
3. 故意让某个 shell 命令失败，观察 Agent 如何恢复
4. 人工限制 `maxToolIterations`，看超限保护如何工作

---

## 5. `context.py`：Miniclaw 如何“喂模型”

### 5.1 ContextBuilder 的作用

`ContextBuilder` 负责把以下内容拼成 LLM 可消费的上下文：

- agent identity
- workspace bootstrap files：`AGENTS.md`、`SOUL.md`、`USER.md`、`TOOLS.md`
- memory
- skills
- runtime metadata（时间、channel、chat id）
- 当前用户消息
- 可选媒体（图片 base64）

源码里直接把 `BOOTSTRAP_FILES = ["AGENTS.md", "SOUL.md", "USER.md", "TOOLS.md"]` 写死，同时定义了 `_RUNTIME_CONTEXT_TAG = "[Runtime Context — metadata only, not instructions]"`。这两个细节非常重要。  
参考：`miniclaw/agent/context.py`。  
<https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/context.py>

### 5.2 它为什么这样设计

#### 第一，Miniclaw 把“系统人格/规则”外部化了

很多 agent demo 把系统 prompt 写死在代码里。Miniclaw 不是。它允许你通过 workspace 中的 `AGENTS.md` / `SOUL.md` / `USER.md` / `TOOLS.md` 去扩展系统提示。  
这意味着：

- 项目可迁移
- 行为可审计
- 定制不需要改 Python 代码

这是一种很适合实际交付的设计。

#### 第二，它显式区分“元数据”和“指令”

运行时上下文被包上了 `metadata only, not instructions` 标签，本质上是在提醒模型：

- 时间/channel/chat id 是上下文元信息
- 不应该把这些字段当成高优先级用户指令

这是一种低成本的 prompt safety / prompt hygiene 设计。

#### 第三，它考虑了 provider 兼容性

源码注释里写得很清楚：为了避免某些 provider 拒绝连续相同 role message，Miniclaw 会把 runtime context 与用户消息合并成单个 user message。这种处理细节说明作者并不是“按 OpenAI happy path 写 demo”，而是在做跨 provider 稳定性工程。  
参考：`context.py` raw 内容中关于 merge runtime context and user content 的注释。  
<https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/context.py>

### 5.3 图片输入怎么处理

`_build_user_content()` 会读取文件、检测实际图片 MIME，再转成 base64 image_url 结构放进消息。说明 Miniclaw 的多模态不是“另写一套流程”，而是尽量沿用 chat message schema 统一进去。

### 5.4 面试可讲点

> Miniclaw 的 context builder 让我意识到，Agent 的关键不只是 prompt 写得像不像人，而是如何把身份、长期记忆、技能说明、运行时元数据和当下输入，稳定地拼成 provider 能接受的结构。

---

## 6. `session/manager.py`：会话不是 memory

很多初学者会混淆 session 和 memory。Miniclaw 把两者明确拆开，这一点非常好。

### 6.1 SessionManager 管什么

从类名和职责上看，`SessionManager` 管的是**当前会话轨迹**：

- 最近的 message 历史
- tool call / tool result 轨迹
- `last_consolidated` 之类的内存压缩偏移
- 每个 session 的更新时间

源码里 `SessionManager` 被定义为管理 conversation sessions；相关 session 对象还提供 `clear()`、消息切片与重组等能力。  
参考：`miniclaw/session/manager.py`。  
<https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/session/manager.py>

### 6.2 为什么它不能和 memory 混为一谈

- **session**：当前对话窗口的原始运行态
- **memory**：对旧对话进行抽取和沉淀后的长期状态

如果你把两者混在一起，会出现两个问题：

1. prompt 过长
2. 所有旧消息都被当成“高权重真实事实”

Miniclaw 的设计是：

- session 保留近期上下文
- memory 只沉淀重要事实/摘要

这就是很多工程化 agent 采用的“双层状态”思路。

### 6.3 学习时要问自己的问题

- session key 是按 channel/chat/user 还是别的粒度切？
- tool result 会不会进入 session？进入多少？
- 清空 session 后 memory 还在不在？
- session trim 和 memory consolidation 是什么先后关系？

只要你把这些问题弄懂，面试里问“上下文窗口与长期记忆怎么协同”时你就能答得很稳。

---

## 7. `memory.py`：Miniclaw 最有辨识度的设计之一

### 7.1 内存系统的核心理念

Miniclaw 官方讨论帖对 memory 的设计理念说得非常直白：

- memory 不是靠 vector DB / embeddings / RAG pipeline
- 而是靠两个文件：`MEMORY.md` 与 `HISTORY.md`
- `MEMORY.md` 存长期事实，永远进 system prompt
- `HISTORY.md` 存追加式时间戳摘要，需要时 grep

维护者把这套设计概括为 “Less is More”，并明确说核心目标是：**不是让 agent 像人一样 recall，而是让它能 find**。  
参考：discussion #566。  
<https://github.com/MMJTT/Miniclaw/discussions/566>

### 7.2 代码层面是怎么落地的

`MemoryStore` 的 docstring 直接写着：

> Two-layer memory: MEMORY.md (long-term facts) + HISTORY.md (grep-searchable log).

它负责：

- 创建 `memory/` 目录
- 读写 `MEMORY.md`
- 追加写 `HISTORY.md`
- 生成 memory context 注入 system prompt

而 `MemoryConsolidator` 负责：

- consolidation policy
- locking
- session offset 更新
- 当上下文窗口过大时触发历史压缩

源码里还定义了一个专用工具 schema `save_memory`，要求模型输出：

- `history_entry`
- `memory_update`

也就是说，Miniclaw 不是让 agent 自己“想起来要不要记忆”，而是当条件触发时，**通过一个受约束的 tool-call 方式强制完成记忆沉淀**。  
参考：`miniclaw/agent/memory.py`。  
<https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/memory.py>

### 7.3 为什么这个设计值得你重点学

因为它回答了 Agent 工程里的一个常见误区：

> memory 不一定要复杂，关键是是否稳定、可审计、成本低、易调试。

官方 discussion 给出的理由也非常明确：

- deterministic
- auditable
- zero cost
- composable with grep

这意味着 Miniclaw 的 memory 不是追求“最像大脑”，而是追求“最像工程系统”。  
参考：discussion #566。  
<https://github.com/MMJTT/Miniclaw/discussions/566>

### 7.4 这套 memory 的优缺点

#### 优点

- 非常容易 debug
- 成本极低
- 对开发者透明
- 不需要额外数据库
- 很适合个人 agent / coding agent / research assistant

#### 缺点

- 复杂语义召回能力有限
- 多用户、多租户、大规模状态时可能不够优雅
- grep 适合精确或半精确检索，不适合高维相似语义检索

### 7.5 你该怎么讲这个点

> 我最喜欢 Miniclaw 的 memory 设计，因为它没有盲目上向量数据库，而是把长期事实和历史摘要拆到两个 markdown 文件里，用自动 consolidation + grep-on-demand 做低成本、可审计的长期记忆。这非常适合工程上先把系统做稳。

---

## 8. `skills.py`：为什么 Miniclaw 的 skills 不是 function，而是“教模型如何做事”的说明书

### 8.1 SkillsLoader 的定位

`SkillsLoader` 的 docstring 写得很清楚：

- skills 是 markdown 文件 `SKILL.md`
- 它们教 agent 如何使用 specific tools 或完成某类任务

并且内置 skills 目录是 `miniclaw/skills/`，工作区也允许有自定义 `workspace/skills/<skill-name>/SKILL.md`。  
参考：`miniclaw/agent/skills.py`。  
<https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/skills.py>

### 8.2 这和“工具”有什么区别

很多人第一次看会搞混：

- **tools**：agent 真正可执行的 action interface
- **skills**：对模型的使用说明 / 行为模板 / 任务指导文档

也就是说，skill 更像：

- domain playbook
- tool usage guide
- task execution recipe

而不是 Python function 本身。

### 8.3 为什么这个设计很像现代 Agent 体系

这和很多先进 agent 系统里的“可插拔能力说明”思路一致：

- tool 决定“能做什么”
- skill 决定“应该怎么做得更好”

这种分层很关键。否则你的模型只看见函数签名，却不知道何时用、怎么组合、有什么最佳实践。

### 8.4 你在学习时最该做的事

- 打开内置某个 skill 的 `SKILL.md`
- 看它是怎样教模型使用已有工具的
- 自己写一个 Linux 运维 skill 或论文分析 skill
- 观察 skill 注入前后同一任务的 tool-use 变化

这能让你真正理解：**Agent 的能力不只来自 model 和 tools，还来自“给模型怎样的程序化说明”。**

---

## 9. `subagent.py`：Miniclaw 已经开始从“单代理”走向“任务分解型代理”

### 9.1 它的职责

`SubagentManager` 的 docstring 是：

> Manages background subagent execution.

它在构造时拿到：

- provider
- workspace
- bus
- model
- web search config
- exec config
- restrict_to_workspace

说明 subagent 不是独立生态，而是**复用同一套 runtime 基础设施**。  
参考：`miniclaw/agent/subagent.py`。  
<https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/subagent.py>

### 9.2 为什么这很重要

这意味着 Miniclaw 的 `spawn` 并不是随便起个后台线程，而是把“子任务执行”设计成一类正式能力：

- 主 agent 可分派子任务
- 子任务继承一定运行环境
- 最终仍通过 bus / message 体系回流

这已经具备了很初步的 **multi-agent / delegated execution** 味道。

### 9.3 你应该怎样理解它的价值

在 Agent 岗位里，这个点很能加分。因为很多项目只做到 tool use，没有做到 task delegation。Miniclaw 虽然轻量，但 `spawn + subagent` 已经在往“一个 agent 管多个执行单元”的方向发展。

### 9.4 可讲表述

> 我在 Miniclaw 里重点关注了 `spawn` 和 `SubagentManager`，因为它说明这个框架不只是单轮工具调用，而是在尝试把长任务拆成可后台运行的子代理执行单元。

---

## 10. `providers/`：为什么 provider 抽象是 Agent 工程的基本功

### 10.1 抽象层的意义

`providers/base.py` 中的 `LLMProvider` 被定义为抽象基类，职责是：

- 处理不同 provider 的 API 差异
- 同时维持一致接口
- 内置 chat retry 逻辑和瞬时错误判断标记

而 `pyproject.toml` 和 release notes 说明 Miniclaw 正在快速扩展 provider：OpenAI、LiteLLM、Azure OpenAI、Codex、Kimi/Moonshot、DeepSeek、MiniMax、vLLM 等。  
参考：`providers/base.py`、`pyproject.toml`、release notes。  
<https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/providers/base.py>
<https://github.com/MMJTT/Miniclaw/releases>

### 10.2 这意味着什么

说明 Miniclaw 把 model 接入看成**后端适配问题**，而不是业务逻辑的一部分。这样做的好处是：

- AgentLoop 不需要知道你用 OpenRouter 还是 Azure OpenAI
- 工具调用逻辑不被 provider-specific SDK 污染
- 新 provider 接入成本变小
- 更容易做 fallback / retry / capability 兼容

### 10.3 为什么这对 Agent 岗位很重要

因为在真实场景里，你几乎一定会遇到：

- 模型切换
- 价格/延迟/上下文长度权衡
- 某 provider 对 tool-calling 的兼容差异
- 某 provider 不支持 reasoning block / forced tool_choice

Miniclaw memory 代码里甚至显式处理了 provider 对 `tool_choice` 不支持的错误标记，这就是实际系统会碰到的坑。  
参考：`memory.py` 中 `_TOOL_CHOICE_ERROR_MARKERS`。  
<https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/memory.py>

### 10.4 你该怎么学这一层

挑两个 provider 做对比：

1. 同一个任务是否都能稳定触发 tool call
2. thinking/reasoning 内容返回格式是否一致
3. 出错时 Miniclaw 能否统一兜底
4. 多模态消息结构是否都兼容

---

## 11. `channels/manager.py`：聊天平台接入不是业务逻辑，而是 I/O 适配层

### 11.1 设计意图

README 和 release notes 都表明 Miniclaw 支持大量 channel：Telegram、Feishu、Discord、Slack、Email、QQ、WhatsApp、Matrix、DingTalk 等，而且最近几个版本的大量更新都在修 channel reliability。  
参考：README News / releases。  
<https://github.com/MMJTT/Miniclaw>
<https://github.com/MMJTT/Miniclaw/releases>

`channels/manager.py` 的作用就是把这些 channel 生命周期统一起来：

- start all channels
- stop all channels
- 启动 outbound dispatcher
- 从 bus 中读取 outbound message，再路由到对应 channel

从可见片段可见，`_dispatch_outbound()` 是一个持续循环，从 `bus.consume_outbound()` 取消息并分发。  
参考：`channels/manager.py`。  
<https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/channels/manager.py>

### 11.2 为什么这层必须独立

因为 agent 核心不应该知道 Telegram 怎样发 typing、Feishu 怎样解析富文本、Discord 怎样分割长消息。

这层解耦的价值是：

- channel 改动不会污染 agent 核心
- 相同 AgentLoop 可服务多个平台
- 更容易做插件化 channel 扩展

### 11.3 你要怎么讲

> Miniclaw 给我的一个工程启发是：channel integration 应该被视为 I/O adapter，而不是 agent core 的一部分。核心循环只关心 inbound/outbound message，不关心平台细节。

---

## 12. `cron/` 与 `heartbeat/`：Miniclaw 为什么不只是“被动等你问”

### 12.1 Heartbeat 是什么

README 明确写道：gateway 每 30 分钟唤醒一次，检查工作区下的 `HEARTBEAT.md`；如果里面有任务，agent 会执行并把结果发到最近活跃的聊天渠道。  
参考：README Heartbeat。  
<https://github.com/MMJTT/Miniclaw>

这说明 heartbeat 的本质是：

- 主动 wake-up
- 文件驱动的周期任务列表
- 用最近活跃 channel 作为默认投递目标

### 12.2 CronService 又是什么

相比 heartbeat 这种“固定周期检查任务清单”，`CronService` 更像是**真正的调度器内核**。从可见片段看，它会把 jobs 序列化到磁盘，包含：

- id / name / enabled
- schedule（atMs / everyMs / expr / tz）
- payload（message / deliver / channel / to）
- state（nextRunAtMs / lastRunAtMs / status / error）

这说明 Miniclaw 的 cron 不只是“隔多久跑一次函数”，而是一个有持久化状态的 job system。  
参考：`cron/service.py`。  
<https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/cron/service.py>

### 12.3 为什么这一层很像真正的 Agent 产品

很多聊天 agent 只是问答器。Miniclaw 把 **主动唤醒 + 定时调度 + 外部消息投递** 都做进来了，所以它更接近：

- personal assistant
- inbox / weather / monitor 类 agent
- reminder / automation assistant

也就是从“respond”走向“act proactively”。

### 12.4 你应该重点理解的问题

- heartbeat 与 cron 是互补还是重叠？
- cron tool 是不是允许 agent 自己创建/修改任务？
- gateway 不运行时任务是否会失效？
- 任务结果如何回流到哪个用户/哪个 channel？

---

## 13. MCP：Miniclaw 为什么值得你拿来学现代 Agent 生态

README 明确说明 Miniclaw 支持 MCP，且配置格式兼容 Claude Desktop / Cursor；支持两种传输方式：

- stdio：`command` + `args`
- HTTP：`url` + `headers`

还支持：

- `toolTimeout`
- `enabledTools`
- 自动发现并注册 MCP 工具

而 release notes 也强调 recent versions 在 SSE transport、auto-detection、MCP cancellation/failure 隔离方面做了不少增强。  
参考：README MCP / releases。  
<https://github.com/MMJTT/Miniclaw>
<https://github.com/MMJTT/Miniclaw/releases>

### 13.1 为什么这层非常值得你学

因为 MCP 正在成为 Agent 工程里的通用工具协议。学 Miniclaw 的 MCP，不只是学这个项目本身，而是学一种更通用的 agent extensibility pattern：

- 框架内部只维护统一 tool registry
- 外部工具服务遵守 MCP 协议
- 接入新能力不必改核心代码

### 13.2 简单理解

Miniclaw 的 built-in tools 是“内置插件”，MCP tools 是“远程/外部插件”。两者最后都被抽象成 **可注册工具**，由 LLM 在统一 tool space 中使用。

这就是一个很典型的 agent runtime extensibility 设计。

---

## 14. 安全与工程稳定性：为什么这个项目越来越适合放简历

最新 release notes 强调了几件事：

- 更严格的默认访问控制
- 多实例支持更成熟
- MCP/tool reliability 提升
- provider/channel 兼容性持续增强

README 也明确说：

- `restrictToWorkspace` 能把文件/命令工具限制在工作区内
- `allowFrom` 从旧版本的“空即全放行”变成新版本默认 deny all，只有 `[*]` 才代表允许所有发送者

这说明维护者开始把 Miniclaw 从“好玩的轻量框架”往“更安全、可长期运行的 assistant runtime”推进。  
参考：README Security；release `v0.1.4.post4`。  
<https://github.com/MMJTT/Miniclaw>
<https://github.com/MMJTT/Miniclaw/releases>

### 你该如何理解这个变化

这意味着你在简历里不能只写“我跑通了一个 Agent 项目”，而应该写：

- 我理解它如何做 tool sandboxing
- 我理解它如何做 sender allowlist
- 我理解为什么多实例与 config/workspace 隔离重要
- 我理解为什么 provider/channel reliability 是上线前最花时间的部分

---

## 15. Linux 复现时，应该怎样“带着源码问题”去跑

不要机械照 README 跑。更有效的方式是：

### 阶段 1：最小闭环

```bash
miniclaw onboard
vim ~/.miniclaw/config.json
miniclaw agent --logs
```

目标不是“看见回复”这么简单，而是观察：

- workspace 被创建了什么
- `memory/` 是否出现
- `HEARTBEAT.md` 是否出现
- session history 是否随着聊天增长
- tool call 的日志长什么样

### 阶段 2：文件与 shell 工具

让它：

- `read_file` 一个文件
- `write_file` 新建文件
- `edit_file` 修改文件
- `exec` 跑一个简单 shell 命令

你要验证的是：**AgentLoop → ToolRegistry → tool result → message state** 这条链真的跑通了。

### 阶段 3：memory 验证

持续聊一段长对话，或人为降低 memory window，然后观察：

- `MEMORY.md` 是否更新
- `HISTORY.md` 是否追加摘要
- session 是否被 trim

### 阶段 4：gateway + heartbeat / cron

```bash
miniclaw gateway
```

再去改 `HEARTBEAT.md`，观察主动触发行为。

### 阶段 5：加一个 channel

推荐先 Telegram，因为文档和社区讨论相对更丰富。核心不是平台本身，而是理解 **ChannelManager 与 bus 的解耦**。

---

## 16. 这份源码精读里，你最值得真正吸收的 10 个认知

1. **AgentLoop 不是 chat wrapper，而是状态机。**
2. **ContextBuilder 决定了模型看见什么，因此它和 model 一样重要。**
3. **Session ≠ Memory。**
4. **Memory 不一定要向量数据库，关键是工程可控。**
5. **Tool 是 action interface，Skill 是 usage knowledge。**
6. **Provider abstraction 是生产级 Agent 的基本功。**
7. **Channel integration 应该是 I/O adapter，不该污染核心循环。**
8. **Cron/Heartbeat 让 Agent 从“被动回答”走向“主动执行”。**
9. **MCP 是现代 Agent 的重要扩展协议。**
10. **安全默认值、路径限制、allowlist、多实例隔离，决定了它能不能真的长期运行。**

---

## 17. 你后面精读源码时的建议顺序

### 第一遍：只看主干，不抠细节

1. `pyproject.toml`
2. `cli/commands.py`
3. `agent/loop.py`
4. `agent/context.py`
5. `session/manager.py`
6. `agent/memory.py`
7. `agent/skills.py`
8. `agent/subagent.py`
9. `providers/base.py`
10. `channels/manager.py`
11. `cron/service.py`

### 第二遍：带问题看

- 一条消息是怎么穿过整个系统的？
- tool call 是在哪一层被转成执行动作的？
- memory consolidation 是什么时候触发的？
- channel 是怎么把消息送回用户的？
- cron / heartbeat 和普通 inbound message 的关系是什么？

### 第三遍：自己改一点东西

建议你做 3 个小改动：

1. 新增一个 Linux 运维工具
2. 新增一个自定义 `SKILL.md`
3. 修改 memory window 或 workspace 限制，观察行为变化

只有改过，你才真的能把它讲成自己的项目。

---

## 18. 面向 Agent 应用岗位，你可以怎样介绍 Miniclaw

### 一句话版本

> 我系统复现并精读了 HKUDS 的 Miniclaw，重点理解了其 AgentLoop、上下文构造、双层 memory、tool/MCP 扩展、channel 适配与 cron/heartbeat 调度设计，并在 Linux 上完成了从 CLI 到 gateway 的运行与问题排查。

### 稍长版本

> Miniclaw 给我的核心收获，不是某个模型怎么接，而是一个轻量级 Agent runtime 应该如何分层：CLI/Channel 负责 I/O，Bus 负责路由，AgentLoop 负责状态机式推理与工具闭环，Session/Memory 负责状态管理，Provider 负责模型抽象，Cron/Heartbeat 负责主动执行，MCP 负责外部能力扩展。这套设计让我能更系统地理解 Agent 工程而不是停留在 prompt 层面。

### 面试高频问答思路

**Q1：Tool calling 和普通聊天有什么区别？**  
A：普通聊天只有输入到输出；tool calling 会把模型输出当成“动作计划”，经工具执行后再把观察结果反馈给模型，直到完成任务。Miniclaw 的 `AgentLoop` 就是这种迭代状态机。

**Q2：为什么要把 context builder 单独做成模块？**  
A：因为 Agent 的行为高度依赖它“看见什么”。身份、bootstrap files、skills、memory、runtime metadata、媒体输入都必须被稳定拼装，否则换 provider 或换任务很容易失控。

**Q3：为什么 Miniclaw 的 memory 不用向量库？**  
A：它刻意选择了两层文本记忆：`MEMORY.md` + `HISTORY.md`。这种做法更可审计、低成本、易调试，尤其适合个人 assistant / coding agent。

**Q4：为什么 provider 抽象重要？**  
A：因为模型供应商会变，接口能力也不同。Agent 核心不应该和某个 SDK 绑死。

**Q5：为什么 channel manager 要独立？**  
A：Telegram/Feishu/Discord 的平台差异太大，应该作为 I/O adapter，而不是写进核心推理逻辑。

---

## 19. 最后给你的学习建议：把 Miniclaw 当成“Agent 系统设计样本”，而不是单一仓库

你真正要学的不是“这个项目有哪些命令”，而是下面这套更抽象的能力：

- 如何设计 Agent 主循环
- 如何管理上下文与长期状态
- 如何把工具抽象成统一 action space
- 如何做 provider / channel 解耦
- 如何让 Agent 主动运行而不是只会被动回答
- 如何在轻量架构里兼顾可靠性与安全性

Miniclaw 的价值正在这里：**它体量足够小，足以让你源码级吃透；它组件又足够完整，足以让你看到一个现代 Agent runtime 的骨架。**

---

## 20. 参考资料

1. 仓库主页与 README：<https://github.com/MMJTT/Miniclaw>
2. Releases：<https://github.com/MMJTT/Miniclaw/releases>
3. Memory discussion #566：<https://github.com/MMJTT/Miniclaw/discussions/566>
4. `miniclaw/agent/loop.py`：<https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/loop.py>
5. `miniclaw/agent/context.py`：<https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/context.py>
6. `miniclaw/agent/memory.py`：<https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/memory.py>
7. `miniclaw/agent/skills.py`：<https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/skills.py>
8. `miniclaw/agent/subagent.py`：<https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/subagent.py>
9. `miniclaw/session/manager.py`：<https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/session/manager.py>
10. `miniclaw/providers/base.py`：<https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/providers/base.py>
11. `miniclaw/channels/manager.py`：<https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/channels/manager.py>
12. `miniclaw/cron/service.py`：<https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/cron/service.py>
13. `pyproject.toml`：<https://raw.githubusercontent.com/MMJTT/Miniclaw/main/pyproject.toml>

---

## 21. 备注：这份文档里哪些地方是“源码直接可见”，哪些地方是“基于结构的工程解释”

- 关于类名、模块关系、README、版本更新、CLI 入口、memory 双文件架构、MCP/config/security/heartbeat 行为，这些都可直接从公开源码与文档中验证。
- 关于“为什么作者这样设计”“这种设计在 Agent 工程里意味着什么”，属于我基于这些公开实现给出的工程化解释。这部分不是项目作者原话，但与源码结构和公开讨论高度一致。

如果你后面要把它继续升级成“逐函数精读版”，最好的下一步是：我再帮你做一份 **按文件逐段拆解的源码批注文档**，例如把 `loop.py` 单独拆成：构造函数、tool 注册、MCP 连接、dispatch、run loop、session 持久化、memory consolidate、progress streaming 七个小节。
