# Miniclaw 学习文档（侧重 Agent 应用岗位）

> 目标：不是只会“把 miniclaw 跑起来”，而是把它学成你在 Agent 应用岗位面试中能讲清楚、讲深入、还能延展的问题库。

---

## 1. 先用一句话讲清 Miniclaw

### 面试版回答
Miniclaw 是一个超轻量的个人 AI Agent 框架，本质上是一个“可运行的 Agent 内核”：它把 LLM、工具调用、记忆、定时任务、聊天渠道、MCP 扩展这几类能力，用很小的代码体量整合成一个可部署的系统。

### 再深一点的回答
它的价值不在“会聊天”，而在于它提供了一个清晰的运行时：
- 用户消息如何进入系统
- 如何构造成 prompt/context
- 如何让 LLM 决定是否调用工具
- 工具结果如何回注到上下文
- 如何形成持续会话与持久记忆
- 如何把同一套 Agent 核心映射到 Telegram/Discord/Feishu 等渠道

这就是你学习 Agent 应用岗位最需要掌握的“系统层理解”。

---

## 2. 你要从哪些模块理解 Miniclaw

根据官方给出的项目结构，最关键的是：

```text
agent/
├── loop.py
├── context.py
├── memory.py
├── skills.py
├── subagent.py
└── tools/
skills/
channels/
bus/
cron/
heartbeat/
providers/
session/
config/
cli/
```

### 学习优先级
1. `agent/loop.py`
2. `agent/context.py`
3. `agent/memory.py`
4. `agent/tools/`
5. `providers/`
6. `channels/`
7. `session/`
8. `cron/` 与 `heartbeat/`

---

## 3. Miniclaw 的本质架构，你要怎么讲

### 3.1 它是一个事件驱动的 Agent Runtime
用户消息进入后，系统通常会经历：
1. 渠道接收消息
2. 路由到会话
3. 组装上下文
4. 调用模型
5. 模型决定直接回复，还是发起 tool call
6. 工具执行
7. 工具结果回填
8. 再次调用模型
9. 输出给用户
10. 更新 session / memory

### 3.2 为什么这很像“Agent OS”
因为它不是单轮 prompt，而是：
- 有输入层：channels
- 有编排层：loop / context / session
- 有执行层：tools / MCP
- 有状态层：memory / workspace
- 有后台调度：cron / heartbeat
- 有外部适配层：providers

面试时你可以说：
> Miniclaw 更像一个轻量级 Agent runtime，而不是单纯的聊天机器人，它的重点是把“感知-决策-执行-记忆”闭环工程化。

---

## 4. 各核心模块怎么理解

## 4.1 `agent/loop.py`
### 这是干什么的
它基本就是 Agent 的主循环。你要重点看：
- 输入消息怎么转成模型输入
- 返回结果里如何识别 tool calls
- 工具执行后如何把 observation 回塞给模型
- 循环什么时候停止

### 你要问自己的问题
- 它是单步调用还是多轮工具循环？
- 有没有最大步数限制？
- Tool call 失败如何处理？
- 是串行工具执行还是支持并行？
- 返回给用户的是最终回答，还是中间过程也会暴露？

### 面试常见问法
**问：Agent loop 和普通 chat completion 有什么区别？**

答：普通 chat completion 一次请求直接结束；Agent loop 会让模型多轮决定“要不要行动”，工具结果会成为下一轮 reasoning 的输入，因此它是一个闭环执行器而不是一次性生成器。

---

## 4.2 `agent/context.py`
### 这是干什么的
负责把系统提示、历史消息、工具描述、当前用户输入、工作区信息等组织成模型可消费的 prompt/context。

### 你要重点理解
- 它如何管理 token 上下文
- 是否会注入 tool schema
- 如何拼接历史消息
- 是否有 system / developer / user 分层
- 多模态输入是如何进入上下文的

