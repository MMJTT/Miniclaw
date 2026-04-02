# Miniclaw 源码精读路线图（Linux 复现 + Agent 岗位表达版）

> 适用对象：希望**边复现 Miniclaw、边吃透 Agent Runtime 设计、边准备简历/面试表达**的学习者。  
> 项目仓库：MMJTT/Miniclaw  
> 推荐方式：**源码安装 + 最小闭环运行 + 带问题阅读源码 + 做小实验验证理解**。

---

# 0. 你这一轮学习的最终目标

不是“把仓库跑起来”就结束，而是做到下面 4 件事：

1. **能复现**：在 Linux 服务器上把最小 Agent 跑通。
2. **能拆解**：知道 Miniclaw 的主循环、工具调用、上下文、记忆、渠道、Provider 是怎么拼起来的。
3. **能修改**：能自己加一个工具、换一个 Provider、改一个 prompt/context 行为。
4. **能讲清楚**：能把这个项目讲成一个“轻量 Agent Runtime/Kernel”，而不是“套壳聊天机器人”。

---

# 1. 整体阅读策略：先横向看系统，再纵向跟执行流

推荐按下面顺序读：

## 第一阶段：先建立全局图（半天）
先不要急着逐行啃代码。

优先看：
- README / Quick Start / 配置说明
- 仓库顶层目录结构
- `miniclaw/agent/`
- `miniclaw/tools/`
- `miniclaw/providers/`
- `miniclaw/channels/`
- `miniclaw/session/`
- `miniclaw/cron/`
- `miniclaw/heartbeat/`

这一阶段你的目标只有一个：

> **回答“这个 Agent 从消息输入到模型决策到工具执行到记忆更新到消息输出，到底经过了哪些模块？”**

---

## 第二阶段：沿一条请求执行链读源码（1~2 天）
选择最简单的入口，例如 CLI：

- 用户在终端输入一句话
- Agent 读取上下文
- 构造模型请求
- 模型决定直接回复 or 调工具
- 工具执行并返回结果
- Agent 继续推理
- 输出最终回答
- 必要时更新 session / memory

你要做的是：

> **顺着一条真实请求的生命周期读代码，而不是按文件名碎片化阅读。**

---

## 第三阶段：带问题精读核心模块（2~4 天）
此时开始逐个模块精读：
- Agent loop
- Context
- Memory
- Tools
- Providers
- Channels
- Session
- Heartbeat / Cron / Subagent / MCP

每读一个模块都问：
- 它解决的是什么工程问题？
- 为什么要单独抽成这一层？
- 如果没有这一层，系统会变成什么样？
- 这个设计对 Agent 应用落地有什么价值？

---

## 第四阶段：带着改造任务反向理解（1~3 天）
最有效的学习不是阅读，而是**带着一个小改动目标回去读源码**。

建议改造任务：
- 新增一个自定义工具
- 换一个模型 Provider
- 调整上下文构造逻辑
- 给 Agent 加一个最简单的状态记忆
- 添加一个小型 channel / webhook 入口

这一步会逼你真正看懂接口边界。

---

# 2. 最重要的系统观：把 Miniclaw 当作“Agent Runtime”而不是“聊天机器人”

你最好始终带着下面这张脑图去理解项目：

```text
User / Channel / CLI
        ↓
   Input Adapter
        ↓
 Session / Context Builder
        ↓
     Agent Loop
        ↓
   LLM Reasoning Step
   ↙             ↘
Direct Reply    Tool Call(s)
                    ↓
              Tool Runtime
                    ↓
              Observation Back
                    ↓
               Agent Continues
                    ↓
         Memory / Session Update
                    ↓
            Output to Channel
```

Miniclaw 的价值在于：
- 它把 **输入适配**、**上下文管理**、**决策循环**、**工具执行**、**记忆更新**、**多渠道输出** 拆开了。
- 所以它具备“Agent 系统”的基本骨架，而不是只有 prompt + LLM API。