### 面试延展
**问：为什么 context builder 在 Agent 里很关键？**

答：因为 Agent 的能力不是只由模型决定，而是由“模型看到什么”决定。Context builder 实际上决定了工具可见性、记忆是否生效、以及模型会如何规划下一步动作。

---

## 4.3 `agent/memory.py`
### 这是干什么的
负责持久记忆。你要看：
- 存什么
- 存多久
- 按 session 存还是按用户存
- 是原始对话历史还是提炼后的 memory
- 什么时候读 memory，什么时候写 memory

### 你要追问的点
- 它是“conversation history”还是“semantic memory”？
- Memory 有没有污染风险？
- 不同 channel 的身份如何对齐到同一个 memory 主体？
- 多实例时 memory 会不会串？

### 面试高频题
**问：短期会话历史和长期 memory 的区别是什么？**

答：短期历史主要服务当前上下文连贯性；长期 memory 主要服务跨会话个性化、长期任务、偏好与持久状态。前者是 token budget 问题，后者是状态管理问题。

---

## 4.4 `skills.py` 与 `skills/`
### 这是干什么的
它让 Agent 拥有预定义能力包。你可以把 skill 理解成：
- 可复用能力说明
- 可能包含工具使用规范
- 某些场景下包含流程型知识

### 你要会讲
Skill 不等于 Tool。
- Tool 是执行接口
- Skill 是使用策略、能力封装或任务模板

### 面试回答模板
> Tool 决定“能做什么”，Skill 决定“在什么场景下、用什么方式去做”。

---

## 4.5 `tools/`
### 本质
工具层是 Agent 从“会说”走向“会做”的关键。

### 重点理解
- 工具 schema 怎么暴露给 LLM
- 参数校验怎么做
- 返回值如何序列化
- 文件系统工具如何做安全约束
- shell 工具如何限制工作区边界

### 面试常见题
**问：为什么工具设计比 prompt 更重要？**

答：因为应用层 Agent 的上限很大程度由 action space 决定。Prompt 只能引导模型，工具才是真正把模型连接到外界执行环境的接口。

---

## 4.6 `providers/`
### 本质
Provider 层是模型适配器。它解决的问题是：
- 不同平台 API 形式不一样
- Tool call 协议不一样
- 多模态支持不一样
- 鉴权方式不一样

### 你要会讲
好的 Agent 框架会把 Provider 抽象成统一接口，这样 agent loop 不关心后面是 OpenAI、Anthropic、Gemini 还是本地 vLLM。

### 面试延展
**问：为什么 provider 抽象很重要？**

答：因为 Agent 的推理逻辑应该和底层模型供应商解耦，这样才能快速替换模型、做 A/B 测试、控制成本和提升稳定性。

---

## 4.7 `channels/`
### 本质
Channels 是输入输出层适配器。Telegram、Discord、Feishu、Slack、QQ 本质上都在做两件事：
- 把外部平台消息转成内部统一消息格式
- 把内部响应再转成平台可发送格式

### 你要关注
- 消息监听机制：Webhook、WebSocket、Socket Mode、Long Connection
- 身份映射：用户 ID 如何映射到内部 session
- 群聊策略：mention/open/allowlist
- 多媒体消息处理

### 面试题
**问：为什么同一个 Agent 核心可以接多个聊天平台？**

答：因为核心逻辑和交互渠道是解耦的。只要 channel adapter 把平台消息转成统一事件，后面都可以共用同一个 agent runtime。

---

## 4.8 `session/`
### 本质
Session 是上下文容器。你要搞清楚：
- 一个 session 如何定义
- 按用户、按会话窗口、按 channel，还是按 room 来分
- 它和 memory 的关系是什么

### 典型区分
- Session：短期交互态
- Memory：跨 session 持久态

---

## 4.9 `cron/` 与 `heartbeat/`
### 为什么重要
这是 Miniclaw 从“响应式 Agent”走向“主动式 Agent”的关键。