---

# 3. 建议的源码精读顺序（非常关键）

下面这条顺序是我最推荐你的：

## Step 1：CLI 入口
先看 CLI 怎么启动 Agent。

你要搞懂：
- 命令行参数如何进入配置系统
- 配置如何决定 provider / model / workspace / channel
- CLI 如何把一次用户输入交给 Agent 核心

读法建议：
- 找 `miniclaw agent` 对应的命令实现
- 看它如何初始化配置、session、agent 实例
- 看它最后调用的是哪个“处理消息/运行一轮 agent”的函数

你要回答的问题：
- CLI 是不是只是一个输入适配层？
- 如果换成 Telegram/Feishu，Agent 核心逻辑是否复用？

**面试可讲点：**
> 我发现 Miniclaw 的 CLI 只是 agent runtime 的一个 adapter，核心推理与工具执行逻辑并不依赖终端本身，因此系统天然适合扩展到多渠道输入。

---

## Step 2：`agent/loop.py`
这是整个项目最值得啃的文件之一。

### 你要重点关注什么
1. 一轮 agent loop 的开始条件是什么
2. 如何组织 messages/context 给模型
3. 模型返回 tool call 时，系统如何分支
4. 工具结果如何回注到下一轮推理
5. 循环何时结束
6. 如何避免无限循环 / 失控调用
7. 有没有重试、超时、错误保护

### 你该问自己的问题
- 为什么 Agent 需要 loop，而不是单次 completion？
- 为什么“模型 → 工具 → observation → 模型”是 Agent 的核心闭环？
- 这个 loop 和 ReAct / Tool-augmented inference 的关系是什么？

### 你应该做的小实验
- 用一个会触发工具调用的问题运行 Agent
- 打日志，看一轮中调用了几个工具
- 故意让工具报错，观察 loop 如何处理异常
- 故意给 Agent 一个复杂任务，观察是否有最大步数/中止机制

### 你最后要能讲成什么
> Miniclaw 的核心不是 chat 接口，而是一个可控的 reasoning-execution loop。LLM 在其中不是“最终答案生成器”，而是一个基于上下文决定下一步行动的决策器；工具返回的 observation 会再进入下一轮推理，直到满足停止条件。

---

## Step 3：`agent/context.py`
这是很多人最容易忽略、但面试中非常加分的部分。

### 它的本质
Context 不是简单拼字符串，而是：
- 当前用户输入
- 历史对话
- 工具描述
- 系统提示词
- session 状态
- 可能的 memory 摘要
- 可能的 channel 元数据

一起构成模型当前可见的“工作记忆”。

### 你要看什么
- 系统 prompt 从哪来
- 历史消息如何裁剪
- 工具 schema 如何注入到模型上下文
- 记忆内容是否参与 prompt 构造
- 多模态/媒体信息如何被处理

### 你该问的问题
- 为什么 Agent 的表现经常不是模型能力不够，而是 context engineering 不够？
- 如果历史消息不控长，会发生什么？
- 如果工具说明写得差，会怎样影响 Agent 行为？

### 你做的小实验
- 改一条 system prompt
- 减少历史长度，看行为是否退化
- 修改工具描述文字，看工具调用倾向是否变化

### 面试可讲点
> 我在阅读 Miniclaw 时很关注 context builder，因为 Agent 成败很大程度上取决于“向模型暴露了什么状态与能力”，而不是只有底层模型强不强。Context 是 Agent 工程里的隐性控制面。

---

## Step 4：`agent/memory.py`
这是“Agent 和普通多轮聊天”的分水岭之一。

### 你要先建立的理解
Memory 不一定等于向量数据库。
在轻量 Agent 里，memory 往往先表现为：
- session 持久化
- 用户偏好摘要
- 长对话压缩
- 任务状态记录
- 工具执行结果保留

### 你重点看什么
- 什么时候写 memory
- memory 是原文存储、摘要存储，还是结构化存储
- memory 如何再次进入上下文
- memory consolidation 是否异步/延后
- 如何避免 memory 污染和重复写入

### 你该问的问题
- session history 和 long-term memory 有什么区别？
- 为什么 memory consolidation 重要？
- 如果 memory 写得太多，会带来哪些副作用？

### 你做的小实验
- 连续多轮对话，看用户偏好是否被保留
- 人为构造一段冗长对话，观察是否有压缩/合并行为
- 测试 memory 对后续任务选择的影响

### 面试可讲点
> 我把 Miniclaw 的 memory 理解为“有限上下文窗口之外的状态管理机制”。它解决的不是纯检索问题，而是如何把长期可复用信息以低 token 成本重新注入 Agent 推理过程。

---

## Step 5：`tools/`
这个目录决定 Agent 是否真正“能行动”。

### 你要看什么
- 工具接口如何定义
- 参数 schema 如何暴露给模型
- 执行权限/工作区限制如何做
- 工具返回值如何格式化为 observation
- 工具异常如何反馈给 loop

### 强烈建议你重点研究
- 文件读写类工具
- shell/命令类工具（如果有）
- 搜索类工具
- 任务/提醒类工具
- MCP 相关工具桥接

### 你该问的问题
- 为什么工具是 Agent 的 action space？
- 工具 schema 对模型决策有多大影响？
- 为什么文件工具和 shell 工具必须做好 workspace/sandbox 限制？

### 小实验
- 自己新增一个最小工具，例如 `get_gpu_status`
- 故意让工具参数 schema 不清晰，观察模型误调用
- 给工具加返回格式，比较模型后续利用效果

### 面试可讲点
> 我认为 Agent 工程里工具层的关键不是“工具多”，而是接口清晰、权限边界清楚、返回结果适合被下一轮推理消费。Miniclaw 的轻量化很适合学习这一层。

---

## Step 6：`providers/`
这是模型供应商抽象层。

### 它为什么重要
没有 provider abstraction，整个 Agent 会和某一家 API 强耦合。
有了这一层，系统才能：
- 切 OpenAI / Anthropic / Gemini / OpenRouter / Azure / DeepSeek 等
- 统一 tool call / message 格式
- 做模型替换与故障回退
- 降低业务层耦合

### 你要重点看什么
- provider 基类接口是什么
- 不同 provider 的 message / tool calling 差异如何被适配
- streaming / thinking / multimodal / cache control 这些能力在哪里接入
- 错误与重试怎么处理

### 你该问的问题
- 为什么不同模型厂商会影响 Agent 行为？
- tool calling 在不同 provider 上有哪些兼容问题？
- 如果我要支持本地 vLLM/ollama，该改哪一层？

### 面试可讲点
> Provider 层的意义是把“模型能力差异”从 Agent 业务逻辑里剥离出来。这样 Agent loop 关心的是抽象推理接口，而不是某一家 API 的具体字段。

---

## Step 7：`channels/`
这是输入输出适配层。

### 它的意义
一个成熟 Agent 不该只活在 CLI。
Channels 的作用是：
- 接收外部消息
- 解析媒体/附件
- 维护 reply/thread 语义
- 把 Agent 输出翻译成各平台可发送格式

### 你要重点看什么
- Telegram / Discord / Feishu / Slack 等 channel 的共同抽象
- 渠道差异：线程、私聊/群聊、媒体消息、富文本
- ACL / 路由 / bot 身份处理

### 你该问的问题
- 为什么 channel 必须和 agent core 解耦？
- 为什么渠道集成不是“前端问题”，而是 Agent 产品化问题？
- 频道输入会给 context 带来什么额外元数据？

### 面试可讲点
> 我把 channel 看作 agent 的 I/O adapter。核心 loop 不应该感知 Telegram 还是 Feishu，只应该处理统一的消息事件与 observation，因此渠道解耦是产品化部署的前提。