### 你要会讲
- `cron/` 代表明确调度
- `heartbeat/` 代表周期性唤醒与任务检查

### 面试亮点回答
> 许多所谓 Agent 其实只是被动聊天系统，而像 Miniclaw 这种带 heartbeat 和定时任务能力的系统，已经开始具备基础 autonomous behavior。

---

## 5. 你边复现边学习时，应该怎么拆任务

## 第 1 周：跑通最小闭环
任务：
- 安装 miniclaw
- `miniclaw onboard`
- 配好 provider
- `miniclaw agent`
- 记录一次完整交互链路

产出：
- 环境文档
- 配置文档
- CLI 运行截图

你要回答的问题：
- 为什么 miniclaw 不是单轮 chat？
- 从输入到输出的主流程是什么？

## 第 2 周：研究工具与 MCP
任务：
- 打开 web search
- 配置一个本地 filesystem MCP
- 观察 tool call 日志

产出：
- 一份 tool execution 流程图
- 一份 MCP 配置说明

你要回答的问题：
- Tool 和 MCP tool 的异同是什么？
- 工具失败会怎样影响 agent loop？

## 第 3 周：研究记忆与会话
任务：
- 对比不同 workspace / session
- 看 memory 文件或持久状态
- 尝试多轮任务连续执行

产出：
- memory/session 关系图
- 常见污染问题清单

你要回答的问题：
- 为什么 memory 既增强体验也带来安全问题？
- 多实例下如何避免状态串扰？

## 第 4 周：接入渠道并服务化
任务：
- 接 Telegram
- 跑 `miniclaw gateway`
- 配置 systemd 常驻

产出：
- 一份 channel adapter 分析
- 在线运行 demo

你要回答的问题：
- 为什么 channel 层必须和 agent 核心解耦？
- 线上部署时最重要的可观测性点是什么？

---

## 6. 面向 Agent 应用岗位，你必须会的问答

## Q1：Miniclaw 和 LangChain/AutoGen 这类框架有什么区别？
一个较好的回答：
> Miniclaw 更像一个轻量级、可部署的 agent runtime，强调少依赖、清晰架构、快速接入聊天平台和工具执行；而 LangChain 更偏应用编排与组件生态，AutoGen 更强调多智能体协作与对话式编排。Miniclaw 的优势在于工程闭环更短，更适合做个人 Agent、轻量服务和源码学习。

## Q2：为什么说 Miniclaw 适合学习 Agent？
> 因为它把 Agent 的关键组成部分都保留了：LLM、tool calling、memory、session、channel、MCP、heartbeat，但代码量比大型框架小很多，适合读源码和二次开发。

## Q3：Tool calling 在 Agent 里为什么关键？
> 因为没有工具，模型只能生成文本；有了工具，模型才有行动能力。Agent 的本质不是“回答问题”，而是“根据目标选择行动，再根据行动结果继续决策”。

## Q4：Memory 为什么既是能力点也是风险点？
> 因为 memory 提升了持续性和个性化，但也会引入污染、错误固化、跨用户串扰、以及 prompt injection 持久化的问题。

## Q5：MCP 为什么值得学？
> 因为 MCP 本质是在统一 Agent 与外部能力系统之间的协议，学会 MCP 就意味着你不只是会“用一个框架”，而是理解 Agent 的工具生态该如何标准化扩展。

## Q6：你会怎么提高一个 Agent 的稳定性？
> 我会从四层做：provider fallback、tool timeout / retry、workspace sandbox、安全 allowlist / permission、再加日志与 tracing。Agent 的失败很多不是模型错，而是外部依赖和状态管理出错。

## Q7：如何评价一个 Agent 项目是否工程化？
看这几件事：
- 是否有明确的 runtime loop
- 是否支持工具调用
- 是否支持会话和状态管理
- 是否有可观测性与日志
- 是否支持多环境/多实例部署
- 是否有权限边界和安全约束