---

## Step 8：`session/`
Session 是你读懂“多轮”和“多用户”的关键。

### 你要看什么
- session key 如何生成
- 多渠道、多用户、多群聊如何隔离
- 历史消息如何存取
- session 生命周期怎么管理

### 你该问的问题
- session 和 memory 的边界是什么？
- 为什么 session 污染会让 Agent 产生错乱记忆？
- 多实例部署时 session 如何不打架？

### 面试可讲点
> Session 解决的是“当前会话上下文一致性”，memory 解决的是“长期可复用状态沉淀”。两者都叫状态，但职责不同。

---

## Step 9：`heartbeat/`、`cron/`、`subagent/`、`mcp/`
这是让 Miniclaw 从“被动问答工具”升级成“更像 Agent”的模块。

### Heartbeat
作用：
- 主动唤醒 Agent
- 推动 deferred task / reminder / follow-up
- 让 Agent 在没人发消息时也能做事

你要思考：
- 没有 heartbeat，Agent 是否只能被动响应？
- 主动行为如何避免打扰和失控？

### Cron
作用：
- 定时任务
- 提醒、轮询、周期性检查

你要思考：
- 定时能力为什么是很多个人 Agent 的核心功能？
- 时间区/重复执行/幂等问题怎么处理？

### Subagent
作用：
- 任务拆分
- 子代理协作
- 更复杂的计划执行

你要思考：
- 什么任务适合拆成 subagent？
- 子代理之间怎么共享上下文与结果？

### MCP
作用：
- 标准化外部工具/资源接入
- 让 Agent 扩展能力不必全写死在仓库内部

你要思考：
- 为什么 MCP 对 Agent 工程越来越重要？
- MCP 和内置 tools 的边界是什么？

### 面试可讲点
> 我认为 heartbeat、cron、subagent、MCP 这几层是 Miniclaw 从“tool-augmented chatbot”走向“agent runtime”的关键扩展点：它们分别引入了主动性、调度、任务分解和标准化工具生态。

---

# 4. 你可以按什么“任务链”去跟代码

下面给你 6 条最值得做的追踪链。

## 链路 A：最小消息闭环
目标：搞懂最基本 agent loop。

追踪：
- CLI 输入一句话
- 路由到 Agent
- 构造 context
- 调 provider
- 得到 direct answer
- 返回终端

---

## 链路 B：工具调用闭环
目标：搞懂 Agent 怎么“行动”。

追踪：
- 用户提出需要工具的问题
- 模型输出 tool call
- tool runtime 执行
- 返回 observation
- 模型继续推理
- 输出最终结果

---

## 链路 C：跨轮状态闭环
目标：搞懂 session 和 memory。

追踪：
- 用户连续多轮聊天
- session 如何保存历史
- memory 如何抽取/更新
- 下一轮如何重新注入

---

## 链路 D：换模型 Provider
目标：搞懂抽象层。

追踪：
- 从 OpenAI 改到 OpenRouter / Anthropic / Azure
- 看配置改了什么
- 看 provider 适配层改了什么
- 看 Agent loop 是否无需改动

---

## 链路 E：换输入渠道
目标：搞懂 channel adapter。

追踪：
- 从 CLI 切到 Telegram
- 看渠道层处理了哪些 I/O 细节
- 看核心 loop 是否几乎不变

---

## 链路 F：定时任务/主动唤醒
目标：搞懂 Agent 的“非被动性”。

追踪：
- 创建定时任务
- cron 触发
- heartbeat/agent 被唤醒
- 执行任务并发出消息

---

# 5. 建议你做的 8 个“边学边改”实验

这些实验非常适合写在学习记录里，也适合面试时当项目理解证据。

## 实验 1：新增一个 Linux 服务器诊断工具
例如：
- 查看 GPU 使用率
- 查看当前 conda 环境
- 查看磁盘空间

目标：
- 学工具接口
- 学 schema
- 学 observation 设计

---

## 实验 2：把一个工具的说明改得更清晰
对比修改前后模型调用命中率。

目标：
- 理解工具描述对 Agent 行为的影响

---

## 实验 3：缩短历史上下文
看复杂任务表现是否明显下降。

目标：
- 理解 context budget 的价值

---

## 实验 4：人为构造 memory 污染
例如给 Agent 注入错误偏好，观察后续是否被长期记住。

目标：
- 理解 memory 风险与清洗需求

---

## 实验 5：切换两个 provider 做对比
比较：
- 工具调用稳定性
- 响应速度
- 格式遵从性
- 成本

目标：
- 形成“模型选择影响 Agent 工程”的意识

---

## 实验 6：接一个简单 MCP server
哪怕只接一个最简单的资源/工具。

目标：
- 理解 MCP 在扩展生态中的位置

---

## 实验 7：把 Agent 改成 systemd 常驻服务
目标：
- 学 Linux 部署
- 学日志排错
- 学 daemon/service 化

---

## 实验 8：写一份 trajectory 观察日志
记录一条完整 agent 执行轨迹：
- 用户输入
- 工具调用
- observation
- 最终输出
- 你对失败点的分析

目标：
- 面试时最加分
- 也能帮助你后续做 Agent 安全分析

---

# 6. 你在学习时最该追问的 15 个问题

1. 为什么 Agent 需要 loop，而不是单轮 LLM 调用？
2. prompt/context builder 在 Agent 中到底占多大权重？
3. 工具 schema 如何影响模型的行动选择？
4. 为什么 observation 的格式设计很关键？
5. session 和 memory 的职责边界是什么？
6. memory 该在什么时候写入、什么时候读取？
7. 为什么 provider abstraction 能显著提高可维护性？
8. 为什么 channel adapter 一定要和 core decouple？
9. Agent 如何避免无限循环与工具滥用？
10. 文件/命令工具为什么必须有 workspace 或 sandbox 限制？
11. heartbeat 和 cron 为什么会让系统更像真正 Agent？
12. MCP 为什么会成为 Agent 工程的重要接口层？
13. 一个 Agent 项目怎样才算“工程化”，而不只是 demo？
14. Miniclaw 的轻量化是优势还是限制？在哪些场景分别体现？
15. 如果让你把 Miniclaw 用于企业内部 Agent，你最先加哪三层能力？

---

# 7. 面向 Agent 应用岗位的“模块化表达模板”

下面这些表达你可以直接练。

## 表达 1：项目整体定位
> 我把 Miniclaw 理解为一个超轻量 Agent Runtime。它不是只做聊天，而是把输入适配、上下文构造、LLM 决策循环、工具调用、状态管理、定时调度和多渠道接入拆分成可维护模块，所以很适合作为 Agent 工程学习样本。

## 表达 2：为什么这个项目适合学习 Agent
> 相比大型框架，Miniclaw 的代码量更小，但 Agent 的关键部件都在，因此我可以更快建立从请求进入到工具执行再到状态更新的全链路理解。

## 表达 3：你学到了什么
> 我在复现过程中重点研究了 agent loop、context builder、tool schema、session/memory 分工、provider abstraction 和 channel adapter 这些模块，理解了一个 Agent 系统怎样从单轮问答扩展成可执行、可部署、可多渠道接入的应用。

## 表达 4：你做了什么改造
> 我在 Linux 服务器上完成了 Miniclaw 的源码部署，并围绕工具扩展、模型切换、服务常驻和日志排错做了工程化实践，还针对关键模块沉淀了源码阅读和故障定位文档。

## 表达 5：你为什么能胜任 Agent 应用岗位
> 我不仅能调用模型 API，也能从运行时角度理解 Agent 的输入输出、上下文控制、工具执行、安全边界和部署维护，这使我更适合做面向真实场景的 Agent 应用开发与优化。