---

## 7. 你要重点准备的“问题解决”清单

## 7.1 Provider 层问题
### 现象
- API key 正确但调用失败
- 模型名不匹配
- 不同 provider 的 tool call 行为不一致

### 你的排查思路
1. 先确认 provider 类型
2. 再确认 model 名是否符合该 provider 约定
3. 打开日志看请求前是否完成 provider 路由
4. 检查是否是上游 API 限流或认证失败

## 7.2 Tool 层问题
### 现象
- 模型说要用工具，但工具没执行
- 工具执行了，但结果没进入下一轮推理

### 排查思路
1. 看工具 schema 是否注册成功
2. 看参数校验是否通过
3. 看执行异常是否被吞掉
4. 看 tool result 是否写回 context

## 7.3 Channel 层问题
### 现象
- gateway 启动正常，但 Telegram/Discord 无响应

### 排查思路
1. Token 是否正确
2. allowFrom 是否正确
3. 平台的 intent / permission 是否打开
4. 收消息正常但发消息失败，还是压根没收到消息

## 7.4 Memory / Session 层问题
### 现象
- 不同用户串上下文
- 旧消息错误影响新任务

### 排查思路
1. session key 是怎么生成的
2. workspace 是否复用
3. 多实例是否共享同一状态目录
4. memory 是每用户、每 channel 还是全局

## 7.5 部署层问题
### 现象
- systemd 里能启动但很快退出
- 手动运行正常，后台运行失败

### 排查思路
1. `ExecStart` 路径是否正确
2. 环境变量是否在 service 内生效
3. 工作目录和读写权限是否正确
4. 用 `journalctl --user -u miniclaw-gateway -f` 看实时日志

---

## 8. 你应该给自己准备的源码阅读问题

看 `agent/loop.py` 时问：
- 模型输出是如何被判定为 tool call 的？
- 最大循环次数在哪定义？
- tool error 是 raise、return 还是 summary？

看 `context.py` 时问：
- prompt 由哪些片段组成？
- tool schema 注入在什么位置？
- 历史消息截断策略是什么？

看 `memory.py` 时问：
- memory 读写的触发点在哪？
- 是否有结构化存储？
- 是否区分长期/短期？

看 `channels/telegram.py` 时问：
- Telegram 的 incoming event 怎么映射到内部消息对象？
- 发送回复时是否支持 markdown / media？
- allowFrom 在哪里生效？

看 `providers/` 时问：
- provider 统一接口是什么？
- OpenAI-compatible 与非兼容 provider 的适配差异在哪？
- tool schema 是在哪层转换的？

---

## 9. 简历与面试怎么包装这段经历

## 简历写法 1：工程复现型
> Reproduced and deployed HKUDS Miniclaw, a lightweight autonomous agent framework, on Linux servers; configured multi-provider LLM backends, tool calling, MCP integration, Telegram gateway, and systemd-based persistent service.

## 简历写法 2：系统分析型
> Reverse-engineered Miniclaw’s agent runtime, including context construction, session/memory management, tool execution loop, provider abstraction, and channel adapters; documented the full architecture and troubleshooting workflow for production-style deployment.

## 简历写法 3：岗位导向型
> Built hands-on expertise in agent application engineering through Miniclaw reproduction, focusing on tool-use pipelines, MCP-based capability extension, multi-channel integration, sandboxed execution, and long-running agent service operations.

---

## 10. 你最终应该能讲出的“高质量总结”

> Miniclaw 让我理解了 Agent 应用不是一个 prompt 工程问题，而是一个 runtime engineering 问题。真正关键的是如何组织上下文、暴露工具、管理会话和记忆、处理异步渠道输入、以及把系统长期稳定运行起来。它虽然轻量，但覆盖了 Agent 系统的核心工程闭环，因此非常适合作为学习和展示 Agent 应用能力的项目。