---

# 8. 简历可写版本（中文）

## 版本 A：偏工程实践
- 在 Linux 服务器上复现并源码级拆解 HKUDS Miniclaw，完成配置管理、模型 Provider 接入、工具/MCP 扩展、会话与记忆机制分析，以及 systemd 常驻部署与日志排错。

## 版本 B：偏 Agent 理解
- 基于 HKUDS Miniclaw 系统性研究轻量级 Agent Runtime，深入分析 agent loop、context engineering、tool calling、session/memory 管理、multi-channel adapter 与定时调度机制，并沉淀复现与源码学习文档。

## 版本 C：偏岗位匹配
- 复现并研究开源 Agent 框架 Miniclaw，围绕多模型接入、工具执行链路、上下文管理、长期状态维护与渠道集成开展工程实践，可独立完成 Agent 应用的部署、调试与模块扩展。

---

# 9. 面试常见追问与答题骨架

## 问：Miniclaw 和普通聊天机器人最大的区别是什么？
答题骨架：
- 普通聊天机器人以“单轮/多轮文本生成”为主
- Miniclaw 有显式工具调用与执行闭环
- 有 session/memory 状态管理
- 有 channel / cron / heartbeat / MCP 等外部系统能力
- 所以更接近可执行的 Agent runtime

---

## 问：这个项目里你觉得最关键的模块是什么？
答题骨架：
- `agent/loop.py`
- 因为它连接了模型推理、工具执行和停止条件
- 真正决定 Agent 是不是“能行动而且可控”

---

## 问：你最关注的工程问题是什么？
答题骨架：
- context 控制
- 工具权限边界
- session/memory 污染
- 多 provider 兼容
- Linux 常驻部署与排错

---

## 问：如果让你继续优化 Miniclaw，你会做什么？
答题骨架：
- 更强的轨迹可观测性
- 更清晰的 memory 策略接口
- 更严格的 sandbox / permission policy
- 更稳定的 tool orchestration / subagent coordination

---

# 10. 建议你的实际执行节奏（7 天版）

## Day 1
- 读 README
- 在 Linux 跑最小闭环
- 梳理目录结构

## Day 2
- 跟 CLI → agent loop 链路
- 画一张自己的执行流程图

## Day 3
- 精读 context / session
- 做上下文裁剪实验

## Day 4
- 精读 tools
- 自己加一个 Linux 工具

## Day 5
- 精读 memory / heartbeat / cron
- 做一个简单 reminder 或周期任务实验

## Day 6
- 精读 providers / channels / MCP
- 试一次模型切换或渠道接入

## Day 7
- 整理项目表达
- 写简历 bullet
- 写一页面试 Q&A
- 输出一条完整 trajectory 分析记录

---

# 11. 最后给你的核心提醒

你在学 Miniclaw 时，千万不要只停留在：
- 会安装
- 会配置 API key
- 会运行命令

真正有价值的是把它理解成一个可拆解的 Agent Runtime：

- **为什么要有 loop**
- **为什么要有 tools**
- **为什么要有 context builder**
- **为什么 session 和 memory 要分开**
- **为什么 provider 和 channel 都需要抽象层**
- **为什么调度、主动唤醒、MCP 会让它更像真实 Agent**

当你能把这些问题讲清楚时，这个项目就不仅能写在简历上，而且能变成你面试里真正有说服力的代表项目。

---

# 12. 你的下一步动作（建议直接执行）

1. 在 Linux 服务器上按复现文档完成源码安装
2. 跑通最小 CLI Agent
3. 先读 `CLI → agent/loop.py → context.py → tools/`
4. 自己新增一个 Linux 诊断工具
5. 写一条完整 agent trajectory 日志
6. 再回头读 memory / provider / channel / heartbeat / cron / MCP
7. 最后把学习结果整理成 3 条简历 bullet + 5 个面试问答

