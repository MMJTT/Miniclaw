from __future__ import annotations

import html
import json
import re
from pathlib import Path
from textwrap import dedent

from bs4 import BeautifulSoup, Tag


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "miniclaw_integrated_source_annotations_report_light.html"
OUTPUT = ROOT / "Miniclaw_Codex.html"


GLOSSARY = [
    {
        "term": "Agent loop",
        "brief": "模型与工具反复交互，直到拿到最终结果的执行闭环。",
        "definition": "Agent loop 指 Agent 每一轮先看上下文，再决定是直接回答还是调用工具，拿到工具结果后继续下一轮推理，直到满足停止条件。它比普通单次聊天多了“行动与观察”的闭环。",
        "aliases": ["agent loop", "Agent Loop"],
        "related": ["Tool calling", "Observation", "Action space"],
    },
    {
        "term": "Context window",
        "brief": "模型一次最多能看到的输入容量。",
        "definition": "Context window 是模型在一次调用中可处理的总输入上限，里面既包括系统提示、历史消息，也包括工具结果和用户输入。超出后就必须裁剪、摘要或延后加载。",
        "aliases": ["context window", "Context Window"],
        "related": ["Token budgeting", "Summarization", "Selective retrieval"],
    },
    {
        "term": "Token budgeting",
        "brief": "在有限上下文里决定哪些信息值得保留的策略。",
        "definition": "Token budgeting 可以理解成上下文预算管理。它关注哪些内容该常驻、哪些内容该摘要、哪些内容该按需读取，从而把有限的 context window 用在最关键的信息上。",
        "aliases": ["token budgeting", "context budget"],
        "related": ["Context window", "Selective retrieval", "Summarization"],
    },
    {
        "term": "Session",
        "brief": "当前会话的原始交互轨迹与边界。",
        "definition": "Session 表示一次会话范围内的消息历史，通常用于维持当前对话的连续性。它更像短期上下文与审计记录，而不是长期知识库。",
        "aliases": ["session", "Session history"],
        "related": ["Memory", "Persistent memory", "Consolidation"],
    },
    {
        "term": "Memory",
        "brief": "跨轮或跨会话保留下来的长期可复用信息。",
        "definition": "Memory 是 Agent 用来保存长期事实、偏好、任务状态或历史摘要的持久状态层。它不是完整对话回放，而是经过筛选和提炼后仍值得继续使用的信息。",
        "aliases": ["memory", "long-term memory"],
        "related": ["Session", "Persistent memory", "Consolidation"],
    },
    {
        "term": "Consolidation",
        "brief": "把冗长会话压缩成更稳定、更便宜的记忆形式。",
        "definition": "Consolidation 是把最近一段会话中的有效事实和阶段性结论提炼出来，写入长期记忆或历史摘要的过程。它的目标不是复述全部对话，而是降低后续 token 成本并保留真正有价值的信息。",
        "aliases": ["consolidation", "memory consolidate", "memory consolidation"],
        "related": ["Memory", "Summarization", "Token budgeting"],
    },
    {
        "term": "Tool calling",
        "brief": "让模型不只生成文字，还能触发可执行动作。",
        "definition": "Tool calling 是指模型按既定 schema 选择某个工具并传入参数，系统执行后再把结果回传给模型。这样 Agent 才能从“会说”扩展到“会做”。",
        "aliases": ["tool calling", "tool call", "tool calls"],
        "related": ["Tool registry", "Action space", "Observation"],
    },
    {
        "term": "Tool registry",
        "brief": "统一管理工具定义、能力边界与执行入口的注册表。",
        "definition": "Tool registry 可以理解成 Agent 的工具清单和执行目录。它负责告诉模型有哪些工具可用，也负责把模型选中的工具映射到真正的执行逻辑。",
        "aliases": ["tool registry", "ToolRegistry"],
        "related": ["Tool calling", "Action space", "Sandboxing"],
    },
    {
        "term": "Provider abstraction",
        "brief": "把不同模型供应商的差异收敛到统一接口。",
        "definition": "Provider abstraction 负责隐藏不同模型 API 在消息格式、tool schema、流式输出、多模态等方面的差异，让上层 Agent loop 不必为每家供应商重写核心逻辑。",
        "aliases": ["provider abstraction", "provider abstraction layer"],
        "related": ["Streaming", "Multimodal", "Tool calling"],
    },
    {
        "term": "Channel adapter",
        "brief": "把不同聊天平台的消息协议转换成统一内部事件。",
        "definition": "Channel adapter 是输入输出层的协议适配器。它把 Telegram、Slack、Feishu 等外部平台消息转成统一内部格式，再把内部回复转换回各平台可发送的格式。",
        "aliases": ["channel adapter", "channel adapters"],
        "related": ["Dispatch", "Runtime context", "Session"],
    },
    {
        "term": "MCP",
        "brief": "Model Context Protocol，连接外部工具生态的标准化接口。",
        "definition": "MCP 是一种让 Agent 通过统一协议接入外部工具服务器的方式。它的价值在于把能力扩展做成标准接口，而不是为每个工具都写一套私有接入逻辑。",
        "aliases": ["MCP", "Model Context Protocol"],
        "related": ["Tool calling", "Provider abstraction", "Subagent"],
    },
    {
        "term": "Subagent",
        "brief": "被主 Agent 派出去处理子任务的辅助执行单元。",
        "definition": "Subagent 可以看成主 Agent 的任务分身。主 Agent 把局部任务交给它处理，再接收结果，从而减轻主上下文负担或提升任务并行度。",
        "aliases": ["subagent", "Subagent", "child agent"],
        "related": ["Agent loop", "Dispatch", "Action space"],
    },
    {
        "term": "Heartbeat",
        "brief": "系统定期被唤醒执行检查或后台任务的机制。",
        "definition": "Heartbeat 让 Agent 即使没有新的用户消息，也能按周期检查待办、触发例行任务或回传状态。它是很多长期运行 Agent 具备主动性的基础。",
        "aliases": ["heartbeat", "Heartbeat"],
        "related": ["Cron", "Dispatch", "Streaming"],
    },
    {
        "term": "Cron",
        "brief": "按照明确时间规则执行任务的调度方式。",
        "definition": "Cron 是定时任务调度的经典机制，常用于“每天 9 点执行一次”这类明确计划。对于 Agent 系统来说，它让任务从临时触发变成可规划执行。",
        "aliases": ["cron", "Cron"],
        "related": ["Heartbeat", "Dispatch", "Subagent"],
    },
    {
        "term": "Prompt injection",
        "brief": "通过输入内容偷偷改变模型指令层的攻击或污染。",
        "definition": "Prompt injection 是指外部内容伪装成更高优先级的指令，诱导模型忽略原规则、泄漏信息或执行不该做的动作。它是 Agent 系统里非常典型的安全风险。",
        "aliases": ["prompt injection", "Prompt Injection"],
        "related": ["Context pollution", "Runtime context", "Sandboxing"],
    },
    {
        "term": "Context pollution",
        "brief": "无关、错误或恶意内容进入上下文后影响后续决策。",
        "definition": "Context pollution 可以理解成上下文被脏数据污染。它可能来自错误工具结果、对抗性输入、异常历史消息或不受控的记忆写入，最终让模型做出偏离真实任务的判断。",
        "aliases": ["context pollution", "poison context"],
        "related": ["Prompt injection", "Summarization", "Observation"],
    },
    {
        "term": "Selective retrieval",
        "brief": "不是把所有历史都塞回去，而是只取当前最相关的部分。",
        "definition": "Selective retrieval 指系统在构造上下文时有选择地取回最相关的信息，而不是把全部记忆或全部文档直接回灌。这是控制 token 成本和减少噪声的关键手段。",
        "aliases": ["selective retrieval", "selective loading"],
        "related": ["Token budgeting", "Memory", "Summarization"],
    },
    {
        "term": "Summarization",
        "brief": "把长内容压缩成更短但仍保留关键信息的表示。",
        "definition": "Summarization 就是摘要化。它的作用不是简单缩短文本，而是提炼出对后续任务仍然重要的事实、状态和结论，减少上下文负担。",
        "aliases": ["summarization", "summary"],
        "related": ["Consolidation", "Token budgeting", "Selective retrieval"],
    },
    {
        "term": "Runtime context",
        "brief": "本轮运行环境带来的元数据，如时间、渠道和会话来源。",
        "definition": "Runtime context 指当前这一轮调用附带的环境信息，例如当前时间、聊天渠道、chat id、message id 等。它帮助模型理解场景，但通常不应被当成新的指令层。",
        "aliases": ["runtime context", "runtime metadata"],
        "related": ["Session", "Channel adapter", "Prompt injection"],
    },
    {
        "term": "Streaming",
        "brief": "边生成边返回结果，而不是等全部完成再显示。",
        "definition": "Streaming 是把模型输出或中间进度持续推送给前端或渠道端的机制。它既提升交互体验，也提升系统可观测性，尤其适合长推理和慢工具场景。",
        "aliases": ["streaming", "progress streaming"],
        "related": ["Observation", "Dispatch", "Tool calling"],
    },
    {
        "term": "Dispatch",
        "brief": "把输入事件分发到正确处理路径的调度动作。",
        "definition": "Dispatch 可以理解成消息分发与任务派发。它决定一条输入应该进入哪个处理函数、是否需要加锁、是否并发执行，以及结果最后要发回哪里。",
        "aliases": ["dispatch", "Dispatch"],
        "related": ["Channel adapter", "Session", "Subagent"],
    },
    {
        "term": "Multimodal",
        "brief": "同时处理文本、图片等多种输入模态的能力。",
        "definition": "Multimodal 指系统不只接收纯文本，还能处理图片、音频或其他媒体。对于 Agent 来说，它意味着上下文构造和 provider 适配都要支持不止一种输入格式。",
        "aliases": ["multimodal", "multi-modal"],
        "related": ["Provider abstraction", "Streaming", "Runtime context"],
    },
    {
        "term": "Skill loader",
        "brief": "负责发现、筛选并向模型暴露可用技能文档的模块。",
        "definition": "Skill loader 用来扫描 workspace 和内置目录中的技能文件，把常驻技能与按需技能区分开，让模型知道“有哪些能力说明可读”，而不是把所有技能正文一次性塞进 prompt。",
        "aliases": ["skill loader", "skills loader", "SkillsLoader"],
        "related": ["Selective retrieval", "Token budgeting", "Tool registry"],
    },
    {
        "term": "Persistent memory",
        "brief": "写入文件或存储层后，可以跨会话继续使用的记忆。",
        "definition": "Persistent memory 指已经落到文件或数据库中的长期记忆。它和临时存在于上下文窗口里的短期信息不同，系统下次启动或新会话中仍可能读取它。",
        "aliases": ["persistent memory", "Persistent Memory"],
        "related": ["Memory", "Session", "Consolidation"],
    },
    {
        "term": "Sandboxing",
        "brief": "限制工具可访问范围，避免 Agent 随意触碰危险资源。",
        "definition": "Sandboxing 是对文件、shell、网络或系统能力进行边界约束的安全机制。它的目标不是让 Agent 什么都不能做，而是让它只能在明确许可的范围内行动。",
        "aliases": ["sandboxing", "sandbox"],
        "related": ["Tool registry", "Prompt injection", "Action space"],
    },
    {
        "term": "Observation",
        "brief": "工具执行后返回给模型的外部世界反馈。",
        "definition": "Observation 指 Agent 执行动作后拿到的结果，例如网页内容、命令输出或文件读取结果。模型必须看到这些 observation，才能决定下一步该怎么做。",
        "aliases": ["observation", "tool result"],
        "related": ["Tool calling", "Agent loop", "Streaming"],
    },
    {
        "term": "Action space",
        "brief": "Agent 当前被允许采取的全部动作集合。",
        "definition": "Action space 可以理解成“模型现在能做哪些事”的边界。它通常由工具注册、权限限制和运行环境共同决定，直接影响 Agent 的上限与风险面。",
        "aliases": ["action space", "actions"],
        "related": ["Tool registry", "Sandboxing", "Subagent"],
    },
]


GLOSSARY_CATEGORY_LABELS = {
    "agent-runtime": "Agent Runtime",
    "context-memory": "上下文与记忆",
    "finance-qa": "财报问答",
    "reliability-eval": "可信度与评测",
}


ADDITIONAL_GLOSSARY = [
    {
        "term": "Grounding",
        "brief": "回答是否真正站在证据文本上，而不是凭空补全。",
        "definition": "Grounding 指答案中的判断、数字和结论能否回到原始材料中找到依据。对财报问答来说，grounded answer 意味着它能指出数字来自哪张表、哪段 management discussion 或哪一条指引。",
        "aliases": ["grounding", "grounded answer", "基于证据", "有依据回答"],
        "related": ["Citation", "Source of truth", "Hallucination"],
        "category": "reliability-eval",
        "scene": "在财报问答里，它决定模型是在复述真实财报信息，还是在做似是而非的补全。",
        "miniclaw": "适合由 tool result、recent session 和原文 chunk 共同支撑，而不是只依赖 MEMORY.md。",
    },
    {
        "term": "Citation",
        "brief": "把答案里的结论指回具体证据位置。",
        "definition": "Citation 是引用定位。对财报助手来说，好的 citation 不只是说“来自年报”，而是最好能定位到具体章节、表格、页码、时间点或管理层原话。",
        "aliases": ["citation", "引用", "证据引用"],
        "related": ["Grounding", "Evidence span", "Source of truth"],
        "category": "reliability-eval",
        "scene": "如果一个长答案能带引用，用户更容易判断它是不是在胡说。",
        "miniclaw": "可以把 citation 设计成工具结果的一部分，再让 ContextBuilder 把它和回答一起组织。",
    },
    {
        "term": "Hallucination",
        "brief": "模型给出看似流畅但实际上没有证据支持的内容。",
        "definition": "Hallucination 就是幻觉。它最危险的地方在于语句往往很顺，但数字、时间、条款或因果关系并没有来自真实材料。",
        "aliases": ["hallucination", "幻觉"],
        "related": ["Grounding", "Source of truth", "Context pollution"],
        "category": "reliability-eval",
        "scene": "财报问答里最典型的幻觉是编造同比、曲解指引区间、把非 GAAP 指标当成 GAAP 指标。",
        "miniclaw": "降低幻觉的关键不是只靠 memory，而是让原文 observation 和证据块优先进入上下文。",
    },
    {
        "term": "Source of truth",
        "brief": "最终必须回到的权威信息来源。",
        "definition": "Source of truth 指某个问题最终应该以什么材料为准。对财报场景来说，通常是原始年报、季报、8-K、电话会纪要或公司正式披露，而不是模型过去记住的一段摘要。",
        "aliases": ["source of truth", "权威来源", "一手证据"],
        "related": ["Grounding", "Citation", "Memory"],
        "category": "reliability-eval",
        "scene": "当 memory 和原文冲突时，应该永远以 source of truth 为准。",
        "miniclaw": "Miniclaw 里的 MEMORY.md 更适合做导航层，不适合取代财报原文。",
    },
    {
        "term": "Evidence span",
        "brief": "支持答案的一小段精确证据文本。",
        "definition": "Evidence span 是从长文档里截出来的精确证据片段。它比“整份财报都算证据”更实用，因为模型和用户都需要知道到底是哪几句话支持当前结论。",
        "aliases": ["evidence span", "证据片段"],
        "related": ["Citation", "Chunking", "Grounding"],
        "category": "reliability-eval",
        "scene": "财报问答里，一个好的 long answer 往往应该由多个 evidence spans 串起来。",
        "miniclaw": "最适合通过工具检索后回灌成 tool result，再进入下一轮生成。",
    },
    {
        "term": "Chunking",
        "brief": "把长文档切成较小片段，便于检索和注入上下文。",
        "definition": "Chunking 就是切块。长财报很难整份塞进 context window，所以通常要按章节、表格、段落或主题切块，再决定哪些块值得放进当前轮上下文。",
        "aliases": ["chunking", "切块", "文档切分"],
        "related": ["Selective retrieval", "Evidence span", "Context window"],
        "category": "context-memory",
        "scene": "如果切块太粗，答案会模糊；切块太细，又容易丢失上下文关系。",
        "miniclaw": "现有结构里最自然的接法是让外部检索工具或 MCP 先完成 chunk 选择，再把结果交给主 loop。",
    },
    {
        "term": "Retrieval",
        "brief": "在大量资料中找出当前问题真正相关的内容。",
        "definition": "Retrieval 是检索。它的重点不是把所有历史和所有文档都拿回来，而是尽量只拿当前问题最相关、最可靠、最值得进入上下文的部分。",
        "aliases": ["retrieval", "检索"],
        "related": ["Selective retrieval", "Reranking", "Chunking"],
        "category": "context-memory",
        "scene": "财报问答里，retrieval 常常决定模型先看到利润表、现金流量表还是 management discussion。",
        "miniclaw": "可以由工具层或 MCP 层完成，再通过 tool results 回灌给 ContextBuilder。",
    },
    {
        "term": "Reranking",
        "brief": "把初步找回的片段重新排序，保留最值得看的证据。",
        "definition": "Reranking 是检索后的第二次筛选。它关注的不是“有没有找到”，而是“找到的 10 段里哪 3 段最该进上下文”。",
        "aliases": ["reranking", "重排序"],
        "related": ["Retrieval", "Token budgeting", "Evidence span"],
        "category": "context-memory",
        "scene": "长财报里同一个词会在很多地方出现，reranking 能减少把噪声段落塞给模型。",
        "miniclaw": "如果后续要增强财报问答，这是很值得放进工具层或 provider 前处理层的一步。",
    },
    {
        "term": "Working memory",
        "brief": "当前任务临时需要记住的短期状态。",
        "definition": "Working memory 更接近任务中的临时草稿本，例如当前公司、季度、还没完成的比较维度、刚读到的表格位置。它通常很重要，但并不适合长期保存。",
        "aliases": ["working memory", "工作记忆"],
        "related": ["Session", "Episodic memory", "Semantic memory"],
        "category": "context-memory",
        "scene": "财报多轮追问时，它负责维持“我们现在讨论的是哪家公司、哪个季度、哪个口径”。",
        "miniclaw": "最接近 Session.get_history() 和当前轮 observation 的组合层。",
    },
    {
        "term": "Episodic memory",
        "brief": "记录一次任务过程中的阶段性事件和中间结论。",
        "definition": "Episodic memory 可以理解成事件记忆，关注的是“发生过什么、看过什么、已经确认过什么”，而不是永恒稳定事实。",
        "aliases": ["episodic memory", "事件记忆"],
        "related": ["Working memory", "Semantic memory", "Consolidation"],
        "category": "context-memory",
        "scene": "比如已经确认某家公司本季度毛利率改善来自产品结构变化，这类阶段性结论更像 episodic memory。",
        "miniclaw": "很适合映射到 HISTORY.md 这种面向阶段总结的层。",
    },
    {
        "term": "Semantic memory",
        "brief": "相对稳定、可长期复用的知识与偏好。",
        "definition": "Semantic memory 是语义层的长期记忆，通常装用户偏好、长期稳定事实、固定输出格式或已经反复验证过的知识。",
        "aliases": ["semantic memory", "语义记忆"],
        "related": ["Persistent memory", "Episodic memory", "Memory"],
        "category": "context-memory",
        "scene": "例如用户总是偏好先看收入、利润、现金流三块，或者固定要表格化输出，这些更适合放语义层。",
        "miniclaw": "最接近 MEMORY.md 这一层，但高风险事实仍要回到原文验证。",
    },
    {
        "term": "Benchmark",
        "brief": "用一组可重复任务和指标来评估系统表现。",
        "definition": "Benchmark 不只是给模型打分，更是明确系统在什么任务上、用什么数据、看哪些指标来比较不同方案。对 Miniclaw 这种 runtime，benchmark 也要覆盖成本、延迟、引用质量和记忆收益。",
        "aliases": ["benchmark", "评测基准", "基准测试"],
        "related": ["Grounding", "Hallucination", "Token budgeting"],
        "category": "reliability-eval",
        "scene": "财报问答 benchmark 最好能同时看准确率、证据定位、长答案覆盖和 token 成本。",
        "miniclaw": "因为它不只是模型壳，还包含 session、memory、tooling，所以 benchmark 也要看系统链路。",
    },
    {
        "term": "10-K",
        "brief": "美国上市公司年度报告，信息最完整、最适合做长期分析。",
        "definition": "10-K 是美国上市公司向 SEC 提交的年度报告，通常包含业务概况、风险因素、管理层讨论与分析、财务报表及附注等，是财报问答最重要的一手材料之一。",
        "aliases": ["10-k", "年报", "10K"],
        "related": ["MD&A", "Income statement", "Balance sheet"],
        "category": "finance-qa",
        "scene": "如果你问公司年度收入结构、风险因素或资本开支变化，10-K 往往是首要来源。",
        "miniclaw": "适合被切成章节和表格块，由工具检索后再进入上下文。",
    },
    {
        "term": "10-Q",
        "brief": "美国上市公司季度报告，适合看最近一个季度的变化。",
        "definition": "10-Q 是季度报告，信息粒度比 10-K 更聚焦近期经营变化，常用于追问季度收入、利润率、库存、现金流和管理层最新口径。",
        "aliases": ["10-q", "季报", "10Q"],
        "related": ["10-K", "QoQ", "YoY"],
        "category": "finance-qa",
        "scene": "如果你问“这家公司本季度和上季度相比发生了什么变化”，10-Q 通常比 10-K 更直接。",
        "miniclaw": "多轮财报问答时，recent session 可先记录当前聚焦的是哪个季度，再回查 10-Q。",
    },
    {
        "term": "8-K",
        "brief": "公司临时重大事项披露，用来补充财报之外的重要事件。",
        "definition": "8-K 是重大事项临时报告，比如并购、管理层变动、融资、重大合同或业绩预告更新。很多影响财报理解的重要事件并不只写在 10-K/10-Q 里。",
        "aliases": ["8-k", "重大事项披露", "8K"],
        "related": ["Guidance", "Earnings call", "Source of truth"],
        "category": "finance-qa",
        "scene": "当用户问“为什么财报前后口径突然变了”，8-K 往往是重要补充来源。",
        "miniclaw": "适合与财报正文一起检索，避免只看报表而忽略重大事件。",
    },
    {
        "term": "Earnings call",
        "brief": "财报电话会，常包含管理层解释和分析师追问。",
        "definition": "Earnings call 是公司发布财报后的电话会或业绩说明会。它常常提供报表之外的解释口径、前瞻指引和管理层语气信息。",
        "aliases": ["earnings call", "财报电话会", "业绩说明会"],
        "related": ["Guidance", "MD&A", "10-Q"],
        "category": "finance-qa",
        "scene": "如果你问“管理层为什么认为利润率会改善”，电话会原话常比财报正文更直接。",
        "miniclaw": "适合作为 tool result 的独立来源，与正式披露文件交叉验证。",
    },
    {
        "term": "MD&A",
        "brief": "Management Discussion and Analysis，管理层讨论与分析。",
        "definition": "MD&A 是财报里解释业务、业绩变化、风险和流动性的核心章节。它往往是“数字背后的原因”最集中出现的地方。",
        "aliases": ["md&a", "management discussion and analysis", "管理层讨论与分析"],
        "related": ["10-K", "10-Q", "Guidance"],
        "category": "finance-qa",
        "scene": "问“收入为什么增长”或“现金流为什么恶化”时，MD&A 经常比报表本身更有解释力。",
        "miniclaw": "最适合与报表表格一起进入上下文，形成数字 + 解释的双证据结构。",
    },
    {
        "term": "Income statement",
        "brief": "利润表，展示收入、成本、费用和利润。",
        "definition": "Income statement 就是利润表，主要回答公司赚了多少钱、毛利如何、费用花在哪里、最终净利润是多少。",
        "aliases": ["income statement", "利润表", "损益表"],
        "related": ["Gross margin", "Operating margin", "Diluted EPS"],
        "category": "finance-qa",
        "scene": "问收入、毛利、营业利润、净利润时，通常先回到利润表。",
        "miniclaw": "适合在 tool result 中保留表格位置和关键数值，避免每轮重新扫描全表。",
    },
    {
        "term": "Balance sheet",
        "brief": "资产负债表，展示公司时点上的资产、负债和权益。",
        "definition": "Balance sheet 反映某一时点公司的资产、负债和股东权益结构，常用于分析流动性、偿债能力、库存、应收账款和资本结构。",
        "aliases": ["balance sheet", "资产负债表"],
        "related": ["Liquidity", "Working capital", "Covenant"],
        "category": "finance-qa",
        "scene": "问“公司现金够不够”“债务压力大不大”时，资产负债表是关键来源。",
        "miniclaw": "适合和现金流量表、管理层解释一起联合检索，避免单看静态数字。",
    },
    {
        "term": "Cash flow statement",
        "brief": "现金流量表，展示经营、投资和融资现金流。",
        "definition": "Cash flow statement 用来回答公司真实现金是怎么流动的。很多利润看起来不错的公司，现金流可能并不理想，所以它是财报分析里非常关键的一张表。",
        "aliases": ["cash flow statement", "现金流量表"],
        "related": ["Free cash flow", "CapEx", "Liquidity"],
        "category": "finance-qa",
        "scene": "如果你想看经营质量、资本开支和现金回笼情况，这张表比净利润更重要。",
        "miniclaw": "很适合做跨季度追问，因为很多用户会连续问经营现金流、CapEx 和 FCF 的关系。",
    },
    {
        "term": "Gross margin",
        "brief": "毛利率，衡量收入扣掉直接成本后的盈利空间。",
        "definition": "Gross margin 是毛利占收入的比例。它常用来观察产品结构、定价能力、成本控制或原材料压力。",
        "aliases": ["gross margin", "毛利率"],
        "related": ["Operating margin", "Income statement", "YoY"],
        "category": "finance-qa",
        "scene": "问“这家公司盈利能力为什么变化”时，毛利率通常是第一层判断指标。",
        "miniclaw": "适合被记入 recent session，因为用户往往会连续追问毛利率变化原因和可持续性。",
    },
    {
        "term": "Operating margin",
        "brief": "营业利润率，衡量主营业务扣除运营费用后的利润能力。",
        "definition": "Operating margin 反映营业利润占收入的比例。相比毛利率，它更进一步体现费用控制和规模效率。",
        "aliases": ["operating margin", "营业利润率", "经营利润率"],
        "related": ["Gross margin", "Income statement", "Non-GAAP"],
        "category": "finance-qa",
        "scene": "如果毛利率没变但经营利润率变了，通常要去看费用端。",
        "miniclaw": "适合和费用结构、SBC、研发费用等 observation 一起进入上下文。",
    },
    {
        "term": "Free cash flow",
        "brief": "自由现金流，通常指经营现金流扣除资本开支后的现金。",
        "definition": "Free cash flow 常用来衡量公司在维持经营和投资后还能剩下多少自由支配现金。它是投资研究和财报问答里非常高频的指标。",
        "aliases": ["free cash flow", "FCF", "自由现金流"],
        "related": ["Cash flow statement", "CapEx", "Liquidity"],
        "category": "finance-qa",
        "scene": "用户问“公司是否真正赚钱”时，FCF 往往比单纯净利润更有说服力。",
        "miniclaw": "如果后续做 memory 压缩，FCF 的定义口径必须和原文保持一致，不能在摘要里被偷换。",
    },
    {
        "term": "Deferred revenue",
        "brief": "递延收入，表示先收到钱、后确认收入的部分。",
        "definition": "Deferred revenue 常见于订阅、软件和长期服务类公司，代表公司已收款但尚未履约完成、因此还不能立刻确认成收入。",
        "aliases": ["deferred revenue", "递延收入"],
        "related": ["Balance sheet", "Revenue recognition", "Guidance"],
        "category": "finance-qa",
        "scene": "问 SaaS 公司未来收入可见性时，递延收入往往是重点观察对象。",
        "miniclaw": "适合放进财报术语层，帮助系统解释报表项目而不是只复述数字。",
    },
    {
        "term": "Guidance",
        "brief": "管理层对未来收入、利润或业务走势的预期口径。",
        "definition": "Guidance 是公司对未来一段时间的经营指引，可能出现在财报正文、电话会、投资者材料或 8-K 中。它和历史报表不同，是前瞻性口径。",
        "aliases": ["guidance", "业绩指引", "经营指引"],
        "related": ["Earnings call", "8-K", "YoY"],
        "category": "finance-qa",
        "scene": "用户问“管理层下季度怎么看”时，guidance 比历史数字更关键。",
        "miniclaw": "要特别注意版本与时间点，否则 memory 很容易把旧指引当成最新口径。",
    },
    {
        "term": "YoY",
        "brief": "同比，和去年同一时期相比。",
        "definition": "YoY 是 year-over-year，同比。它常用于消除季节性影响，观察公司在相同季度或年度口径下的增长和变化。",
        "aliases": ["yoy", "同比", "year over year"],
        "related": ["QoQ", "10-Q", "10-K"],
        "category": "finance-qa",
        "scene": "问增长是否健康时，同比通常比环比更适合做长期趋势判断。",
        "miniclaw": "很适合由工具先算出并回灌，避免模型凭印象自己算错。",
    },
    {
        "term": "QoQ",
        "brief": "环比，和上一个季度相比。",
        "definition": "QoQ 是 quarter-over-quarter，环比。它更适合看最新经营节奏和短期拐点，但也更容易受季节性因素影响。",
        "aliases": ["qoq", "环比", "quarter over quarter"],
        "related": ["YoY", "10-Q", "Guidance"],
        "category": "finance-qa",
        "scene": "问“本季度比上季度改善了什么”时，QoQ 是最常用的表达。",
        "miniclaw": "如果系统支持多季度追问，最好把当前比较基准写进 recent session 或 working memory。",
    },
    {
        "term": "Non-GAAP",
        "brief": "公司自行调整后的非通用会计准则指标。",
        "definition": "Non-GAAP 指公司在 GAAP 指标基础上做了特定调整后的口径。它有时更利于观察核心经营，但也可能掩盖真实成本，因此必须看清调整项。",
        "aliases": ["non-gaap", "Non-GAAP", "非 GAAP"],
        "related": ["Diluted EPS", "SBC", "Operating margin"],
        "category": "finance-qa",
        "scene": "问利润率或 EPS 时，如果不区分 GAAP 和 non-GAAP，很容易产生误解。",
        "miniclaw": "高风险点在于 memory 摘要里不能把 non-GAAP 结论误写成 GAAP 事实。",
    },
    {
        "term": "Diluted EPS",
        "brief": "摊薄每股收益，考虑潜在股份摊薄后的 EPS。",
        "definition": "Diluted EPS 比基本每股收益更保守，因为它考虑了期权、可转债等潜在稀释影响。投资者经常用它评估每股盈利质量。",
        "aliases": ["diluted eps", "摊薄每股收益", "EPS"],
        "related": ["Non-GAAP", "Income statement", "SBC"],
        "category": "finance-qa",
        "scene": "如果用户问 EPS 增长，必须先说明是 basic 还是 diluted。",
        "miniclaw": "适合和股份变动、SBC 一起回答，避免只报一个数字不解释口径。",
    },
    {
        "term": "Segment reporting",
        "brief": "分部披露，展示不同业务线或地区的表现。",
        "definition": "Segment reporting 是按业务线、地区或经营单元拆开的披露方式，用于回答“增长来自哪里”“哪条业务拖后腿”这类问题。",
        "aliases": ["segment reporting", "分部披露", "分业务披露"],
        "related": ["10-K", "10-Q", "Gross margin"],
        "category": "finance-qa",
        "scene": "分析多业务公司时，不看分部披露就很难真正解释财报变化。",
        "miniclaw": "非常适合在 memory 里记录“哪张表对应哪个 segment”，降低后续重复检索成本。",
    },
    {
        "term": "CapEx",
        "brief": "资本开支，用于购买或建设长期资产的支出。",
        "definition": "CapEx 是 capital expenditure，常见于厂房、设备、数据中心、基础设施等长期资产投入。它会影响自由现金流和未来产能。",
        "aliases": ["capex", "资本开支", "capital expenditure"],
        "related": ["Cash flow statement", "Free cash flow", "Guidance"],
        "category": "finance-qa",
        "scene": "如果公司说未来要扩产或加大 AI 基建投入，CapEx 往往是重点观察对象。",
        "miniclaw": "适合在多轮追问中和现金流、毛利率一起解释，而不是孤立看一个数字。",
    },
    {
        "term": "Working capital",
        "brief": "营运资本，反映短期经营周转压力。",
        "definition": "Working capital 通常指流动资产减流动负债，用来观察公司短期经营周转是否紧张，例如库存、应收、应付之间的关系。",
        "aliases": ["working capital", "营运资本"],
        "related": ["Balance sheet", "Liquidity", "Cash flow statement"],
        "category": "finance-qa",
        "scene": "问“为什么利润不错但现金流差”时，营运资本变化经常是关键解释点。",
        "miniclaw": "适合做解释型回答时加入，因为很多财报问答不只是报数字，而是解释现金与利润错配。",
    },
    {
        "term": "Liquidity",
        "brief": "流动性，衡量公司短期拿得出现金和可用资金的能力。",
        "definition": "Liquidity 反映公司短期支付能力与资金安全边际，通常结合现金、短期投资、信用额度和到期债务一起看。",
        "aliases": ["liquidity", "流动性"],
        "related": ["Balance sheet", "Working capital", "Covenant"],
        "category": "finance-qa",
        "scene": "如果用户关心企业是否存在资金压力，流动性是首要维度。",
        "miniclaw": "适合和债务到期、现金储备、经营现金流共同回答，避免单看资产负债表某一行。",
    },
    {
        "term": "Backlog",
        "brief": "在手订单或待履约订单，反映未来潜在收入储备。",
        "definition": "Backlog 常见于工业、软件、服务和项目制公司，表示已经签下但尚未完全交付的订单储备，对判断未来收入可见性很有帮助。",
        "aliases": ["backlog", "在手订单", "订单储备"],
        "related": ["Guidance", "Deferred revenue", "Segment reporting"],
        "category": "finance-qa",
        "scene": "用户问未来收入确定性时，backlog 往往比一句管理层口头判断更具体。",
        "miniclaw": "如果工具能抓到 backlog 所在章节，memory 可以记录章节位置，后续追问更省 token。",
    },
    {
        "term": "SBC",
        "brief": "Share-based compensation，股权薪酬。",
        "definition": "SBC 指股票或期权形式的薪酬支出。它常在 non-GAAP 调整里被剔除，但在 GAAP 下通常是真实成本的一部分。",
        "aliases": ["sbc", "share-based compensation", "股权薪酬"],
        "related": ["Non-GAAP", "Diluted EPS", "Operating margin"],
        "category": "finance-qa",
        "scene": "分析科技公司利润时，SBC 是最常见也最容易被误读的调整项之一。",
        "miniclaw": "回答 EPS 或利润率时，最好说明是否把 SBC 调整掉了。",
    },
    {
        "term": "Impairment",
        "brief": "减值，表示资产价值下降后确认的损失。",
        "definition": "Impairment 是资产减值，例如商誉、存货、长期资产价值下降后需要确认损失。它往往会显著影响当期利润，但未必代表经营现金流同步恶化。",
        "aliases": ["impairment", "减值"],
        "related": ["Income statement", "Balance sheet", "Non-GAAP"],
        "category": "finance-qa",
        "scene": "如果利润突然大跌，先看是否有减值或一次性项目。",
        "miniclaw": "适合在 long answer 中明确标注“经常性经营”和“一次性会计影响”的边界。",
    },
    {
        "term": "Covenant",
        "brief": "债务契约条款，对借款人财务指标和行为的限制。",
        "definition": "Covenant 是贷款或债券合同中的限制条款，可能要求公司维持某些财务比率或限制额外举债、分红等行为。",
        "aliases": ["covenant", "债务契约", "财务约束条款"],
        "related": ["Liquidity", "Balance sheet", "8-K"],
        "category": "finance-qa",
        "scene": "问公司有没有潜在融资压力或违约风险时，covenant 非常关键。",
        "miniclaw": "如果后续接合同或债务文档工具，这会成为财报问答和法律文本之间的重要桥梁。",
    },
]

GLOSSARY.extend(ADDITIONAL_GLOSSARY)


CONTEXT_MEMORY_TERMS = {
    "Context window",
    "Token budgeting",
    "Session",
    "Memory",
    "Consolidation",
    "Selective retrieval",
    "Summarization",
    "Runtime context",
    "Skill loader",
    "Persistent memory",
    "Chunking",
    "Retrieval",
    "Reranking",
    "Working memory",
    "Episodic memory",
    "Semantic memory",
}

RELIABILITY_TERMS = {
    "Prompt injection",
    "Context pollution",
    "Sandboxing",
    "Observation",
    "Grounding",
    "Citation",
    "Hallucination",
    "Source of truth",
    "Evidence span",
    "Benchmark",
}

FINANCE_TERMS = {
    "10-K",
    "10-Q",
    "8-K",
    "Earnings call",
    "MD&A",
    "Income statement",
    "Balance sheet",
    "Cash flow statement",
    "Gross margin",
    "Operating margin",
    "Free cash flow",
    "Deferred revenue",
    "Guidance",
    "YoY",
    "QoQ",
    "Non-GAAP",
    "Diluted EPS",
    "Segment reporting",
    "CapEx",
    "Working capital",
    "Liquidity",
    "Backlog",
    "SBC",
    "Impairment",
    "Covenant",
}


TERM_META = {
    "Agent loop": {
        "category": "agent-runtime",
        "scene": "它决定 Miniclaw 在财报问答中是一轮直接回答，还是继续检索、读表和回灌 observation。",
        "miniclaw": "最直接对应 AgentLoop 和 _run_agent_loop() 的推理-执行闭环。",
    },
    "Tool calling": {
        "category": "agent-runtime",
        "scene": "如果你问财报里的具体数字、章节或同比变化，tool calling 可以先去读原文、算指标，再回来回答。",
        "miniclaw": "由 ToolRegistry 暴露能力，再把结果通过 add_tool_result() 回灌给消息链。",
    },
    "Tool registry": {
        "category": "agent-runtime",
        "scene": "财报问答里它决定系统到底能不能读文件、做表格提取、跑简单计算或调用外部数据源。",
        "miniclaw": "对应 _register_default_tools() 和工具定义导出逻辑。",
    },
    "Provider abstraction": {
        "category": "agent-runtime",
        "scene": "如果后续切换不同模型做财报问答，provider abstraction 可以降低适配成本。",
        "miniclaw": "体现在 provider.chat_with_retry() 及 build_messages() 的兼容性处理。",
    },
    "Channel adapter": {
        "category": "agent-runtime",
        "scene": "如果财报助手后续要接企业微信、Slack 或投研 IM，这一层会很关键。",
        "miniclaw": "对应 channels 和 _set_tool_context() 的边界设计。",
    },
    "MCP": {
        "category": "agent-runtime",
        "scene": "接财报数据库、文档库或检索服务时，MCP 可以作为标准能力接入层。",
        "miniclaw": "对应 _connect_mcp() 的懒连接与失败可恢复机制。",
    },
    "Subagent": {
        "category": "agent-runtime",
        "scene": "适合把“读财报正文”“抽财务指标”“对比多季度差异”拆成子任务。",
        "miniclaw": "对应 subagent 和后台任务执行能力。",
    },
    "Heartbeat": {
        "category": "agent-runtime",
        "scene": "可以做财报日历巡检、公告监控和例行摘要推送。",
        "miniclaw": "对应 heartbeat 与长期运行 service 化能力。",
    },
    "Cron": {
        "category": "agent-runtime",
        "scene": "适合设置“每天盘后检查新公告”或“每周汇总重点公司电话会”的定时任务。",
        "miniclaw": "对应 cron 调度与主动执行能力。",
    },
}


DEFAULT_SCENE_BY_CATEGORY = {
    "agent-runtime": "它帮助你理解 Miniclaw 这类 agent runtime 在财报问答中到底是怎样组织推理、工具和状态的。",
    "context-memory": "它影响系统在长财报、多季度追问和长答案生成时怎样控制上下文与记忆成本。",
    "finance-qa": "这是公司财报问答里的高频概念，理解它能显著提升阅读报表和追问管理层口径的效率。",
    "reliability-eval": "它关系到财报回答是否可信、是否可解释、是否能回到一手证据。",
}


DEFAULT_MINICLAW_BY_CATEGORY = {
    "agent-runtime": "通常对应 AgentLoop、ContextBuilder、ToolRegistry、provider 或 channel 这些核心运行层。",
    "context-memory": "通常映射到 Session.get_history()、build_system_prompt()、MEMORY.md / HISTORY.md 或相关注入策略。",
    "finance-qa": "更适合作为财报领域术语层进入 Glossary，并由工具检索和 memory 压缩共同辅助解释。",
    "reliability-eval": "更适合和 tool results、引用定位、session/memory 分层以及长答案评测一起使用。",
}


for item in GLOSSARY:
    term = item["term"]
    if term in FINANCE_TERMS:
        category = "finance-qa"
    elif term in RELIABILITY_TERMS:
        category = "reliability-eval"
    elif term in CONTEXT_MEMORY_TERMS:
        category = "context-memory"
    else:
        category = "agent-runtime"
    meta = TERM_META.get(term, {})
    item["category"] = meta.get("category", item.get("category", category))
    item["category_label"] = GLOSSARY_CATEGORY_LABELS[item["category"]]
    item["scene"] = meta.get("scene", item.get("scene", DEFAULT_SCENE_BY_CATEGORY[item["category"]]))
    item["miniclaw"] = meta.get("miniclaw", item.get("miniclaw", DEFAULT_MINICLAW_BY_CATEGORY[item["category"]]))
    aliases = [item["term"], *item.get("aliases", [])]
    item["aliases"] = list(dict.fromkeys(aliases))


FAQ_ITEMS = [
    {
        "question": "这个项目是如何处理上下文的？",
        "modules": ["context.py", "ContextBuilder", "session/manager.py"],
        "answer": dedent(
            """
            <p>Miniclaw 并没有把上下文理解成“把所有历史消息原样拼接”。它先由 <code>Session.get_history()</code> 取出 <code>last_consolidated</code> 之后的增量消息，再由 <code>ContextBuilder.build_system_prompt()</code> 分层组装 identity、bootstrap 文件、长期 memory、always skills 与 skills summary。</p>
            <p>当前轮的运行信息也不是直接混进自然语言正文，而是通过 <code>runtime context</code> 注入时间、渠道、chat id 等元数据，并显式标注为 metadata only。随后，<code>build_messages()</code> 再把这些运行时元数据与用户输入合并成单个 user message，兼顾上下文清晰度与 provider 兼容性。</p>
            """
        ).strip(),
        "tip": "<p>面试里可以强调它是“分层上下文”而不是“平铺 prompt”：session 负责最近增量，memory 负责长期稳定事实，runtime context 负责环境元数据，最后由 <code>ContextBuilder</code> 统一收口。</p>",
    },
    {
        "question": "上下文过长怎么办？",
        "modules": ["skills.py", "memory.py", "Session.get_history()"],
        "answer": dedent(
            """
            <p>Miniclaw 的处理方式不是简单粗暴地截断，而是把“该常驻的内容”和“该按需读取的内容”分开。技能层采用 <code>always skills + summary + 按需 read_file</code> 的结构，避免把所有 <code>SKILL.md</code> 一次性塞进 system prompt。</p>
            <p>会话层只返回 <code>last_consolidated</code> 之后的消息，并从第一条 user 消息开始裁切，避免孤立的 tool result 进入模型；长期部分则交给 <code>MemoryConsolidator</code> 压成 <code>MEMORY.md</code> 和 <code>HISTORY.md</code>。这本质上是一套 token budgeting 机制，而不是单点技巧。</p>
            """
        ).strip(),
        "tip": "<p>回答时不要只说“做摘要”。更贴项目的说法是：Miniclaw 用按需技能加载、增量 session 历史和 memory consolidation 三层配合，控制 context window 的消耗。</p>",
    },
    {
        "question": "Session 和 Memory 的区别是什么？",
        "modules": ["session/manager.py", "memory.py"],
        "answer": dedent(
            """
            <p><code>Session</code> 在 Miniclaw 里是 append-only 的原始交互轨迹，保存 user、assistant、tool call、tool result 以及相关元数据，重点是保留审计性和当前会话连贯性。</p>
            <p><code>Memory</code> 则是经过 consolidation 后沉淀下来的长期稳定信息，主要写入 <code>MEMORY.md</code> 与 <code>HISTORY.md</code>。因此，session 更像短期上下文与可追溯日志，memory 更像跨轮、跨时间继续复用的长期状态层。</p>
            """
        ).strip(),
        "tip": "<p>比较稳的表达是：session 解决“这一段对话怎么连续”，memory 解决“跨会话哪些事实值得保留”。两者都叫状态，但职责完全不同。</p>",
    },
    {
        "question": "为什么要做 memory consolidate？",
        "modules": ["MemoryConsolidator", "save_memory", "MEMORY.md"],
        "answer": dedent(
            """
            <p>如果不做 consolidate，长对话就只能不断把原始历史回灌给模型，token 成本会持续上升，而且错误信息、低价值闲聊和重复内容都会一起进入下一轮决策。</p>
            <p>Miniclaw 的设计更克制：它把 consolidation 当作一次受控的二次 agent 调用，让模型通过结构化 <code>save_memory</code> tool call 写出 <code>history_entry</code> 和 <code>memory_update</code>。这样既能压缩上下文，也能让长期记忆写入更可审计、更不容易失控。</p>
            """
        ).strip(),
        "tip": "<p>可以把它讲成“把原始会话转成长期状态的状态压缩层”。重点不是摘要本身，而是通过结构化工具调用把长期记忆写入规范化。</p>",
    },
    {
        "question": "ContextBuilder 的作用是什么？",
        "modules": ["ContextBuilder", "build_system_prompt()", "build_messages()"],
        "answer": dedent(
            """
            <p><code>ContextBuilder</code> 是 Miniclaw 里最关键的“上下文组装器”。它负责把 system prompt 的多个来源收敛到一起，包括 identity、workspace bootstrap 文件、memory、always skills 与技能目录摘要。</p>
            <p>它还负责消息规范化，例如把 runtime metadata 与 user content 合并成单个 user message，避免某些 provider 不接受连续同 role 消息；同时也通过 <code>add_tool_result()</code> 和 <code>add_assistant_message()</code> 统一工具结果与 assistant 消息格式。</p>
            """
        ).strip(),
        "tip": "<p>回答时可以直接说：<code>ContextBuilder</code> 不只是 prompt 拼接器，它还是 Miniclaw 的输入标准化层和 provider 兼容层。</p>",
    },
    {
        "question": "Tool calling 和普通聊天有什么区别？",
        "modules": ["_run_agent_loop()", "ToolRegistry", "tools.execute()"],
        "answer": dedent(
            """
            <p>普通聊天通常是一轮请求拿到一轮文本回复，流程到此结束。Miniclaw 的 <code>_run_agent_loop()</code> 则是一个闭环执行器：provider 返回 tool calls 后，系统会先把 assistant 的 tool call 消息写入消息链，再执行工具，再把 observation 回灌给模型继续推理。</p>
            <p>这使得模型输出不再只是“答案文本”，而是下一步动作计划的一部分。项目里还额外做了 <code>max_iterations</code> 限制、progress streaming 和错误上下文隔离，因此它比普通 chat completion 更像可控的执行 runtime。</p>
            """
        ).strip(),
        "tip": "<p>一句话讲法可以是：普通聊天是一次性生成，tool calling 是“生成动作 -> 执行动作 -> 读取 observation -> 再生成”的闭环。</p>",
    },
    {
        "question": "Provider abstraction 为什么重要？",
        "modules": ["providers/", "chat_with_retry()", "build_messages()"],
        "answer": dedent(
            """
            <p>Miniclaw 的核心 loop 不应该关心底层到底是 OpenAI 风格 API、其他兼容接口，还是带 thinking block、多模态差异的实现。Provider abstraction 的价值，就是把这些供应商差异收敛成统一接口，例如 <code>chat_with_retry()</code>、tool schema 适配、流式输出能力和错误重试策略。</p>
            <p>你在现有文档里还能看到一个很具体的例子：<code>build_messages()</code> 把 runtime metadata 和用户内容合并成单个 user message，就是为了兼容某些 provider 不接受连续同 role 消息。这说明 provider abstraction 不是抽象设计图，而是会反过来影响上下文构造与消息规范化。</p>
            """
        ).strip(),
        "tip": "<p>可以强调两个价值：第一是快速换模型与做 A/B 测试，第二是把 message format、tool_choice、多模态等兼容问题隔离在 provider 层，而不是污染 agent core。</p>",
    },
    {
        "question": "MCP 在 Miniclaw 里扮演什么角色？",
        "modules": ["_connect_mcp()", "AsyncExitStack", "enabledTools"],
        "answer": dedent(
            """
            <p>MCP 在 Miniclaw 里更像“外部工具生态接入层”。它不是替代本地工具注册，而是让系统能通过标准协议接入额外的能力源，并把这些能力继续暴露进统一的 tool calling 体系里。</p>
            <p>从实现取向上看，Miniclaw 对 MCP 的处理明显偏生产化：连接是惰性的，有 <code>_mcp_connected</code> 与 <code>_mcp_connecting</code> 这类幂等保护，用 <code>AsyncExitStack</code> 托管资源生命周期，失败时只记录并清理状态，后续消息还能再触发重连。也就是说，MCP 是增强层，不是主 loop 的硬依赖。</p>
            """
        ).strip(),
        "tip": "<p>面试里最好不要只说“MCP 就是接外部工具”。更稳的说法是：它把工具扩展做成标准化协议，同时通过懒连接和失败可恢复机制降低外部依赖对核心 runtime 的冲击。</p>",
    },
    {
        "question": "为什么 channel adapter 要和核心 Agent 解耦？",
        "modules": ["channels/", "bus", "_set_tool_context()"],
        "answer": dedent(
            """
            <p>Miniclaw 的核心 loop 处理的是统一的 <code>InboundMessage</code> / <code>OutboundMessage</code> 事件，而不应该直接知道外部平台是 Telegram、Discord 还是 Feishu。channel adapter 的职责是协议翻译、身份映射、mention/allowlist 之类的平台细节，不是参与核心推理。</p>
            <p>这层解耦还能解释为什么 <code>_set_tool_context()</code> 很重要：像 <code>message</code>、<code>spawn</code>、<code>cron</code> 这样的工具执行前，需要注入当前 channel、chat id、message id，说明平台路由信息应该在边界层被绑定，而不是让 Agent core 直接耦合所有渠道实现。</p>
            """
        ).strip(),
        "tip": "<p>可以说 channel 是 I/O adapter，agent core 是 reasoning runtime。只有两者解耦，系统才能一套核心逻辑复用到多渠道部署。</p>",
    },
    {
        "question": "Progress streaming 的意义是什么？",
        "modules": ["_strip_think()", "_tool_hint()", "on_progress"],
        "answer": dedent(
            """
            <p>Miniclaw 里的 progress streaming 不是装饰性 UI。它的核心价值是把长耗时推理和工具执行过程变成可观测的中间状态，让用户知道系统正在搜什么、读什么、调什么工具，而不是只看到一个长时间无响应的界面。</p>
            <p>项目细节也能说明这一点：<code>_strip_think()</code> 用于剥离不应该直接暴露给用户的思维块，<code>_tool_hint()</code> 则把复杂 tool call 压缩成更易读的提示语。这说明它追求的是“干净的进度可视化”，而不是原样转储模型内部内容。</p>
            """
        ).strip(),
        "tip": "<p>一个很好的表达方式是：progress streaming 提升的是可观测性、可打断性和用户信任，不只是速度感知。</p>",
    },
    {
        "question": "Heartbeat / cron / scheduler 的作用是什么？",
        "modules": ["heartbeat/", "cron/", "gateway"],
        "answer": dedent(
            """
            <p>如果没有这层调度机制，Miniclaw 主要还是一个“被动收到消息才执行”的系统。heartbeat 和 cron 让它具备周期唤醒、例行检查、定时任务和后台主动触发能力，系统形态就从聊天接口进一步靠近长期运行的 Agent service。</p>
            <p>现有文档里已经给出一个很直观的描述：gateway 会定期检查 <code>HEARTBEAT.md</code>，执行周期任务，并把结果发到最近活跃的 chat channel。所以它们的意义不只是调度，而是把 agent 从一次性响应扩展成持续服务。</p>
            """
        ).strip(),
        "tip": "<p>回答时可以把 heartbeat 讲成“周期唤醒”，把 cron 讲成“明确时间规则”，再补一句：这两层让系统从被动聊天迈向主动执行。</p>",
    },
    {
        "question": "长对话系统如何控制 token 成本？",
        "modules": ["skills summary", "Session.get_history()", "MemoryConsolidator"],
        "answer": dedent(
            """
            <p>Miniclaw 控制 token 成本不是靠单个技巧，而是靠多层分流：system prompt 中只保留必要的 identity、bootstrap、always skills 与技能摘要；session 历史只回放未 consolidate 的增量；长期信息则以 <code>MEMORY.md</code> / <code>HISTORY.md</code> 的形式压缩回注。</p>
            <p>换句话说，它避免了三种高成本做法：避免把所有技能全文常驻、避免把全量对话历史不断重复投喂、避免把原始工具输出长期保存在主上下文里。这个思路很接近真实工程里的 selective retrieval 和 summarization 组合。</p>
            """
        ).strip(),
        "tip": "<p>回答时不要停留在“摘要一下”。可以直接讲成三层：技能按需加载、session 增量回放、memory 长期压缩。</p>",
    },
    {
        "question": "如何避免上下文污染、prompt 污染、tool result 污染？",
        "modules": ["_build_runtime_context()", "finish_reason == error", "restrictToWorkspace"],
        "answer": dedent(
            """
            <p>Miniclaw 的做法有几个很明确的边界控制。第一，<code>_build_runtime_context()</code> 会把渠道、时间等运行时信息标成 metadata only，降低模型把环境信息误当新指令的概率。第二，发生 <code>finish_reason == error</code> 时，系统不会把错误回复继续持久化进 session，避免形成 poison context 的错误循环。</p>
            <p>第三，bootstrap 文件、memory、工具结果分别处在不同入口，不是全部揉成一段文本；再加上 <code>restrictToWorkspace</code>、<code>allowFrom</code> 之类的边界配置，可以减少 prompt injection、context pollution 和高风险工具输出对后续轮次的长期污染。</p>
            """
        ).strip(),
        "tip": "<p>面试表达可以从三个面说：输入分层、错误隔离、执行边界。这样既覆盖 prompt 层，也覆盖 tool 层和持久状态层。</p>",
    },
    {
        "question": "如果让你继续优化这个项目，你会怎么做？",
        "modules": ["_processing_lock", "providers/", "memory.py", "MCP"],
        "answer": dedent(
            """
            <p>如果继续往工程化方向推进，我会优先做四类增强。第一，把当前偏全局的处理锁收敛成按 session 粒度的并发控制，提高多会话吞吐。第二，在 provider 层建立更明确的 capability matrix，把 tool choice、thinking block、多模态、streaming 等差异做成能力协商与降级策略。</p>
            <p>第三，在 memory 层引入来源标记、置信度和人工审阅钩子，降低错误长期固化的风险。第四，在 MCP 和慢工具侧加入健康探针、熔断、超时分类统计与 tracing，让外部依赖异常更容易被隔离和观测。这样既保留 Miniclaw 的轻量风格，也能补齐长期运行系统最容易出问题的几块。</p>
            """
        ).strip(),
        "tip": "<p>最稳的回答不是罗列新功能，而是围绕并发、兼容性、可观测性和状态安全四个维度去讲，这样更像真正做过 runtime 工程优化的人。</p>",
    },
]


EXTRA_FAQ_ITEMS = [
    {
        "question": "如果要给 Miniclaw 做 benchmark，应该拿什么数据、看什么指标？",
        "modules": ["context.py", "memory.py", "providers/", "tooling"],
        "answer": dedent(
            """
            <p>如果主场景是公司财报问答，那 benchmark 也应该围绕财报链路来设计，而不是看通用聊天分数。最合理的是拆成三类：第一类是<strong>财报 grounded QA</strong>，看它是否真的能从原文表格、MD&amp;A 或电话会里找到证据；第二类是<strong>长答案解释</strong>，看它是否能把数字、口径和原因串清楚；第三类是<strong>工程运行指标</strong>，看 token、延迟、成本和记忆收益。</p>
            <p>数据上，我会优先用 <code>10-K</code> / <code>10-Q</code>、财报电话会文本、<code>FinQA</code> / <code>ConvFinQA</code>，再补同一家公司多季度连续追问集。指标至少覆盖：数字准确率、引用定位命中率、长答案覆盖度、幻觉率、每次回答的 token 与成本，以及 memory 写入后是否真的减少了重复检索和上下文膨胀。</p>
            """
        ).strip(),
        "tip": "<p>面试时最好说成“财报业务指标 + 工程指标双评估”：不仅看答得对不对，还看数字有没有证据、长答案是否 grounded、成本是否可控、memory 是否真的降低了长上下文负担。</p>",
    },
    {
        "question": "Miniclaw 更适合什么具体使用场景？",
        "modules": ["channels/", "heartbeat/", "MCP", "memory.py"],
        "answer": dedent(
            """
            <p>如果把主场景收敛清楚，我会把 Miniclaw 直接定义成“公司财报问答助手”，而不是泛化成什么都能做的聊天系统。它最适合处理：单家公司财报追问、多季度对比、管理层指引解释、电话会与正式披露口径对照，以及需要反复回到原文表格和章节的长答案生成。</p>
            <p>从项目结构看，这种适配性来自几层组合：<code>ContextBuilder</code> 负责把当前问题和历史状态拼起来，<code>Session</code> 与 <code>Memory</code> 负责跨轮延续，MCP 和内建 tools 负责接入财报文件、检索服务或外部资料源，heartbeat / cron 还可以扩展成公告巡检和例行更新。所以如果你要把它讲成行业应用，我会优先讲“财报研究助理”而不是“通用聊天机器人”。</p>
            """
        ).strip(),
        "tip": "<p>最稳的讲法是先把场景钉死在“财报问答”，再说明为什么这个场景天然需要上下文、工具、记忆和可追溯证据，而这些正好是 Miniclaw 的强项。</p>",
    },
    {
        "question": "Memory 如何帮助长上下文任务做低幻觉、可解释的长答案生成，尤其是财报、政策和法律类文档？",
        "modules": ["MemoryConsolidator", "HISTORY.md", "MEMORY.md", "add_tool_result()"],
        "answer": dedent(
            """
            <p>在高风险长文档任务里，memory 不应该直接替代原文证据，而应该承担“压缩导航信息、保留稳定事实、减少重复检索”的角色。比如财报场景里，memory 可以记录公司主体、季度、关键表格位置、已经确认的口径差异；政策场景里，可以记录法规层级、发布日期、适用对象和版本变更；法律场景里，可以记录条款编号、争议焦点、已定位的法条或合同段落。</p>
            <p>真正的低幻觉长答案，应该依赖“原文证据块 + memory 中的结构化导航”共同生成。也就是说，memory 负责告诉系统去哪里找、哪些结论已经验证过，而最终回答仍要回到原始财报表格、政策条文或法律条款本身。Miniclaw 当前的 <code>session 增量历史 + MEMORY.md/HISTORY.md + tool result 回灌</code> 结构，很适合向这个方向扩展：让 memory 成为检索与压缩层，而不是脱离证据的一手事实来源。</p>
            """
        ).strip(),
        "tip": "<p>建议把这题讲成一句原则：memory 负责压缩与路由，不直接替代证据原文。这样会比泛泛说“memory 能防幻觉”更像做过真实系统设计。</p>",
    },
    {
        "question": "如果做 memory 分层，每一层应该装什么？",
        "modules": ["runtime context", "session/manager.py", "HISTORY.md", "MEMORY.md", "skills.py"],
        "answer": dedent(
            """
            <p>如果沿着 Miniclaw 现有结构继续深化，我会把 memory 至少拆成四层。第一层是<strong>L0 运行时工作层</strong>，装当前问题、最新检索片段、工具 observation、临时计划，这一层是强时效的，不做长期持久化。第二层是<strong>L1 会话工作层</strong>，装当前 session 中尚未 consolidate 的 recent turns、未完成子任务和局部共指关系，对应项目里的 <code>Session.get_history()</code>。</p>
            <p>第三层是<strong>L2 事件/文档摘要层</strong>，装阶段性结论、章节摘要、条款索引、表格定位、时间线和来源指针，更接近 <code>HISTORY.md</code> 这种 episodic memory。第四层是<strong>L3 稳定语义层</strong>，装用户偏好、长期稳定事实、长期规则和已确认的高置信知识，更接近 <code>MEMORY.md</code>。如果再往外扩一层，<code>AGENTS.md</code>、<code>TOOLS.md</code>、skills 这类内容更适合视为“策略与能力层”，它们影响上下文，但不应该和用户记忆混在一起。</p>
            """
        ).strip(),
        "tip": "<p>回答时可以顺手强调一件事：不是所有能进上下文的内容都叫 memory。runtime metadata、skills 和 bootstrap 更像策略层，而不是用户状态层。</p>",
    },
    {
        "question": "回答问题时，应该优先提供哪一层 memory？",
        "modules": ["ContextBuilder", "build_system_prompt()", "Session.get_history()"],
        "answer": dedent(
            """
            <p>一个稳妥的原则是：<strong>先给高可靠、可验证的层，再给压缩层与偏好层。</strong> 对财报、政策、法律这类高风险问答，第一优先级应该永远是当前问题对应的原文证据块和最新 tool result，也就是 L0 运行时工作层；第二优先级才是 L1 会话工作层，用来解决“刚才提到的那家公司/那条法规/那份合同”这种局部上下文连续性。</p>
            <p>只有当回答需要跨轮延续，才引入 L2 事件摘要层；而 L3 稳定语义层更适合补充偏好、格式、已确认长期事实。换句话说，高风险问题绝不能只靠 memory 给答案，必须先把 source-of-truth 层拿出来，再让 memory 负责压缩与补全。Miniclaw 现有设计里，最该坚持的顺序就是：原文 observation → recent session → HISTORY 摘要 → MEMORY 稳定事实。</p>
            """
        ).strip(),
        "tip": "<p>这题很适合讲“source of truth hierarchy”。如果面试官继续追问，你可以直接补一句：高风险答案不能只读 <code>MEMORY.md</code>，必须回到原始条文、表格或证据块。</p>",
    },
    {
        "question": "Miniclaw 的上下文注入机制到底是什么？",
        "modules": ["build_system_prompt()", "_build_runtime_context()", "build_messages()", "add_tool_result()"],
        "answer": dedent(
            """
            <p>Miniclaw 的上下文注入不是把所有信息拼成一大段字符串，而是一个有层次的注入流水线。第一步是 <code>build_system_prompt()</code>，把 identity、bootstrap 文件、memory、always skills 和技能摘要放进 system 层；第二步是从 <code>Session.get_history()</code> 取出 <code>last_consolidated</code> 之后的 recent turns，作为会话层；第三步是 <code>_build_runtime_context()</code> 把时间、渠道、chat id 等元数据标成 metadata only，再通过 <code>build_messages()</code> 和当前用户输入一起形成 user message。</p>
            <p>进入主循环后，assistant 的 tool call 与 tool result 也不会丢失，而是通过 <code>add_assistant_message()</code> 和 <code>add_tool_result()</code> 继续回灌到消息链里，成为下一轮推理的 observation 层。所以它本质上是“system 层 + session 层 + runtime metadata 层 + observation 层”的结构化注入机制，而不是无类型文本拼接。</p>
            """
        ).strip(),
        "tip": "<p>面试时尽量用“结构化注入流水线”来描述它，而不是说“它会把很多内容拼进 prompt”。前者更贴代码，也更像理解了 runtime 的人。</p>",
    },
]


ADVANCED_FAQ_ITEMS = [
    {
        "question": "如果要把 Miniclaw 讲成一条完整的财报问答链路，你会怎么从用户提问讲到最终回答？",
        "modules": ["channels/", "_dispatch()", "_process_message()", "ContextBuilder", "_run_agent_loop()"],
        "answer": dedent(
            """
            <p>我会把这条链路拆成五步。第一步是<strong>入口</strong>，channel adapter 把外部平台消息翻成统一的 <code>InboundMessage</code>；第二步是<strong>收口</strong>，<code>_dispatch()</code> 和 <code>_process_message()</code> 识别 system message、当前 channel 路由、session 和工具上下文；第三步是<strong>上下文组装</strong>，<code>ContextBuilder</code> 把 system prompt、recent session、runtime metadata 和当前用户问题收成 provider 可消费的 messages。</p>
            <p>第四步是<strong>执行闭环</strong>，<code>_run_agent_loop()</code> 根据 provider 返回决定是直接回答，还是继续做 tool calling。对财报问答来说，这一步最适合挂接检索、读表、读电话会和证据抽取工具；工具 observation 再通过 <code>add_tool_result()</code> 回灌给模型。第五步是<strong>输出与持久化</strong>，系统把结果写回 session、必要时做 progress streaming，并在后续时机做 memory consolidate。所以它不是“用户问一句，模型回一句”，而是一条有状态、有工具、有证据回灌的 runtime 链路。</p>
            """
        ).strip(),
        "tip": "<p>面试里最好按“入口 → 收口 → 组装 → 执行 → 输出”五个动词讲。这样会比只背文件名更像真正理解了系统主执行流。</p>",
    },
    {
        "question": "如果财报问答的召回效果不高，你会优先优化哪几层？",
        "modules": ["ToolRegistry", "MCP", "ContextBuilder", "memory.py"],
        "answer": dedent(
            """
            <p>我不会一上来只怪 embedding 或模型，而是先按 <strong>query、index、retrieval、rerank、injection</strong> 五层排查。query 层可以做公司名、ticker、季度、指标口径归一化；index 层要按财报结构分块，区分 MD&amp;A、三张表、segment disclosure、guidance 和电话会原话；retrieval 层可以做 hybrid search，把关键词精确匹配和语义召回结合起来；rerank 层要把“是否真回答当前问题”放在更高优先级；injection 层则要避免把一堆长块生硬塞回上下文，最好只回灌证据 span 和来源指针。</p>
            <p>放到 Miniclaw 结构里，最合适的落点不是把检索逻辑硬写进 agent loop，而是把它做成工具层或 MCP 扩展层。这样主 loop 仍然只负责编排，而财报检索、表格读取、重排序和 citation 生成都可以作为外接能力演进，既不污染核心 runtime，也便于后续替换实现。</p>
            """
        ).strip(),
        "tip": "<p>稳妥的讲法是：先优化 query 和 chunk，再看召回与精排，最后看证据注入。这样能体现你不是把“检索效果不好”当成单点模型问题。</p>",
    },
    {
        "question": "如果后续要给 Miniclaw 接一层 RAG / 检索能力，你会怎样设计 chunk、召回、rerank 和 citation？",
        "modules": ["MCP", "ToolRegistry", "add_tool_result()", "ContextBuilder"],
        "answer": dedent(
            """
            <p>如果场景是财报问答，我不会做统一固定长度 chunk，而会做<strong>结构感知切块</strong>。比如把三张表、MD&amp;A、风险因素、segment、guidance、电话会 Q&amp;A 分开切，并保留文档名、章节名、页码、时间点、口径类型这些 metadata。召回阶段可以先按公司、季度、文档类型过滤，再做 hybrid search；精排阶段重点看当前问题是不是在问数字、原因解释还是管理层口径，因为三类问题对应的证据来源不一样。</p>
            <p>Rerank 之后，我会尽量只把 top evidence spans 和 citation metadata 注入 L0 运行时层，而不是把整份文档长块扔进 prompt。对 Miniclaw 来说，最自然的接口是 <code>search_filings</code>、<code>read_evidence_span</code>、<code>read_table</code>、<code>rerank_evidence</code> 这类工具，然后通过 <code>add_tool_result()</code> 回灌 observation。这样 RAG 不是一个单独黑盒，而是能被 agent loop 逐步观测和调度的证据管道。</p>
            """
        ).strip(),
        "tip": "<p>回答时一定要把 citation 一起讲出来。财报场景里，好的 RAG 不是“召回到内容”就结束，而是要能把证据定位和答案生成一起闭环。</p>",
    },
    {
        "question": "为什么不把所有长期状态都直接做成向量数据库？",
        "modules": ["memory.py", "MEMORY.md", "HISTORY.md"],
        "answer": dedent(
            """
            <p>因为长期状态不只是“方便召回”，还涉及<strong>可审计、可编辑、可解释</strong>。Miniclaw 当前用 <code>MEMORY.md</code> 和 <code>HISTORY.md</code> 这种文件式持久化，虽然简单，但有一个很大的优点：人能直接读、能直接改、能看见模型到底把什么写成了长期状态。这对早期系统和高风险场景非常重要。</p>
            <p>向量数据库更适合做“相似记忆召回索引”，不适合天然充当唯一 source of truth。因为一旦只剩向量，记忆的来源、版本、置信度和具体 wording 会更难审计。更稳的做法是：结构化或文本化的长期记忆仍然保留明确来源与版本，向量索引只是它的检索层。这样才能同时兼顾召回效率与长期状态治理。</p>
            """
        ).strip(),
        "tip": "<p>这题很适合讲“检索层”和“状态层”分离。向量库可以很有用，但不应该天然等于长期记忆本体。</p>",
    },
    {
        "question": "记忆写入的重要性评估应该怎么做？",
        "modules": ["MemoryConsolidator", "save_memory", "HISTORY.md", "MEMORY.md"],
        "answer": dedent(
            """
            <p>如果沿着 Miniclaw 当前的 consolidate 流继续优化，我会把记忆重要性至少看五个维度：<strong>新颖性</strong>，是不是第一次出现；<strong>稳定性</strong>，它是短期 observation 还是长期有效事实；<strong>决策影响</strong>，它是否改变了后续回答或路由；<strong>复用概率</strong>，后续轮次是否大概率还会用到；<strong>来源可靠性</strong>，它来自原文证据、工具结果还是模型推断。</p>
            <p>高分内容才值得进入 <code>MEMORY.md</code> 这类长期稳定层；中等价值但有阶段意义的内容更适合进入 <code>HISTORY.md</code>；噪声 observation 和一次性中间过程则应该留在 session 或直接丢弃。这样才能避免“什么都记住”，最后把 memory 变成另一个低质量长上下文垃圾桶。</p>
            """
        ).strip(),
        "tip": "<p>回答时不要只说“看重要不重要”。最好明确你会看新颖性、稳定性、复用率和来源可靠性，这样更像真实做过记忆治理。</p>",
    },
    {
        "question": "如果 progress streaming 的首个反馈很慢，你会怎么优化？",
        "modules": ["on_progress", "build_messages()", "providers/", "tools"],
        "answer": dedent(
            """
            <p>我会先区分“首 token 慢”和“首反馈慢”是不是同一件事。对 Miniclaw 这种 runtime 来说，用户最先需要的未必是最终答案 token，也可以是“正在读取哪份财报、正在比较哪几个季度”的 progress 信号。所以第一步是把进度提示前移，尽量在真正进入长耗时 provider 调用或慢工具之前，就先通过 <code>on_progress</code> 发出可读的阶段提示。</p>
            <p>如果确实是模型首 token 慢，我会从三层优化：一是<strong>上下文减重</strong>，减少无关技能、长历史和长 observation 注入；二是<strong>provider 与工具预热</strong>，避免第一次请求才建立连接或准备 schema；三是<strong>证据注入更轻</strong>，不要把整段长文直接喂进去，而是先回灌 evidence span 和 citation。也就是说，优化的不只是生成端，而是整条运行链路的首个可感知反馈。</p>
            """
        ).strip(),
        "tip": "<p>这题很加分的一点是区分“首反馈”和“首 token”。如果你能先把这两个概念拆开，面试官通常会觉得你真的做过流式体验优化。</p>",
    },
    {
        "question": "如果财报更新了，比如新的 10-Q 发布了，怎么避免旧记忆覆盖新披露？",
        "modules": ["MEMORY.md", "HISTORY.md", "ContextBuilder", "tool results"],
        "answer": dedent(
            """
            <p>这类问题本质上是<strong>版本与时效性治理</strong>。我不会让 memory 只存“结论”，而会尽量存“带来源和时间的结论”。比如记忆里不只写“毛利率为 X”，而是写成“截至 2025Q4，在 10-Q 第 N 页、某张表里，毛利率为 X”。这样当新季度发布时，系统才能知道哪一条是旧口径，哪一条是新披露。</p>
            <p>对 Miniclaw 来说，更稳的策略是把长期记忆视为导航层和背景层，而不是最终 source of truth。真正回答当前季度问题时，还是要优先回到最新 filing 的原文 observation；如果发现旧 memory 与最新证据冲突，就应该让最新证据优先，并把旧记忆标记为过期、被 superseded，或者只保留在 history 层而不再进入稳定 memory 层。</p>
            """
        ).strip(),
        "tip": "<p>回答时最好明确一句：memory 必须带时间戳和来源指针，否则它很容易把旧披露错当成当前事实。</p>",
    },
    {
        "question": "如果把这个项目真正上线，你会怎么补 CI/CD、可观测性和回归评测？",
        "modules": ["providers/", "MCP", "gateway", "session/manager.py", "benchmark"],
        "answer": dedent(
            """
            <p>如果走上线路线，我会把工程化补成三条线。第一条是<strong>CI/CD</strong>：每次改 provider、prompt、memory 或工具层逻辑时，都跑一套固定财报问答回归集，至少看答案正确性、citation 命中率、延迟和 token 成本，再决定是否放行。第二条是<strong>可观测性</strong>：把每轮调用的 provider、tool、重试、超时、finish reason、memory 写入、citation 来源、成本和 wall-clock latency 都打进 trace。</p>
            <p>第三条是<strong>版本与回放</strong>：对 prompt、provider 配置、tool schema、memory 写入格式都做版本标记，并允许用同一批样本回放旧版与新版结果。这一点对 Miniclaw 很关键，因为它不是单一模型接口，而是“上下文 + 记忆 + 工具 + provider”整条链路。没有系统级回归，你很难知道某次优化到底是提升了 grounded answer，还是只是把答案写得更像对的。</p>
            """
        ).strip(),
        "tip": "<p>面试里最好把这题讲成“回归集 + trace + 版本回放”三件套。这样会比泛泛说‘加监控、加测试’更像真正能落地上线的人。</p>",
    },
]


FAQ_ITEMS = FAQ_ITEMS[:-1] + EXTRA_FAQ_ITEMS + ADVANCED_FAQ_ITEMS + FAQ_ITEMS[-1:]


SOURCE_SNIPPETS = {
    "31-构造函数把-runtime-所有关键子系统接起来": {
        "snippets": [
            {
                "label": "AgentLoop.__init__ 对应节选",
                "file": "miniclaw/agent/loop.py",
                "line_range": "L1316-L1432",
                "url": "https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/loop.py#L1316-L1432",
                "code": dedent(
                    """
                    def __init__(self, *, provider, workspace, ...):
                        self.context = ContextBuilder(workspace)
                        self.sessions = session_manager or SessionManager(workspace)
                        self.tools = ToolRegistry()
                        self.subagents = SubagentManager(self.tools, self.sessions, ...)
                        self._processing_lock = asyncio.Lock()

                        self.memory_consolidator = MemoryConsolidator(
                            workspace=workspace,
                            provider=provider,
                            build_messages=self.context.build_messages,
                            get_tool_definitions=self.tools.get_definitions,
                            ...
                        )
                        self._register_default_tools()
                    """
                ).strip(),
            }
        ]
    },
    "32-tool-注册定义-agent-的-action-space": {
        "snippets": [
            {
                "label": "_register_default_tools() 节选",
                "file": "miniclaw/agent/loop.py",
                "line_range": "L1433-L1468",
                "url": "https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/loop.py#L1433-L1468",
                "code": dedent(
                    """
                    def _register_default_tools(self) -> None:
                        allowed_dir = self.workspace if self.restrict_to_workspace else None
                        extra_read = [BUILTIN_SKILLS_DIR] if allowed_dir else None

                        self.tools.register(ReadFileTool(
                            workspace=self.workspace,
                            allowed_dir=allowed_dir,
                            extra_allowed_dirs=extra_read,
                        ))
                        for cls in (WriteFileTool, EditFileTool, ListDirTool):
                            self.tools.register(cls(workspace=self.workspace, allowed_dir=allowed_dir))
                    """
                ).strip(),
            }
        ]
    },
    "33-mcp-连接把外部工具服务器接入本地动作空间": {
        "snippets": [
            {
                "label": "_connect_mcp() 节选",
                "file": "miniclaw/agent/loop.py",
                "line_range": "L1470-L1515",
                "url": "https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/loop.py#L1470-L1515",
                "code": dedent(
                    """
                    async def _connect_mcp(self) -> None:
                        if self._mcp_connected or self._mcp_connecting or not self._mcp_servers:
                            return
                        self._mcp_connecting = True
                        try:
                            self._mcp_stack = AsyncExitStack()
                            await self._mcp_stack.__aenter__()
                            await connect_mcp_servers(self._mcp_servers, self.tools, self._mcp_stack)
                            self._mcp_connected = True
                        except BaseException as e:
                            logger.error("Failed to connect MCP servers: %s", e)
                            ...
                    """
                ).strip(),
            }
        ]
    },
    "34-_set_tool_context把路由信息注入需要感知会话来源的工具": {
        "snippets": [
            {
                "label": "_set_tool_context() 节选",
                "file": "miniclaw/agent/loop.py",
                "line_range": "L1517-L1521",
                "url": "https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/loop.py#L1517-L1521",
                "code": dedent(
                    """
                    def _set_tool_context(self, msg: InboundMessage) -> None:
                        self.tools.set_context("message", channel=msg.channel, chat_id=msg.chat_id, message_id=msg.message_id)
                        self.tools.set_context("spawn", channel=msg.channel, chat_id=msg.chat_id)
                        self.tools.set_context("cron", channel=msg.channel, chat_id=msg.chat_id)
                    """
                ).strip(),
            }
        ]
    },
    "35-_strip_think-与-_tool_hintprogress-streaming-的前处理": {
        "snippets": [
            {
                "label": "helper 函数节选",
                "file": "miniclaw/agent/loop.py",
                "line_range": "L1523-L1549",
                "url": "https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/loop.py#L1523-L1549",
                "code": dedent(
                    """
                    def _strip_think(self, text: str | None) -> str:
                        if not text:
                            return ""
                        text = re.sub(r"<think>.*?</think>", "", text, flags=re.S | re.I)
                        return text.strip()

                    def _tool_hint(self, call: ToolCall) -> str:
                        args = call.arguments or {}
                        preview = ", ".join(f"{k}={args[k]!r}" for k in list(args)[:2])
                        return f"{call.name}({preview})"
                    """
                ).strip(),
            },
            {
                "label": "progress streaming 使用点",
                "file": "miniclaw/agent/loop.py",
                "line_range": "L1593-L1604",
                "url": "https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/loop.py#L1593-L1604",
                "code": dedent(
                    """
                    if progress:
                        hints = [self._tool_hint(call) for call in tool_calls]
                        await progress(
                            "tool_calls",
                            f"Calling {', '.join(hints)}",
                            {"tool_calls": [call.model_dump() for call in tool_calls]},
                        )
                    """
                ).strip(),
            },
        ]
    },
    "36-_run_agent_loopminiclaw-的推理执行闭环": {
        "snippets": [
            {
                "label": "_run_agent_loop() 主循环节选",
                "file": "miniclaw/agent/loop.py",
                "line_range": "L1552-L1669",
                "url": "https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/loop.py#L1552-L1669",
                "code": dedent(
                    """
                    async def _run_agent_loop(self, messages, *, progress=None):
                        iteration = 0
                        while iteration < self.max_iterations:
                            tool_defs = self.tools.get_definitions()
                            response = await self.provider.chat_with_retry(
                                messages=messages,
                                tools=tool_defs,
                                model=self.model,
                            )

                            if response.has_tool_calls:
                                messages = self.context.add_assistant_message(messages, "", tool_calls=response.tool_calls)
                                for call in response.tool_calls:
                                    result = await self.tools.execute(call.name, call.arguments)
                                    messages = self.context.add_tool_result(messages, call.id, call.name, result)
                                iteration += 1
                                continue

                            final_content = self._strip_think(response.content)
                            messages = self.context.add_assistant_message(messages, final_content)
                            break
                    """
                ).strip(),
            },
            {
                "label": "防污染与最大迭代保护",
                "file": "miniclaw/agent/loop.py",
                "line_range": "L1657-L1669",
                "url": "https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/loop.py#L1657-L1669",
                "code": dedent(
                    """
                    if response.finish_reason == "error":
                        # Skip persisting error content to avoid poison context.
                        final_content = clean_content or "Sorry, I couldn't process that."
                        break

                    if iteration >= self.max_iterations:
                        final_content = f"Exceeded maximum tool iterations ({self.max_iterations})."
                    """
                ).strip(),
            },
        ]
    },
    "37-run主守护循环不是单次请求处理": {
        "snippets": [
            {
                "label": "run() 节选",
                "file": "miniclaw/agent/loop.py",
                "line_range": "L1675-L1715",
                "url": "https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/loop.py#L1675-L1715",
                "code": dedent(
                    """
                    async def run(self) -> None:
                        self._running = True
                        await self._connect_mcp()
                        while self._running:
                            try:
                                msg = await asyncio.wait_for(self.bus.consume_inbound(), timeout=0.5)
                            except asyncio.TimeoutError:
                                continue
                            await self._dispatch(msg)
                    """
                ).strip(),
            }
        ]
    },
    "38-_dispatch外层并发内层串行": {
        "snippets": [
            {
                "label": "_dispatch() 节选",
                "file": "miniclaw/agent/loop.py",
                "line_range": "L1767-L1805",
                "url": "https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/loop.py#L1767-L1805",
                "code": dedent(
                    """
                    async def _dispatch(self, msg: InboundMessage) -> None:
                        if msg.content.strip() == "/stop":
                            ...
                            return

                        async with self._processing_lock:
                            reply = await self._process_message(msg, progress=self._emit_progress)
                            await self.bus.publish_outbound(reply)
                    """
                ).strip(),
            }
        ]
    },
    "39-_process_message一次消息处理的完整入口": {
        "snippets": [
            {
                "label": "system message 分支",
                "file": "miniclaw/agent/loop.py",
                "line_range": "L1845-L1884",
                "url": "https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/loop.py#L1845-L1884",
                "code": dedent(
                    """
                    async def _process_message(self, msg: InboundMessage, *, progress=None) -> OutboundMessage:
                        if msg.system:
                            content = self._handle_system_message(msg)
                            return OutboundMessage(
                                channel=msg.channel,
                                chat_id=msg.chat_id,
                                content=content,
                            )
                    """
                ).strip(),
            },
            {
                "label": "正常消息处理主路径",
                "file": "miniclaw/agent/loop.py",
                "line_range": "L1885-L1996",
                "url": "https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/loop.py#L1885-L1996",
                "code": dedent(
                    """
                    self._set_tool_context(msg)
                    session = self.sessions.get_or_create(msg.channel, msg.chat_id)
                    history = session.get_history()
                    messages = self.context.build_messages(
                        history=history,
                        user_text=msg.content,
                        channel=msg.channel,
                        chat_id=msg.chat_id,
                    )
                    final_content = await self._run_agent_loop(messages, progress=progress)
                    session.add_user_message(msg.content)
                    session.add_assistant_message(final_content)
                    await self.memory_consolidator.maybe_consolidate_session(session)
                    """
                ).strip(),
            },
        ]
    },
    "310-session-持久化为什么要专门保存-turn而不是只保存最终答案": {
        "snippets": [
            {
                "label": "Session.add_message() 节选",
                "file": "miniclaw/session/manager.py",
                "line_range": "L737-L776",
                "url": "https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/session/manager.py#L737-L776",
                "code": dedent(
                    """
                    def add_message(self, role: str, content: str, **kwargs):
                        entry = {
                            "role": role,
                            "content": content,
                            "timestamp": datetime.now().isoformat(),
                            **kwargs,
                        }
                        with self.file.open("a", encoding="utf-8") as f:
                            f.write(json.dumps(entry, ensure_ascii=False) + "\\n")
                    """
                ).strip(),
            },
            {
                "label": "Session.get_history() 节选",
                "file": "miniclaw/session/manager.py",
                "line_range": "L845-L864",
                "url": "https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/session/manager.py#L845-L864",
                "code": dedent(
                    """
                    def get_history(self) -> list[dict]:
                        entries = self._read_all_messages()
                        entries = entries[self.last_consolidated :]
                        while entries and entries[0].get("role") not in {"user", "system"}:
                            entries = entries[1:]
                        return entries
                    """
                ).strip(),
            },
        ]
    },
    "41-contextbuilder__init__上下文层只依赖-workspacememoryskills": {
        "snippets": [
            {
                "label": "ContextBuilder.__init__() 节选",
                "file": "miniclaw/agent/context.py",
                "line_range": "L635-L646",
                "url": "https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/context.py#L635-L646",
                "code": dedent(
                    """
                    class ContextBuilder:
                        def __init__(self, workspace: Path):
                            self.workspace = workspace
                            self.memory = MemoryStore(workspace)
                            self.skills = SkillsLoader(workspace)
                    """
                ).strip(),
            }
        ]
    },
    "42-build_system_promptsystem-prompt-不是一段字符串而是多层拼装": {
        "snippets": [
            {
                "label": "build_system_prompt() 节选",
                "file": "miniclaw/agent/context.py",
                "line_range": "L647-L686",
                "url": "https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/context.py#L647-L686",
                "code": dedent(
                    """
                    def build_system_prompt(self) -> str:
                        parts = [self._get_identity()]

                        bootstrap = self._load_bootstrap_files()
                        if bootstrap:
                            parts.append("# Workspace Instructions\\n" + bootstrap)

                        memory_ctx = self.memory.get_memory_context()
                        if memory_ctx:
                            parts.append("# Memory\\n" + memory_ctx)

                        always_skills, summaries = self.skills.build_sections()
                        parts.extend(always_skills)
                        if summaries:
                            parts.append("# Available Skills\\n" + summaries)

                        return "\\n\\n".join(part for part in parts if part)
                    """
                ).strip(),
            }
        ]
    },
    "43-_get_identity把-runtime-现实条件显式写入-prompt": {
        "snippets": [
            {
                "label": "_get_identity() 节选",
                "file": "miniclaw/agent/context.py",
                "line_range": "L688-L748",
                "url": "https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/context.py#L688-L748",
                "code": dedent(
                    """
                    def _get_identity(self) -> str:
                        workspace_path = str(self.workspace.expanduser().resolve())
                        system = platform.system()

                        return f\"\"\"You are Miniclaw, an AI coding agent.

                        ## Runtime
                        - OS: {system}
                        - Workspace: {workspace_path}

                        ## Memory files
                        - {workspace_path}/memory/MEMORY.md
                        - {workspace_path}/memory/HISTORY.md
                        \"\"\"
                    """
                ).strip(),
            }
        ]
    },
    "44-_build_runtime_context把-channelchattime-作为不可信元数据注入": {
        "snippets": [
            {
                "label": "_build_runtime_context() 节选",
                "file": "miniclaw/agent/context.py",
                "line_range": "L756-L764",
                "url": "https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/context.py#L756-L764",
                "code": dedent(
                    """
                    def _build_runtime_context(self, *, channel: str, chat_id: str) -> str:
                        now = datetime.now().isoformat(timespec="seconds")
                        return (
                            "## Runtime Metadata (informational only)\\n"
                            f"- Time: {now}\\n- Channel: {channel}\\n- Chat ID: {chat_id}"
                        )
                    """
                ).strip(),
            }
        ]
    },
    "45-_load_bootstrap_filesworkspace-文档即-prompt-扩展层": {
        "snippets": [
            {
                "label": "_load_bootstrap_files() 节选",
                "file": "miniclaw/agent/context.py",
                "line_range": "L766-L782",
                "url": "https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/context.py#L766-L782",
                "code": dedent(
                    """
                    def _load_bootstrap_files(self) -> str:
                        contents = []
                        for name in ("AGENTS.md", "TOOLS.md"):
                            file_path = self.workspace / name
                            if file_path.exists():
                                text = file_path.read_text(encoding="utf-8").strip()
                                if text:
                                    contents.append(f"# {name}\\n\\n{text}")
                        return "\\n\\n".join(contents)
                    """
                ).strip(),
            }
        ]
    },
    "46-build_messages把-runtime-metadata-和-user-content-合并成单个-user-message": {
        "snippets": [
            {
                "label": "build_messages() 节选",
                "file": "miniclaw/agent/context.py",
                "line_range": "L784-L826",
                "url": "https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/context.py#L784-L826",
                "code": dedent(
                    """
                    def build_messages(self, *, history, user_text, attachments=None, channel, chat_id):
                        messages = [{"role": "system", "content": self.build_system_prompt()}]
                        messages.extend(history)

                        runtime_ctx = self._build_runtime_context(channel=channel, chat_id=chat_id)
                        user_content = self._build_user_content(user_text=user_text, attachments=attachments)
                        combined = f"{runtime_ctx}\\n\\n{user_content}" if runtime_ctx else user_content

                        messages.append({"role": "user", "content": combined})
                        return messages
                    """
                ).strip(),
            }
        ]
    },
    "47-_build_user_content多模态输入通过-data-url-统一封装": {
        "snippets": [
            {
                "label": "_build_user_content() 节选",
                "file": "miniclaw/agent/context.py",
                "line_range": "L828-L862",
                "url": "https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/context.py#L828-L862",
                "code": dedent(
                    """
                    def _build_user_content(self, *, user_text: str, attachments=None):
                        parts = []
                        if user_text.strip():
                            parts.append({"type": "text", "text": user_text})

                        for attachment in attachments or []:
                            if attachment.mime_type.startswith("image/"):
                                data_url = attachment.to_data_url()
                                parts.append({"type": "input_image", "image_url": data_url})

                        return parts if len(parts) > 1 else user_text
                    """
                ).strip(),
            }
        ]
    },
    "48-add_tool_result-与-add_assistant_messagecontextbuilder-也负责消息规范化": {
        "snippets": [
            {
                "label": "add_tool_result() / add_assistant_message()",
                "file": "miniclaw/agent/context.py",
                "line_range": "L864-L905",
                "url": "https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/context.py#L864-L905",
                "code": dedent(
                    """
                    def add_tool_result(self, messages, tool_call_id, name, result):
                        messages.append({
                            "role": "tool",
                            "tool_call_id": tool_call_id,
                            "name": name,
                            "content": result,
                        })
                        return messages

                    def add_assistant_message(self, messages, content, tool_calls=None):
                        entry = {"role": "assistant", "content": content}
                        if tool_calls:
                            entry["tool_calls"] = tool_calls
                        messages.append(entry)
                        return messages
                    """
                ).strip(),
            }
        ]
    },
    "5-memorypy长期记忆不是魔法而是另一次受控工具调用": {
        "snippets": [
            {
                "label": "MemoryStore.consolidate() 节选",
                "file": "miniclaw/agent/memory.py",
                "line_range": "L1134-L1238",
                "url": "https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/memory.py#L1134-L1238",
                "code": dedent(
                    """
                    async def consolidate(self, messages, provider, model) -> bool:
                        chat_messages = self.build_consolidation_messages(messages)
                        try:
                            response = await provider.chat_with_retry(
                                messages=chat_messages,
                                tools=_SAVE_MEMORY_TOOL,
                                model=model,
                                tool_choice="required",
                            )
                        except ValueError as exc:
                            if "tool_choice=required" not in str(exc):
                                raise
                            response = await provider.chat_with_retry(
                                messages=chat_messages,
                                tools=_SAVE_MEMORY_TOOL,
                                model=model,
                            )
                    """
                ).strip(),
            },
            {
                "label": "MemoryConsolidator 注入点",
                "file": "miniclaw/agent/memory.py",
                "line_range": "L1293-L1329",
                "url": "https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/memory.py#L1293-L1329",
                "code": dedent(
                    """
                    class MemoryConsolidator:
                        def __init__(self, *, workspace, provider, build_messages, get_tool_definitions, ...):
                            self.store = MemoryStore(workspace)
                            self.provider = provider
                            self.build_messages = build_messages
                            self.get_tool_definitions = get_tool_definitions
                    """
                ).strip(),
            },
            {
                "label": "按 token / turn 触发 consolidate",
                "file": "miniclaw/agent/memory.py",
                "line_range": "L1457-L1513",
                "url": "https://github.com/MMJTT/Miniclaw/blob/main/miniclaw/agent/memory.py#L1457-L1513",
                "code": dedent(
                    """
                    async def maybe_consolidate_session(self, session) -> bool:
                        messages = session.get_history()
                        if not self.should_consolidate(messages):
                            return False
                        ok = await self.store.consolidate(messages, self.provider, self.model)
                        if ok:
                            session.mark_consolidated()
                        return ok
                    """
                ).strip(),
            },
        ]
    },
}


STYLE = """
@font-face {
  font-family: "JetBrains Mono";
  src:
    local("JetBrains Mono"),
    local("JetBrainsMono-Regular"),
    local("JetBrains Mono Regular"),
    url("./assets/fonts/JetBrainsMono-Regular.woff2") format("woff2");
  font-style: normal;
  font-weight: 400;
  font-display: swap;
}

@font-face {
  font-family: "JetBrains Mono";
  src:
    local("JetBrains Mono SemiBold"),
    local("JetBrainsMono-SemiBold"),
    local("JetBrains Mono"),
    url("./assets/fonts/JetBrainsMono-SemiBold.woff2") format("woff2");
  font-style: normal;
  font-weight: 600 700;
  font-display: swap;
}

@font-face {
  font-family: "Maple Mono";
  src:
    local("Maple Mono"),
    local("MapleMono"),
    local("Maple Mono Regular"),
    url("./assets/fonts/MapleMonoNormalNL-Regular.ttf.woff2") format("woff2");
  font-style: normal;
  font-weight: 400;
  font-display: swap;
}

@font-face {
  font-family: "Maple Mono";
  src:
    local("Maple Mono Medium"),
    local("MapleMono-Medium"),
    local("Maple Mono"),
    url("./assets/fonts/MapleMonoNormalNL-Medium.ttf.woff2") format("woff2");
  font-style: normal;
  font-weight: 500 600;
  font-display: swap;
}

:root {
  --bg: #f6f8fa;
  --panel: rgba(255, 255, 255, 0.98);
  --panel-2: #ffffff;
  --panel-3: #f6f8fa;
  --text: #16181d;
  --muted: #4b5563;
  --line: #d0d7de;
  --line-strong: #c1c8d0;
  --accent: #1f5fa8;
  --accent-strong: #123d6a;
  --accent-soft: #edf3fb;
  --hero-title: #0b1f33;
  --heading-h2: #123d6a;
  --heading-h3: #7a4925;
  --heading-h4: #365a5a;
  --success: #1a7f37;
  --code-border: #d0d7de;
  --code-inline: #f6f8fa;
  --shadow: 0 16px 36px rgba(31, 35, 40, 0.07);
  --shadow-soft: 0 8px 20px rgba(31, 35, 40, 0.05);
  --max: 1820px;
  --radius: 24px;
  --font-body: "Songti SC", "STSong", "SimSun", "Noto Serif CJK SC", "Source Han Serif SC", serif;
  --font-heading: "Songti SC", "STSong", "SimSun", "Noto Serif CJK SC", "Source Han Serif SC", serif;
  --font-mono: "JetBrains Mono", "SFMono-Regular", Menlo, Monaco, Consolas, "Liberation Mono", monospace;
  --font-note-mono: "Maple Mono", "JetBrains Mono", "SFMono-Regular", Menlo, Monaco, Consolas, "Liberation Mono", monospace;
}
* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
button,
input,
textarea,
select {
  font: inherit;
}
body {
  margin: 0;
  color: var(--text);
  font-family: var(--font-body);
  line-height: 1.78;
  background: linear-gradient(180deg, #f7f8fa 0%, #eef1f5 100%);
}
a { color: var(--accent-strong); text-decoration: none; }
a:hover { text-decoration: underline; }
.shell {
  max-width: var(--max);
  margin: 0 auto;
  padding: 28px;
}
.hero {
  position: relative;
  overflow: hidden;
  display: grid;
  grid-template-columns: minmax(0, 1.2fr) minmax(300px, 0.8fr);
  gap: 24px;
  padding: 42px;
  border: 1px solid var(--line);
  border-radius: 34px;
  background: linear-gradient(180deg, #ffffff 0%, #f6f8fa 100%);
  box-shadow: var(--shadow);
}
.hero::after {
  content: "";
  position: absolute;
  right: -80px;
  bottom: -130px;
  width: 320px;
  height: 320px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(31, 95, 168, 0.08), transparent 68%);
  pointer-events: none;
}
.hero-kicker {
  margin: 0 0 10px;
  color: var(--accent-strong);
  font-size: 12px;
  letter-spacing: 0.18em;
  font-weight: 700;
  text-transform: uppercase;
}
.hero h1 {
  margin: 0 0 14px;
  font-family: var(--font-heading);
  font-size: clamp(34px, 4.1vw, 52px);
  color: var(--hero-title);
  line-height: 1.08;
  letter-spacing: 0.01em;
}
.hero p {
  margin: 0;
  color: var(--muted);
  max-width: 860px;
  font-size: 16px;
}
.pillbar {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 22px;
}
.pill {
  border: 1px solid #d0d7de;
  background: #f6f8fa;
  color: #24292f;
  padding: 8px 12px;
  border-radius: 999px;
  font-size: 13px;
  font-weight: 700;
}
.hero-actions,
.action-row,
.sidebar-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}
.hero-actions { margin-top: 22px; }
.action-btn,
.mini-link {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  border-radius: 999px;
  font-weight: 700;
  transition: transform 0.18s ease, background 0.18s ease, border-color 0.18s ease;
}
.action-btn {
  padding: 11px 16px;
  border: 1px solid var(--accent);
  background: var(--accent);
  color: #ffffff;
  box-shadow: 0 1px 2px rgba(31, 35, 40, 0.06);
}
.action-btn:hover,
.mini-link:hover {
  text-decoration: none;
  transform: translateY(-1px);
}
.action-btn.secondary {
  background: #ffffff;
  color: #24292f;
  border-color: #d0d7de;
}
.action-btn.ghost {
  background: #ffffff;
  color: var(--text);
  border-color: #d0d7de;
}
.stats {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 14px;
  align-self: end;
}
.stat-card {
  padding: 18px 18px 16px;
  border-radius: 18px;
  background: rgba(255,255,255,0.9);
  border: 1px solid var(--line);
  box-shadow: var(--shadow-soft);
}
.stat-label {
  color: var(--muted);
  font-size: 12px;
  margin-bottom: 6px;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}
.stat-value {
  font-size: 14px;
  font-weight: 700;
  color: var(--text);
}
.layout {
  display: grid;
  grid-template-columns: 264px minmax(0, 1fr);
  gap: 24px;
  margin-top: 26px;
  align-items: start;
}
.sidebar {
  position: sticky;
  top: 18px;
  padding: 18px;
  border-radius: var(--radius);
  background: linear-gradient(180deg, rgba(255,255,255,0.98) 0%, rgba(248,250,253,0.96) 100%);
  border: 1px solid var(--line);
  box-shadow: var(--shadow-soft);
  max-height: calc(100vh - 36px);
  overflow: auto;
  backdrop-filter: blur(8px);
}
.sidebar::before {
  content: "";
  display: block;
  height: 5px;
  margin: -18px -18px 16px;
  border-radius: 24px 24px 0 0;
  background: linear-gradient(90deg, #123d6a 0%, #2f6ea4 46%, #7a4925 100%);
}
.sidebar-head h2 {
  margin: 0 0 8px;
  font-size: 16px;
  color: var(--hero-title);
}
.sidebar-head p,
.sidebar-tip {
  margin: 0;
  color: var(--muted);
  font-size: 13px;
}
.sidebar-head {
  padding-bottom: 12px;
  border-bottom: 1px solid #d7e0ea;
}
.sidebar-actions {
  margin: 12px 0 14px;
}
.mini-link {
  padding: 6px 11px;
  border: 1px solid #cbd8e5;
  background: linear-gradient(180deg, #ffffff 0%, #f4f7fb 100%);
  color: var(--accent-strong);
  font-size: 11.5px;
  box-shadow: 0 4px 10px rgba(18, 61, 106, 0.06);
}
#toc {
  display: grid;
  gap: 3px;
}
.toc-item {
  display: block;
  padding: 7px 9px;
  border-radius: 12px;
  color: var(--muted);
  font-size: 13.5px;
  transition: background 0.18s ease, color 0.18s ease, transform 0.18s ease;
}
.toc-item:hover {
  background: #edf4fc;
  color: var(--text);
  text-decoration: none;
  transform: translateX(1px);
}
.toc-item.active {
  background: #edf4fc;
  color: var(--accent-strong);
  font-weight: 700;
  box-shadow: inset 3px 0 0 var(--accent-strong);
}
.toc-item.l1 {
  font-weight: 700;
  color: #24364c;
  margin-top: 7px;
}
.toc-item.l2 {
  padding-left: 16px;
  font-size: 12.5px;
}
.main {
  min-width: 0;
  padding: 34px 34px;
  border-radius: 28px;
  background: var(--panel-2);
  border: 1px solid var(--line);
  box-shadow: var(--shadow);
}
.main h1:first-child { display: none; }
.main h1,
.main h2,
.main h3,
.main h4 {
  line-height: 1.24;
  scroll-margin-top: 28px;
  letter-spacing: 0.01em;
}
.main h2,
.main h3,
.main h4 {
  font-family: var(--font-heading);
}
.main h2 {
  position: relative;
  font-size: 30px;
  margin: 48px 0 16px;
  padding-top: 14px;
  border-top: 1px solid #ccd6e2;
  color: var(--heading-h2);
}
.main h3 {
  font-size: 22px;
  margin: 30px 0 12px;
  color: var(--heading-h3);
}
.main h4 {
  font-size: 18px;
  margin: 18px 0 10px;
  color: var(--heading-h4);
}
.main p,
.main li,
.main blockquote,
.main table {
  max-width: 980px;
}
.main p,
.main li { color: var(--text); }
.main strong { color: #7a4925; }
.lead {
  margin: 0;
  color: var(--muted);
  font-size: 15.5px;
}
.eyebrow {
  margin: 0 0 8px;
  color: var(--accent-strong);
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.16em;
  text-transform: uppercase;
}
.report-panel {
  position: relative;
  overflow: hidden;
  margin: 10px 0 30px;
  padding: 24px 24px 22px;
  border: 1px solid #d8dee4;
  border-radius: 22px;
  background: linear-gradient(180deg, #ffffff 0%, #fbfcfd 100%);
  box-shadow: 0 8px 20px rgba(31, 35, 40, 0.04);
}
.report-panel::before {
  content: "";
  position: absolute;
  inset: 0 auto auto 0;
  width: 100%;
  height: 6px;
  background: linear-gradient(90deg, #123d6a 0%, #2f6ea4 52%, #d5e3f2 100%);
}
.intro-panel::before {
  background: linear-gradient(90deg, #123d6a 0%, #2f6ea4 45%, #5e97c3 100%);
}
#scenario-and-benchmark::before {
  background: linear-gradient(90deg, #1f5a46 0%, #4b8d77 42%, #c9e1d8 100%);
}
#interview-playbook::before {
  background: linear-gradient(90deg, #7a4925 0%, #ad6a38 45%, #efd6bf 100%);
}
#interview-drill-packs::before,
.faq-panel::before {
  background: linear-gradient(90deg, #6c4a96 0%, #8d6bb7 42%, #e1d4f2 100%);
}
.glossary-panel::before {
  background: linear-gradient(90deg, #2b5f73 0%, #4f89a2 42%, #d2e6ef 100%);
}
.report-panel h2 {
  margin-top: 0;
  border-top: none;
  padding-top: 0;
}
.insight-grid,
.path-strip,
.glossary-grid {
  display: grid;
  gap: 14px;
}
.insight-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); margin-top: 18px; }
.path-strip { grid-template-columns: repeat(3, minmax(0, 1fr)); margin-top: 18px; }
.glossary-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); margin-top: 18px; }
.insight-card,
.path-step,
.glossary-card {
  border-radius: 18px;
  border: 1px solid var(--line);
  background: #ffffff;
}
.insight-card {
  padding: 18px;
}
.insight-card h3 {
  margin: 0 0 8px;
  font-size: 18px;
}
.insight-card p {
  margin: 0;
  color: var(--muted);
}
.path-step {
  display: flex;
  gap: 12px;
  padding: 16px;
}
.path-step span {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 30px;
  height: 30px;
  border-radius: 999px;
  background: var(--accent-soft);
  color: var(--accent-strong);
  font-weight: 800;
}
.path-step strong {
  display: block;
  margin-bottom: 4px;
}
.path-step p,
.section-note {
  margin: 0;
  color: var(--muted);
}
.action-row { margin-top: 18px; }
.section-note {
  margin-top: 16px;
  padding: 14px 16px;
  border-radius: 16px;
  background: #f6f8fa;
  border: 1px solid #d8dee4;
}
.framework-grid,
.drill-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
  margin-top: 18px;
}
.framework-card,
.drill-card {
  border-radius: 18px;
  border: 1px solid var(--line);
  background: #ffffff;
  padding: 18px;
}
.framework-card h3,
.drill-card h3 {
  margin: 0 0 10px;
  font-size: 18px;
}
.framework-card p,
.framework-card li,
.drill-card li {
  color: var(--text);
}
.framework-card ul,
.framework-card ol,
.drill-card ul {
  margin: 0;
}
.faq-toolbar {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 14px;
  align-items: end;
  margin-top: 18px;
}
.faq-search-field {
  min-width: min(100%, 440px);
}
.faq-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}
.faq-action-btn {
  padding: 8px 12px;
  border-radius: 12px;
  border: 1px solid #d0d7de;
  background: #ffffff;
  color: #1f2328;
  font-size: 12px;
  font-weight: 700;
  cursor: pointer;
}
.faq-action-btn:hover {
  background: #f6f8fa;
}
.faq-filter-row {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 14px;
}
.faq-filter {
  border: 1px solid var(--line);
  background: #ffffff;
  color: var(--muted);
  border-radius: 999px;
  padding: 8px 12px;
  font-size: 12px;
  font-weight: 700;
  cursor: pointer;
}
.faq-filter.active {
  background: var(--accent-soft);
  border-color: #bfd4ea;
  color: var(--accent-strong);
}
.faq-list {
  display: grid;
  gap: 14px;
  margin-top: 18px;
}
.faq-item {
  border: 1px solid var(--line);
  border-radius: 18px;
  background: #ffffff;
  overflow: hidden;
}
.faq-item[hidden] {
  display: none;
}
.faq-item summary {
  position: relative;
  display: flex;
  align-items: start;
  gap: 14px;
  list-style: none;
  cursor: pointer;
  padding: 16px 18px;
  font-weight: 700;
}
.faq-item summary::-webkit-details-marker { display: none; }
.faq-item summary::after {
  content: "+";
  margin-left: auto;
  color: var(--accent-strong);
  font-size: 22px;
  line-height: 1;
}
.faq-item[open] summary::after { content: "−"; }
.faq-item[open] summary {
  background: #f6f8fa;
  border-bottom: 1px solid var(--line);
}
.faq-index {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 42px;
  height: 32px;
  border-radius: 999px;
  background: var(--accent-soft);
  color: var(--accent-strong);
  font-size: 12px;
  letter-spacing: 0.06em;
}
.faq-summary-copy {
  flex: 1;
  min-width: 0;
  display: grid;
  gap: 7px;
}
.faq-question {
  display: block;
}
.faq-summary-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.faq-pill {
  display: inline-flex;
  align-items: center;
  padding: 4px 8px;
  border-radius: 999px;
  border: 1px solid #d8dee4;
  background: #f6f8fa;
  color: #57606a;
  font-size: 11px;
  font-weight: 800;
  letter-spacing: 0.04em;
}
.faq-pill-core {
  background: #eef8f3;
  border-color: #c5e6d4;
  color: #14694f;
}
.faq-pill-advanced {
  background: #fff6e8;
  border-color: #f0d7ac;
  color: #9a6700;
}
.faq-pill-deep {
  background: #f3f0ff;
  border-color: #d9d2ff;
  color: #6f42c1;
}
.faq-pill-theme {
  background: #f6f8fa;
  color: #57606a;
}
.faq-body {
  padding: 16px 18px 18px;
}
.faq-body > p {
  margin: 0 0 12px;
}
.faq-body > p:last-child { margin-bottom: 0; }
.faq-quick-answer,
.faq-intent {
  margin: 0 0 12px;
  padding: 12px 14px;
  border-radius: 14px;
  border: 1px solid #d8dee4;
  background: #f6f8fa;
}
.faq-quick-answer {
  color: #1f2328;
  font-weight: 600;
}
.faq-intent {
  color: #475569;
}
.faq-followups {
  margin: 0 0 14px;
  padding-left: 22px;
  color: #334155;
}
.faq-followups li + li {
  margin-top: 4px;
}
.faq-label {
  margin: 0 0 10px;
  color: var(--accent-strong);
  font-size: 12px;
  font-weight: 800;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}
.faq-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 12px;
}
.faq-chips span,
.drawer-chip {
  display: inline-flex;
  align-items: center;
  padding: 5px 9px;
  border-radius: 999px;
  background: #f6f8fa;
  border: 1px solid #d8dee4;
  color: #57606a;
  font-size: 12px;
  font-weight: 700;
}
.glossary-toolbar-row {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 14px;
  align-items: end;
  margin-top: 18px;
  padding: 16px 18px;
  border-radius: 18px;
  border: 1px solid #d7e2ea;
  background: linear-gradient(180deg, #f9fbfd 0%, #f3f7fa 100%);
}
.glossary-overview {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 14px;
  margin: 20px 0 6px;
}
.glossary-overview-card,
.glossary-card,
.glossary-filter {
  --category-accent: var(--accent-strong);
  --category-tint: var(--accent-soft);
  --category-border: #bfd4ea;
}
.glossary-overview-card[data-category="agent-runtime"],
.glossary-card[data-category="agent-runtime"],
.glossary-filter[data-category="agent-runtime"] {
  --category-accent: #2b5d87;
  --category-tint: #eef4fb;
  --category-border: #cad9ea;
}
.glossary-overview-card[data-category="context-memory"],
.glossary-card[data-category="context-memory"],
.glossary-filter[data-category="context-memory"] {
  --category-accent: #7a4925;
  --category-tint: #fbf3eb;
  --category-border: #e5cdb7;
}
.glossary-overview-card[data-category="finance-qa"],
.glossary-card[data-category="finance-qa"],
.glossary-filter[data-category="finance-qa"] {
  --category-accent: #1d6a59;
  --category-tint: #edf8f4;
  --category-border: #bfded2;
}
.glossary-overview-card[data-category="reliability-eval"],
.glossary-card[data-category="reliability-eval"],
.glossary-filter[data-category="reliability-eval"] {
  --category-accent: #6a4a95;
  --category-tint: #f4effb;
  --category-border: #d9cbef;
}
.glossary-overview-card {
  position: relative;
  padding: 16px 16px 15px;
  border-radius: 18px;
  border: 1px solid var(--category-border);
  background: linear-gradient(180deg, var(--category-tint) 0%, #ffffff 100%);
  box-shadow: 0 8px 18px rgba(31, 35, 40, 0.04);
}
.glossary-overview-card::before {
  content: "";
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  width: 4px;
  border-radius: 18px 0 0 18px;
  background: var(--category-accent);
}
.glossary-overview-kicker {
  display: inline-flex;
  align-items: center;
  margin-bottom: 10px;
  padding: 4px 8px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.72);
  color: var(--category-accent);
  font-size: 11px;
  font-weight: 800;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}
.glossary-overview-card strong {
  display: block;
  margin-bottom: 6px;
  color: #111827;
  font-size: 20px;
}
.glossary-overview-card p {
  margin: 0;
  color: #475467;
  font-size: 13px;
  line-height: 1.65;
}
.search-field {
  display: grid;
  gap: 8px;
  min-width: min(100%, 440px);
}
.search-field span {
  color: var(--accent-strong);
  font-size: 12px;
  font-weight: 800;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}
.search-field input {
  width: 100%;
  padding: 12px 14px;
  border-radius: 14px;
  border: 1px solid var(--line-strong);
  background: #ffffff;
  color: var(--text);
  font: inherit;
  box-shadow: inset 0 1px 2px rgba(20, 34, 56, 0.03);
}
.search-field input:focus {
  outline: 2px solid rgba(0, 92, 197, 0.16);
  border-color: #78a9d8;
}
.glossary-help {
  color: var(--muted);
  font-size: 13px;
}
.glossary-filter-row {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 16px;
}
.glossary-filter {
  border: 1px solid var(--line);
  background: #ffffff;
  color: var(--muted);
  border-radius: 999px;
  padding: 8px 12px;
  font-size: 12px;
  font-weight: 700;
  cursor: pointer;
  transition: background 0.18s ease, border-color 0.18s ease, color 0.18s ease, transform 0.18s ease;
}
.glossary-filter:hover {
  transform: translateY(-1px);
}
.glossary-filter.active {
  background: var(--category-tint);
  border-color: var(--category-border);
  color: var(--category-accent);
  box-shadow: inset 0 0 0 1px rgba(255,255,255,0.35);
}
.glossary-card {
  position: relative;
  overflow: hidden;
  display: grid;
  align-content: start;
  gap: 11px;
  width: 100%;
  padding: 18px 18px 16px;
  text-align: left;
  color: var(--text);
  cursor: pointer;
  border: 1px solid var(--category-border);
  background: linear-gradient(180deg, var(--category-tint) 0%, #ffffff 30%);
  box-shadow: 0 10px 22px rgba(20, 34, 56, 0.05);
  transition: transform 0.22s ease, border-color 0.22s ease, box-shadow 0.22s ease;
}
.glossary-card::before {
  content: "";
  position: absolute;
  inset: 0 0 auto 0;
  height: 5px;
  background: linear-gradient(90deg, var(--category-accent) 0%, var(--category-tint) 100%);
}
.glossary-card::after {
  content: "";
  position: absolute;
  right: -34px;
  top: -36px;
  width: 120px;
  height: 120px;
  border-radius: 999px;
  background: radial-gradient(circle, rgba(255,255,255,0.82) 0%, rgba(255,255,255,0) 72%);
  pointer-events: none;
}
.glossary-card:hover,
.glossary-card.flash {
  transform: translateY(-4px);
  border-color: var(--category-accent);
  box-shadow: 0 16px 28px rgba(31, 35, 40, 0.1);
}
.glossary-card[hidden] { display: none; }
.glossary-card-head {
  display: grid;
  gap: 8px;
}
.glossary-category {
  display: inline-flex;
  align-items: center;
  width: fit-content;
  padding: 5px 8px;
  border-radius: 999px;
  background: rgba(255,255,255,0.72);
  border: 1px solid var(--category-border);
  color: var(--category-accent);
  font-size: 11px;
  font-weight: 800;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}
.glossary-term {
  font-weight: 800;
  font-size: 17px;
  color: #122033;
}
.glossary-brief {
  color: #344054;
  font-size: 14px;
  line-height: 1.6;
}
.glossary-scene {
  color: #586474;
  font-size: 13px;
  line-height: 1.65;
}
.glossary-card-foot {
  margin-top: 2px;
  color: var(--category-accent);
  font-size: 12px;
  font-weight: 700;
}
.glossary-panel .section-note {
  background: linear-gradient(180deg, #f5fafc 0%, #eef5f8 100%);
  border-color: #d4e3ea;
}
.term-inline {
  position: relative;
  display: inline;
  padding: 0;
  margin: 0 0.04em;
  border: none;
  border-radius: 0;
  background: transparent;
  color: #1f2f45;
  font: inherit;
  font-weight: 600;
  text-decoration-line: underline;
  text-decoration-style: dashed;
  text-decoration-color: #9bb4cf;
  text-decoration-thickness: 1px;
  text-underline-offset: 0.15em;
  transition: color 0.16s ease, text-decoration-color 0.16s ease;
  cursor: pointer;
}
.term-inline::after {
  content: "?";
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 0.92em;
  height: 0.92em;
  margin-left: 0.14em;
  border-radius: 999px;
  background: #f9fbfd;
  border: 1px solid #ccd9e8;
  color: #617ea2;
  font-size: 0.58em;
  font-weight: 700;
  vertical-align: text-top;
  transform: translateY(-0.06em);
  opacity: 0.52;
  transition: opacity 0.16s ease, color 0.16s ease, border-color 0.16s ease, background 0.16s ease;
}
.term-inline:hover {
  color: var(--accent-strong);
  text-decoration-color: #6f94c0;
}
.term-inline:hover::after {
  opacity: 0.9;
  background: #f1f6fb;
  border-color: #b8cbe1;
  color: #365878;
}
.term-inline:focus-visible {
  outline: 2px solid rgba(0, 92, 197, 0.16);
  outline-offset: 2px;
  border-radius: 4px;
}
.term-inline:focus-visible::after {
  opacity: 0.92;
  background: #f1f6fb;
  border-color: #b8cbe1;
  color: #365878;
}
.main blockquote {
  margin: 18px 0;
  padding: 16px 18px;
  border-left: 4px solid var(--accent);
  background: #f6f8fa;
  color: #24292f;
  border-radius: 0 14px 14px 0;
}
.main hr {
  border: none;
  height: 1px;
  background: #d8dee4;
  margin: 34px 0;
}
.main ul,
.main ol { padding-left: 24px; }
.main li + li { margin-top: 6px; }
.main code {
  font-family: var(--font-mono);
  background: #f6f8fa;
  color: #24292f;
  border: 1px solid #d8dee4;
  padding: 0.08em 0.32em;
  border-radius: 6px;
  font-size: 0.92em;
  font-weight: 600;
  letter-spacing: -0.01em;
  word-break: break-word;
}
.main h2 code,
.main h3 code {
  background: #f3f4f6;
  color: #1f2328;
  border-color: #d8dee4;
  font-weight: 700;
  box-shadow: none;
}
.code-block {
  position: relative;
  margin: 18px 0 26px;
  background: #f6f8fa;
  border: 1px solid var(--code-border);
  border-radius: 20px;
  overflow: hidden;
  box-shadow: 0 8px 18px rgba(31, 35, 40, 0.05);
}
.code-block::before {
  content: "";
  display: block;
  height: 40px;
  background: #ffffff;
  border-bottom: 1px solid #d8dee4;
}
.code-lang {
  position: absolute;
  top: 8px;
  left: 12px;
  font-size: 11.5px;
  color: #57606a;
  background: #ffffff;
  border: 1px solid #d8dee4;
  padding: 4px 8px;
  border-radius: 999px;
  font-weight: 700;
  letter-spacing: 0.02em;
}
.copy-btn {
  position: absolute;
  top: 7px;
  right: 12px;
  border: 1px solid #d0d7de;
  background: #ffffff;
  color: #24292f;
  border-radius: 10px;
  padding: 5px 9px;
  font-size: 11.5px;
  font-weight: 700;
  cursor: pointer;
  box-shadow: 0 1px 2px rgba(31, 35, 40, 0.04);
}
.copy-btn:hover { background: #f3f4f6; }
.copy-btn.copied {
  color: #14694f;
  border-color: #b8e0d3;
  background: #eefaf5;
}
.code-block pre {
  margin: 0;
  overflow: auto;
  padding: 6px 0 10px;
  background: transparent;
  overscroll-behavior: contain;
}
.code-block code {
  display: block;
  min-width: 100%;
  padding: 0;
  border: none;
  background: transparent;
  color: #24292f;
  border-radius: 0;
  font-family: var(--font-mono);
  font-size: 12.6px;
  line-height: 1.42;
  letter-spacing: -0.01em;
  tab-size: 2;
  -moz-tab-size: 2;
  font-feature-settings: "calt" 1;
}
.code-line {
  display: grid;
  grid-template-columns: 42px minmax(0, 1fr);
  align-items: stretch;
  min-height: 1.42em;
}
.code-line:hover {
  background: rgba(0, 92, 197, 0.035);
}
.line-no {
  user-select: none;
  text-align: right;
  color: #8c959f;
  padding: 0 8px 0 0;
  border-right: 1px solid #d8dee4;
  white-space: pre;
}
.line-content {
  position: relative;
  display: block;
  min-width: 0;
  white-space: pre;
  padding: 0 12px 0 calc(var(--indent-ch, 0) * 1ch + 12px);
}
.line-content::before {
  content: "";
  position: absolute;
  top: 0;
  bottom: 0;
  left: 12px;
  width: calc(var(--indent-ch, 0) * 1ch);
  background-image: repeating-linear-gradient(
    to right,
    transparent 0,
    transparent calc(4ch - 1px),
    rgba(31, 35, 40, 0.14) calc(4ch - 1px),
    rgba(31, 35, 40, 0.14) 4ch
  );
  pointer-events: none;
}
.line-inline-note {
  margin-left: 0.65rem;
  color: #89AA7B;
  font-family: var(--font-note-mono);
  font-style: normal;
  white-space: pre-wrap;
}
.line-content:empty::after {
  content: " ";
}
.tok-keyword { color: #cf222e; }
.tok-string { color: #0a3069; }
.tok-comment { color: #6e7781; }
.tok-number { color: #0550ae; }
.tok-function { color: #8250df; }
.tok-type { color: #953800; }
.tok-constant { color: #0550ae; }
.tok-decorator { color: #8250df; }
.tok-variable { color: #24292f; }
.tok-operator { color: #24292f; }
.source-pair {
  display: grid;
  grid-template-columns: minmax(560px, 1.02fr) minmax(700px, 1.08fr);
  gap: 20px;
  align-items: start;
  width: 100%;
}
.source-notes {
  min-width: 0;
}
.source-notes > :first-child {
  margin-top: 0;
}
.source-notes p,
.source-notes li,
.source-notes blockquote,
.source-notes table {
  max-width: none;
}
.source-rail {
  position: sticky;
  top: 20px;
  display: grid;
  gap: 12px;
  align-self: start;
}
.source-code-card {
  padding: 10px;
  border-radius: 18px;
  border: 1px solid #d0d7de;
  background: #ffffff;
  box-shadow: 0 8px 16px rgba(31, 35, 40, 0.045);
}
.source-code-head {
  display: flex;
  justify-content: space-between;
  align-items: start;
  gap: 12px;
  margin-bottom: 10px;
}
.source-code-label {
  margin: 0 0 3px;
  color: #1f2328;
  font-size: 13px;
  font-weight: 800;
}
.source-code-meta {
  margin: 0;
  color: var(--muted);
  font-size: 11.5px;
}
.source-code-meta code {
  font-size: 11px;
}
.source-link {
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 6px 10px;
  border-radius: 999px;
  border: 1px solid #d0d7de;
  background: #ffffff;
  color: var(--accent-strong);
  font-size: 11.5px;
  font-weight: 700;
}
.source-link:hover {
  text-decoration: none;
  background: #f1f6fb;
}
.source-code-block {
  margin: 0;
  border-radius: 16px;
  box-shadow: none;
  border-color: #d0d7de;
}
.source-code-block::before {
  height: 36px;
}
.source-code-block .code-lang {
  top: 6px;
}
.source-code-block pre {
  padding: 4px 0 8px;
}
.source-code-block code {
  font-size: 12.2px;
  line-height: 1.36;
}
table {
  width: 100%;
  border-collapse: separate;
  border-spacing: 0;
  margin: 18px 0 24px;
  font-size: 14px;
  overflow: hidden;
  border: 1px solid var(--line);
  border-radius: 16px;
}
th,
td {
  border-bottom: 1px solid #e6edf8;
  padding: 12px 14px;
  text-align: left;
  vertical-align: top;
}
tr:last-child td { border-bottom: none; }
th {
  background: #f6f8fa;
  color: #24292f;
  font-weight: 700;
}
tbody tr:nth-child(even) { background: #fbfcfd; }
.footer {
  color: var(--muted);
  font-size: 13px;
  margin: 24px 4px 0;
  text-align: center;
}
.top-link {
  position: fixed;
  right: 20px;
  bottom: 20px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 11px 15px;
  border-radius: 999px;
  background: rgba(255,255,255,0.95);
  border: 1px solid #d0d7de;
  color: #24292f;
  box-shadow: var(--shadow-soft);
  opacity: 0;
  pointer-events: none;
  transform: translateY(8px);
  transition: opacity 0.2s ease, transform 0.2s ease;
}
.top-link.visible {
  opacity: 1;
  pointer-events: auto;
  transform: translateY(0);
}
.top-link:hover { text-decoration: none; background: #f6f8fa; }
.glossary-drawer {
  position: fixed;
  inset: 0;
  display: grid;
  justify-items: end;
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.22s ease;
  z-index: 60;
}
.glossary-drawer.open {
  opacity: 1;
  pointer-events: auto;
}
.drawer-backdrop {
  position: absolute;
  inset: 0;
  background: rgba(31, 35, 40, 0.32);
}
.drawer-panel {
  position: relative;
  width: min(420px, 100%);
  height: 100%;
  padding: 26px 24px 24px;
  background: #ffffff;
  border-left: 1px solid var(--line);
  box-shadow: -20px 0 36px rgba(31, 35, 40, 0.12);
  overflow: auto;
}
.drawer-close {
  position: absolute;
  top: 14px;
  right: 14px;
  width: 38px;
  height: 38px;
  border-radius: 999px;
  border: 1px solid var(--line);
  background: #ffffff;
  color: var(--text);
  font-size: 22px;
  line-height: 1;
  cursor: pointer;
}
.drawer-kicker {
  margin: 0 0 8px;
  color: var(--accent-strong);
  font-size: 12px;
  font-weight: 800;
  letter-spacing: 0.16em;
  text-transform: uppercase;
}
.drawer-panel h3 {
  margin: 0 0 8px;
  font-size: 28px;
}
.drawer-meta {
  margin-bottom: 12px;
}
.drawer-category-pill {
  display: inline-flex;
  align-items: center;
  padding: 5px 9px;
  border-radius: 999px;
  background: #f6f8fa;
  border: 1px solid #d8dee4;
  color: #57606a;
  font-size: 12px;
  font-weight: 800;
}
.drawer-brief {
  margin: 0 0 12px;
  color: var(--muted);
  font-size: 15px;
}
.drawer-definition {
  margin: 0;
  color: #223149;
}
.drawer-chip-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 14px;
}
.drawer-section {
  margin-top: 18px;
}
.drawer-section h4 {
  margin: 0 0 8px;
  color: var(--accent-strong);
  font-size: 12px;
  font-weight: 800;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}
.drawer-section p {
  margin: 0;
  color: #223149;
}
.drawer-note {
  margin-top: 16px;
  padding: 14px 16px;
  border-radius: 16px;
  background: #f6f8fa;
  border: 1px solid #d8dee4;
  color: var(--muted);
  font-size: 14px;
}
.selection-toolbar {
  position: absolute;
  z-index: 70;
  display: flex;
  gap: 8px;
  padding: 8px;
  border-radius: 14px;
  border: 1px solid var(--line);
  background: rgba(255,255,255,0.98);
  box-shadow: var(--shadow-soft);
}
.selection-toolbar[hidden] { display: none; }
.selection-toolbar button {
  border: 1px solid #d0d7de;
  background: #ffffff;
  color: #24292f;
  border-radius: 10px;
  padding: 7px 10px;
  font-size: 12px;
  font-weight: 700;
  cursor: pointer;
}
.selection-toolbar button:hover {
  background: #f6f8fa;
}
.toast {
  position: fixed;
  left: 50%;
  bottom: 26px;
  transform: translateX(-50%) translateY(16px);
  padding: 10px 14px;
  border-radius: 999px;
  background: rgba(21, 33, 51, 0.94);
  color: #ffffff;
  font-size: 12px;
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.2s ease, transform 0.2s ease;
  z-index: 80;
}
.toast.visible {
  opacity: 1;
  transform: translateX(-50%) translateY(0);
}
.code-block pre::-webkit-scrollbar,
.sidebar::-webkit-scrollbar,
.drawer-panel::-webkit-scrollbar {
  width: 10px;
  height: 10px;
}
.code-block pre::-webkit-scrollbar-thumb,
.sidebar::-webkit-scrollbar-thumb,
.drawer-panel::-webkit-scrollbar-thumb {
  background: #cfd9ea;
  border-radius: 999px;
  border: 2px solid transparent;
  background-clip: padding-box;
}
.code-block pre::-webkit-scrollbar-track,
.sidebar::-webkit-scrollbar-track,
.drawer-panel::-webkit-scrollbar-track {
  background: transparent;
}
@media (max-width: 1680px) {
  .hero { grid-template-columns: 1fr; }
  .stats,
  .insight-grid,
  .path-strip,
  .glossary-overview,
  .glossary-grid,
  .framework-grid,
  .drill-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .source-pair { grid-template-columns: 1fr; }
  .source-rail {
    position: relative;
    top: 0;
  }
}
@media (max-width: 1100px) {
  .layout { grid-template-columns: 1fr; }
  .sidebar {
    position: relative;
    top: 0;
    max-height: none;
  }
}
@media (max-width: 780px) {
  .shell { padding: 16px; }
  .hero,
  .main,
  .sidebar { padding: 20px; }
  .hero { border-radius: 24px; }
  .stats,
  .insight-grid,
  .path-strip,
  .glossary-overview,
  .glossary-grid,
  .framework-grid,
  .drill-grid { grid-template-columns: 1fr; }
  .main { padding: 22px 20px; }
  .main h2 { font-size: 26px; }
  .main h3 { font-size: 20px; }
  .drawer-panel {
    width: 100%;
    border-left: none;
    border-top: 1px solid var(--line);
    height: min(82vh, 100%);
    margin-top: auto;
    border-radius: 22px 22px 0 0;
  }
}
@media print {
  body { background: #ffffff; }
  .shell {
    max-width: none;
    padding: 0;
  }
  .hero,
  .main {
    box-shadow: none;
    border: 1px solid #cfd8e3;
  }
  .layout { display: block; }
  .sidebar,
  .copy-btn,
  .top-link,
  .selection-toolbar,
  .glossary-drawer,
  .hero-actions,
  .faq-toolbar,
  .faq-filter-row,
  .sidebar-actions,
  .toast { display: none !important; }
  .report-panel,
  .faq-item,
  .code-block,
  .source-code-card,
  table,
  blockquote {
    break-inside: avoid;
    page-break-inside: avoid;
  }
  .source-pair { display: block; }
  .source-rail {
    position: relative;
    top: 0;
    margin-top: 14px;
  }
  .source-link { display: none !important; }
  .faq-item:not([open]) > :not(summary) {
    display: block !important;
  }
  a,
  .main p,
  .main li,
  .main strong,
  .main code,
  .main blockquote { color: #111111 !important; }
  .main code,
  .term-inline {
    border-color: #c5cfdb;
    background: #f5f7fa;
  }
}
"""


SCRIPT = """
(function () {
  const glossaryData = JSON.parse(document.getElementById('glossary-data').textContent);
  const glossarySearch = document.getElementById('glossarySearch');
  const glossaryGrid = document.getElementById('glossaryGrid');
  const glossaryFilters = document.getElementById('glossaryFilters');
  const faqSearch = document.getElementById('faqSearch');
  const faqFilters = document.getElementById('faqFilters');
  const faqList = document.getElementById('faqList');
  const faqExpandAll = document.getElementById('faqExpandAll');
  const faqCollapseAll = document.getElementById('faqCollapseAll');
  const toast = document.getElementById('pageToast');
  const selectionToolbar = document.getElementById('selectionToolbar');
  const drawer = document.getElementById('glossaryDrawer');
  const drawerCategory = document.getElementById('drawerCategory');
  const drawerTitle = document.getElementById('drawerTitle');
  const drawerBrief = document.getElementById('drawerBrief');
  const drawerDefinition = document.getElementById('drawerDefinition');
  const drawerScene = document.getElementById('drawerScene');
  const drawerMiniclaw = document.getElementById('drawerMiniclaw');
  const drawerChips = document.getElementById('drawerChips');
  const drawerNote = document.getElementById('drawerNote');
  const topLink = document.getElementById('topLink');
  let currentSelectionText = '';
  let activeGlossaryCategory = 'all';
  let activeFaqDifficulty = 'all';
  let toastTimer = null;
  const aliasLookup = Object.create(null);

  function normalizeTerm(value) {
    return (value || '')
      .toLowerCase()
      .replace(/[–—]/g, '-')
      .replace(/\\s+/g, ' ')
      .trim();
  }

  glossaryData.forEach((item) => {
    [item.term].concat(item.aliases || []).forEach((alias) => {
      aliasLookup[normalizeTerm(alias)] = item;
    });
  });

  function findGlossaryEntry(term) {
    const normalized = normalizeTerm(term);
    if (aliasLookup[normalized]) return aliasLookup[normalized];
    return glossaryData.find((item) => {
      if (normalizeTerm(item.term).includes(normalized) || normalized.includes(normalizeTerm(item.term))) {
        return true;
      }
      return (item.aliases || []).some((alias) => {
        const aliasNorm = normalizeTerm(alias);
        return aliasNorm.includes(normalized) || normalized.includes(aliasNorm);
      });
    }) || null;
  }

  function showToast(message) {
    toast.textContent = message;
    toast.classList.add('visible');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      toast.classList.remove('visible');
    }, 1600);
  }

  function escapeHtml(value) {
    return value
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;');
  }

  function highlightPythonCode(text) {
    let source = escapeHtml(text);
    const placeholders = [];

    function preserve(regex, className) {
      source = source.replace(regex, (match) => {
        const key = `__CODETOKEN${placeholders.length}__`;
        placeholders.push(`<span class="${className}">${match}</span>`);
        return key;
      });
    }

    preserve(/(\"\"\"[\\s\\S]*?\"\"\"|'''[\\s\\S]*?'''|"(?:\\\\.|[^"\\\\])*"|'(?:\\\\.|[^'\\\\])*')/g, 'tok-string');
    preserve(/#.*/g, 'tok-comment');

    source = source.replace(/\\b(def|class)\\s+([A-Za-z_][A-Za-z0-9_]*)/g, (_match, keyword, name) => {
      return `<span class="tok-keyword">${keyword}</span> <span class="tok-function">${name}</span>`;
    });
    source = source.replace(/\\b(async|await|return|if|else|elif|for|while|try|except|finally|raise|import|from|as|with|in|is|not|and|or|pass|continue|break|yield|lambda|global|nonlocal|assert|del)\\b/g, '<span class="tok-keyword">$1</span>');
    source = source.replace(/\\b(True|False|None)\\b/g, '<span class="tok-constant">$1</span>');
    source = source.replace(/\\b(self)\\b/g, '<span class="tok-variable">$1</span>');
    source = source.replace(/\\b([A-Z][A-Za-z0-9_]+)(?=\\s*[(:])/g, '<span class="tok-type">$1</span>');
    source = source.replace(/(@[A-Za-z_][A-Za-z0-9_\\.]*)/g, '<span class="tok-decorator">$1</span>');
    source = source.replace(/\\b(\\d+(?:\\.\\d+)?)\\b/g, '<span class="tok-number">$1</span>');

    return source.replace(/__CODETOKEN(\\d+)__/g, (_match, index) => placeholders[Number(index)]);
  }

  function renderCodeLines(rawText, lang, lineNotes) {
    const normalizedText = rawText.replace(/\u00a0/g, ' ');
    const lines = normalizedText.split(String.fromCharCode(10));
    if (lines.length > 1 && lines[lines.length - 1] === '') {
      lines.pop();
    }
    return lines.map((originalLine, index) => {
      const expandedLine = originalLine.replace(/\t/g, '    ');
      const indentMatch = expandedLine.match(/^\\s*/);
      const indentChars = indentMatch ? indentMatch[0].length : 0;
      const visiblePart = expandedLine.slice(indentChars);
      const rendered = lang === 'python'
        ? highlightPythonCode(visiblePart)
        : escapeHtml(visiblePart || ' ');
      const note = Array.isArray(lineNotes) ? (lineNotes[index] || '') : '';
      const noteHtml = note
        ? `${rendered && rendered !== '&nbsp;' ? '  ' : ''}<span class="line-inline-note"># ${escapeHtml(note)}</span>`
        : '';
      return `<span class="code-line"><span class="line-no">${index + 1}</span><span class="line-content" style="--indent-ch:${indentChars};">${rendered || '&nbsp;'}${noteHtml}</span></span>`;
    }).join('');
  }

  function highlightCodeBlocks() {
    document.querySelectorAll('.code-block').forEach((block) => {
      const code = block.querySelector('pre code');
      if (!code || code.dataset.highlighted === 'true') return;
      const langNode = block.querySelector('.code-lang');
      const lang = langNode ? langNode.textContent.trim().toLowerCase() : '';
      const text = code.textContent.replace(/\u00a0/g, ' ');
      let lineNotes = null;
      if (code.dataset.lineNotes) {
        try {
          lineNotes = JSON.parse(code.dataset.lineNotes);
        } catch (error) {
          lineNotes = null;
        }
      }
      code.dataset.rawText = text;
      code.innerHTML = renderCodeLines(text, lang, lineNotes);
      code.dataset.highlighted = 'true';
    });
  }

  function renderChips(chips) {
    drawerChips.innerHTML = '';
    chips.forEach((text) => {
      const chip = document.createElement('span');
      chip.className = 'drawer-chip';
      chip.textContent = text;
      drawerChips.appendChild(chip);
    });
  }

  function openGlossary(term) {
    const entry = findGlossaryEntry(term);
    if (entry) {
      drawerCategory.textContent = entry.category_label || 'Glossary';
      drawerTitle.textContent = entry.term;
      drawerBrief.textContent = entry.brief;
      drawerDefinition.textContent = entry.definition;
      drawerScene.textContent = entry.scene || '这个词主要用于帮助理解当前问题在财报问答中的含义。';
      drawerMiniclaw.textContent = entry.miniclaw || '这个词更适合作为 Miniclaw 的上下文、记忆或工具层辅助概念。';
      renderChips(['相关术语'].concat(entry.related || []));
      drawerNote.textContent = '提示：如果你正在准备面试，可以先用一句话讲清它，再用“在财报问答里怎么理解”和“在 Miniclaw 中对应哪里”两段把它讲深。';
    } else {
      drawerCategory.textContent = '未收录';
      drawerTitle.textContent = term;
      drawerBrief.textContent = '内置 Glossary 暂未收录该词';
      drawerDefinition.textContent = '页面内没有为这个词准备专门词条。你可以先结合所在段落把它理解成一个局部概念，再使用“页内搜索”或“外部搜索”继续确认它在当前上下文中的具体含义。';
      drawerScene.textContent = '如果这个词出现在财报问答里，建议先判断它是财务指标、披露文件、检索概念，还是 Agent 系统内部机制。';
      drawerMiniclaw.textContent = '如果它和上下文、记忆、工具或证据有关，可以继续沿着 ContextBuilder、Session、Memory、tool result 这条主线理解。';
      renderChips(['未收录', '可继续外部搜索']);
      drawerNote.textContent = '提示：没有词条并不代表这个词不重要，只是当前 Glossary 没有把它收录成固定概念。';
    }
    drawer.classList.add('open');
    drawer.setAttribute('aria-hidden', 'false');
  }

  function closeGlossary() {
    drawer.classList.remove('open');
    drawer.setAttribute('aria-hidden', 'true');
  }

  drawer.addEventListener('click', (event) => {
    if (event.target.matches('[data-close-drawer="true"]')) {
      closeGlossary();
    }
  });
  document.getElementById('drawerClose').addEventListener('click', closeGlossary);
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape') {
      closeGlossary();
      hideSelectionToolbar();
    }
  });

  highlightCodeBlocks();

  function applyFaqFilters() {
    if (!faqList) return;
    const query = normalizeTerm(faqSearch ? faqSearch.value : '');
    let visibleCount = 0;
    Array.from(faqList.querySelectorAll('.faq-item')).forEach((item) => {
      const difficulty = item.getAttribute('data-difficulty') || 'core';
      const haystack = item.getAttribute('data-search') || '';
      const matchesDifficulty = activeFaqDifficulty === 'all' || difficulty === activeFaqDifficulty;
      const matchesQuery = !query || haystack.includes(query);
      const matched = matchesDifficulty && matchesQuery;
      item.hidden = !matched;
      if (matched) visibleCount += 1;
    });
    if ((query || activeFaqDifficulty !== 'all') && visibleCount === 0) {
      showToast('当前 FAQ 筛选条件下没有匹配问题');
    }
  }

  if (faqSearch) {
    faqSearch.addEventListener('input', applyFaqFilters);
  }

  if (faqFilters) {
    faqFilters.addEventListener('click', (event) => {
      const button = event.target.closest('.faq-filter');
      if (!button) return;
      activeFaqDifficulty = button.getAttribute('data-difficulty') || 'all';
      Array.from(faqFilters.querySelectorAll('.faq-filter')).forEach((item) => {
        item.classList.toggle('active', item === button);
      });
      applyFaqFilters();
    });
  }

  if (faqExpandAll) {
    faqExpandAll.addEventListener('click', () => {
      document.querySelectorAll('#faqList .faq-item:not([hidden])').forEach((item) => {
        item.open = true;
      });
    });
  }

  if (faqCollapseAll) {
    faqCollapseAll.addEventListener('click', () => {
      document.querySelectorAll('#faqList .faq-item').forEach((item) => {
        item.open = false;
      });
    });
  }

  document.querySelectorAll('.code-block').forEach((block) => {
    if (block.querySelector('.copy-btn')) return;
    const btn = document.createElement('button');
    btn.className = 'copy-btn';
    btn.type = 'button';
    btn.textContent = '复制代码';
    btn.addEventListener('click', async () => {
      const code = block.querySelector('pre code');
      const text = (code ? (code.dataset.rawText || code.innerText) : block.innerText).replace(/\u00a0/g, ' ');
      try {
        await navigator.clipboard.writeText(text);
        btn.textContent = '已复制';
        btn.classList.add('copied');
        setTimeout(() => {
          btn.textContent = '复制代码';
          btn.classList.remove('copied');
        }, 1600);
      } catch (error) {
        btn.textContent = '复制失败';
        setTimeout(() => {
          btn.textContent = '复制代码';
        }, 1600);
      }
    });
    block.appendChild(btn);
  });

  const tocContainer = document.getElementById('toc');
  const seenTocIds = new Set();
  const tocTargets = [];
  document.querySelectorAll('.main h2, .main h3').forEach((heading) => {
    const parentSection = heading.parentElement && heading.parentElement.matches('section[id]')
      ? heading.parentElement
      : null;
    const targetId = heading.id || (parentSection ? parentSection.id : '');
    if (!targetId || seenTocIds.has(targetId)) return;
    seenTocIds.add(targetId);
    tocTargets.push({
      id: targetId,
      label: heading.textContent.trim(),
      level: heading.tagName === 'H2' ? 'l1' : 'l2',
      element: heading.id ? heading : parentSection,
    });
  });
  const tocLinks = tocTargets.map((target) => {
    const link = document.createElement('a');
    link.className = 'toc-item ' + target.level;
    link.href = '#' + target.id;
    link.textContent = target.label;
    tocContainer.appendChild(link);
    return link;
  });

  function activateToc(id) {
    tocLinks.forEach((link) => {
      link.classList.toggle('active', link.getAttribute('href') === '#' + id);
    });
  }

  if ('IntersectionObserver' in window) {
    const observer = new IntersectionObserver((entries) => {
      const visible = entries.filter((entry) => entry.isIntersecting);
      if (!visible.length) return;
      visible.sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
      activateToc(visible[0].target.id);
    }, {
      rootMargin: '-16% 0px -70% 0px',
      threshold: 0.01,
    });
    tocTargets.forEach((target) => observer.observe(target.element));
  } else {
    function syncTocOnScroll() {
      let current = tocTargets[0];
      const fromTop = window.scrollY + 120;
      tocTargets.forEach((target) => {
        if (target.element.offsetTop <= fromTop) current = target;
      });
      if (current) activateToc(current.id);
    }
    document.addEventListener('scroll', syncTocOnScroll, { passive: true });
    syncTocOnScroll();
  }

  function toggleTopLink() {
    topLink.classList.toggle('visible', window.scrollY > 520);
  }
  document.addEventListener('scroll', toggleTopLink, { passive: true });
  toggleTopLink();

  function applyGlossaryFilters() {
    const query = normalizeTerm(glossarySearch ? glossarySearch.value : '');
    let visibleCount = 0;
    Array.from(glossaryGrid.querySelectorAll('.glossary-card')).forEach((card) => {
      const term = card.getAttribute('data-term');
      const category = card.getAttribute('data-category');
      const entry = findGlossaryEntry(term);
      const haystack = [
        entry.term,
        entry.brief,
        entry.definition,
        entry.scene || '',
        entry.miniclaw || '',
        entry.category_label || '',
      ].concat(entry.aliases || []).join(' ').toLowerCase();
      const categoryMatched = activeGlossaryCategory === 'all' || category === activeGlossaryCategory;
      const queryMatched = !query || haystack.includes(query);
      const matched = categoryMatched && queryMatched;
      card.hidden = !matched;
      if (matched) visibleCount += 1;
    });
    if ((query || activeGlossaryCategory !== 'all') && visibleCount === 0) {
      showToast('当前筛选条件下没有匹配术语');
    }
  }

  if (glossarySearch) {
    glossarySearch.addEventListener('input', applyGlossaryFilters);
  }

  if (glossaryFilters) {
    glossaryFilters.addEventListener('click', (event) => {
      const button = event.target.closest('.glossary-filter');
      if (!button) return;
      activeGlossaryCategory = button.getAttribute('data-category') || 'all';
      Array.from(glossaryFilters.querySelectorAll('.glossary-filter')).forEach((item) => {
        item.classList.toggle('active', item === button);
      });
      applyGlossaryFilters();
    });
  }

  function scrollToGlossaryCard(term) {
    const card = glossaryGrid.querySelector('[data-term="' + CSS.escape(term) + '"]');
    if (!card) return;
    card.scrollIntoView({ behavior: 'smooth', block: 'center' });
    card.classList.add('flash');
    setTimeout(() => {
      card.classList.remove('flash');
    }, 1200);
  }

  glossaryGrid.addEventListener('click', (event) => {
    const card = event.target.closest('.glossary-card');
    if (!card) return;
    openGlossary(card.getAttribute('data-term'));
  });

  function escapeRegExp(value) {
    return value.replace(/[.*+?^${}()|[\\]\\\\]/g, '\\\\$&');
  }

  const aliasList = [];
  glossaryData.forEach((item) => {
    [item.term].concat(item.aliases || []).forEach((alias) => {
      if (!aliasList.includes(alias)) aliasList.push(alias);
    });
  });
  aliasList.sort((a, b) => b.length - a.length);
  const asciiAliases = aliasList.filter((alias) => /^[\\x00-\\x7F]+$/.test(alias));
  const nonAsciiAliases = aliasList.filter((alias) => !/^[\\x00-\\x7F]+$/.test(alias));
  const patternParts = [];
  if (asciiAliases.length) {
    patternParts.push('\\\\b(?:' + asciiAliases.map(escapeRegExp).join('|') + ')\\\\b');
  }
  if (nonAsciiAliases.length) {
    patternParts.push('(?:' + nonAsciiAliases.map(escapeRegExp).join('|') + ')');
  }
  const aliasPattern = patternParts.length ? new RegExp(patternParts.join('|'), 'gi') : null;

  function shouldSkipTextNode(node) {
    const parent = node.parentElement;
    if (!parent || !node.nodeValue || !node.nodeValue.trim()) return true;
  return !!parent.closest('script, style, code, pre, a, button, input, textarea, summary, h1, h2, h3, h4, h5, h6, .sidebar, .hero, .glossary-card, .glossary-drawer, .selection-toolbar, .code-block');
  }

  function autoLinkGlossaryTerms(root) {
    if (!aliasPattern) return;
    const linkedTermsByBlock = new WeakMap();

    function getBlockContainer(node) {
      if (!node || !node.parentElement) return null;
      return node.parentElement.closest('p, li, blockquote, td, th, summary, .lead, .section-note');
    }

    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
      acceptNode(node) {
        if (shouldSkipTextNode(node)) return NodeFilter.FILTER_REJECT;
        aliasPattern.lastIndex = 0;
        return aliasPattern.test(node.nodeValue) ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT;
      },
    });

    const nodes = [];
    while (walker.nextNode()) {
      nodes.push(walker.currentNode);
    }

    nodes.forEach((node) => {
      const text = node.nodeValue;
      const block = getBlockContainer(node);
      let linkedTerms = block ? linkedTermsByBlock.get(block) : null;
      if (!linkedTerms) {
        linkedTerms = new Set();
        if (block) linkedTermsByBlock.set(block, linkedTerms);
      }
      aliasPattern.lastIndex = 0;
      const fragment = document.createDocumentFragment();
      let lastIndex = 0;
      let matched = false;
      text.replace(aliasPattern, (match, offset) => {
        const normalizedMatch = normalizeTerm(match);
        fragment.appendChild(document.createTextNode(text.slice(lastIndex, offset)));
        if (linkedTerms.has(normalizedMatch)) {
          fragment.appendChild(document.createTextNode(match));
        } else {
          matched = true;
          linkedTerms.add(normalizedMatch);
          const button = document.createElement('button');
          button.type = 'button';
          button.className = 'term-inline';
          const entry = findGlossaryEntry(match);
          button.setAttribute('data-term', entry ? entry.term : match);
          button.setAttribute('aria-label', `解释术语 ${match}`);
          button.textContent = match;
          fragment.appendChild(button);
        }
        lastIndex = offset + match.length;
        return match;
      });
      if (!matched) return;
      fragment.appendChild(document.createTextNode(text.slice(lastIndex)));
      node.parentNode.replaceChild(fragment, node);
    });
  }

  autoLinkGlossaryTerms(document.querySelector('.main'));
  applyGlossaryFilters();
  applyFaqFilters();

  document.querySelector('.main').addEventListener('click', (event) => {
    const termTrigger = event.target.closest('.term-inline');
    if (!termTrigger) return;
    openGlossary(termTrigger.getAttribute('data-term'));
  });

  function clearSelection() {
    const selection = window.getSelection();
    if (selection) selection.removeAllRanges();
  }

  function hideSelectionToolbar() {
    selectionToolbar.hidden = true;
    currentSelectionText = '';
  }

  function isCodeRange(range) {
    const node = range.commonAncestorContainer.nodeType === 1
      ? range.commonAncestorContainer
      : range.commonAncestorContainer.parentElement;
    return !!(node && node.closest('pre, code, .code-block'));
  }

  function positionSelectionToolbar() {
    const selection = window.getSelection();
    if (!selection || selection.rangeCount === 0 || selection.isCollapsed) {
      hideSelectionToolbar();
      return;
    }
    const text = selection.toString().replace(/\\s+/g, ' ').trim();
    if (!text || text.length > 120) {
      hideSelectionToolbar();
      return;
    }
    const range = selection.getRangeAt(0);
    if (isCodeRange(range)) {
      hideSelectionToolbar();
      return;
    }
    const rect = range.getBoundingClientRect();
    if (!rect.width && !rect.height) {
      hideSelectionToolbar();
      return;
    }
    currentSelectionText = text;
    selectionToolbar.hidden = false;
    let top = window.scrollY + rect.top - selectionToolbar.offsetHeight - 12;
    if (top < window.scrollY + 8) {
      top = window.scrollY + rect.bottom + 12;
    }
    let left = window.scrollX + rect.left + rect.width / 2 - selectionToolbar.offsetWidth / 2;
    left = Math.max(12, Math.min(left, window.scrollX + window.innerWidth - selectionToolbar.offsetWidth - 12));
    selectionToolbar.style.top = top + 'px';
    selectionToolbar.style.left = left + 'px';
  }

  document.addEventListener('selectionchange', () => {
    requestAnimationFrame(positionSelectionToolbar);
  });
  document.addEventListener('scroll', () => {
    if (!selectionToolbar.hidden) requestAnimationFrame(positionSelectionToolbar);
  }, { passive: true });
  document.addEventListener('click', (event) => {
    if (!selectionToolbar.hidden && !selectionToolbar.contains(event.target)) {
      const selection = window.getSelection();
      if (!selection || selection.isCollapsed) hideSelectionToolbar();
    }
  });

  selectionToolbar.addEventListener('click', (event) => {
    const button = event.target.closest('button[data-action]');
    if (!button || !currentSelectionText) return;
    const action = button.getAttribute('data-action');
    if (action === 'explain') {
      openGlossary(currentSelectionText);
      hideSelectionToolbar();
      return;
    }
    if (action === 'find') {
      const entry = findGlossaryEntry(currentSelectionText);
      if (entry) {
        document.getElementById('glossary').scrollIntoView({ behavior: 'smooth', block: 'start' });
        scrollToGlossaryCard(entry.term);
        openGlossary(entry.term);
      } else if (typeof window.find === 'function' && window.find(currentSelectionText)) {
        showToast('已尝试在页面中定位该短语');
      } else {
        document.getElementById('glossary').scrollIntoView({ behavior: 'smooth', block: 'start' });
        if (glossarySearch) {
          glossarySearch.value = currentSelectionText;
          glossarySearch.dispatchEvent(new Event('input'));
        }
        showToast('已跳到术语表，可继续手动筛选');
      }
      hideSelectionToolbar();
      return;
    }
    if (action === 'web') {
      const query = encodeURIComponent(currentSelectionText);
      window.open('https://www.google.com/search?q=' + query, '_blank', 'noopener');
      hideSelectionToolbar();
      clearSelection();
    }
  });
})();
"""


def extract_main_html(source_html: str) -> str:
    match = re.search(r"<main class=\"main\">(.*?)</main>", source_html, re.S)
    if not match:
        raise RuntimeError("Could not find main content in source HTML")
    return match.group(1).strip()


def insert_new_sections(main_html: str, sections_html: str) -> str:
    match = re.search(r"(<h1 id=\"[^\"]+\">.*?</h1>)", main_html, re.S)
    if not match:
        raise RuntimeError("Could not find top-level h1 in source main content")
    return main_html.replace(match.group(1), match.group(1) + "\n\n" + sections_html, 1)


OBJECT_LABELS = {
    "ContextBuilder": "上下文组装器",
    "SessionManager": "会话管理器",
    "ToolRegistry": "工具注册表",
    "SubagentManager": "子代理管理器",
    "MemoryConsolidator": "记忆压缩器",
    "AsyncExitStack": "异步资源管理器",
    "MemoryStore": "记忆存储器",
    "SkillsLoader": "技能加载器",
    "OutboundMessage": "输出消息对象",
    "ReadFileTool": "读文件工具",
    "WriteFileTool": "写文件工具",
    "EditFileTool": "编辑文件工具",
    "ListDirTool": "列目录工具",
}


def explain_python_line(line: str) -> str:
    stripped = line.strip()
    if not stripped:
        return "空行，用来把前后逻辑分成两个更容易看的小块。"
    if stripped == "...":
        return "这里用省略号表示中间还有一些实现细节，当前节选先不展开。"
    if re.fullmatch(r"[\)\]\},]+", stripped):
        return "这一行把上面的函数调用、列表或字典结构收尾。"
    if stripped.startswith("async def "):
        name = re.match(r"async def\s+([A-Za-z_][A-Za-z0-9_]*)", stripped)
        return f"定义异步函数 `{name.group(1) if name else '这个函数'}`，说明里面可能会等待网络或文件等耗时操作。"
    if stripped.startswith("def "):
        name = re.match(r"def\s+([A-Za-z_][A-Za-z0-9_]*)", stripped)
        return f"定义函数 `{name.group(1) if name else '这个函数'}`，后面的缩进代码就是它要执行的步骤。"
    if stripped.startswith("class "):
        name = re.match(r"class\s+([A-Za-z_][A-Za-z0-9_]*)", stripped)
        return f"定义类 `{name.group(1) if name else '这个类'}`，用来把相关数据和方法组织在一起。"
    if stripped == "try:":
        return "先尝试执行下面这段可能出错的代码。"
    if stripped.startswith("except "):
        return "如果上面的 try 里报错，就会进入这里处理异常情况。"
    if stripped == "else:":
        return "如果前面的条件都不成立，就走这里。"
    if stripped.startswith("elif "):
        return "这是前一个 if 的补充条件，用来判断另一种情况。"
    if stripped.startswith("if "):
        return "这里先做条件判断，只有条件成立才会执行下面缩进的代码。"
    if stripped.startswith("for "):
        return "这里开始循环，依次处理后面提到的每一项。"
    if stripped.startswith("while "):
        return "这里开始循环，只要条件一直成立，就会重复执行下面的代码。"
    if stripped.startswith("async with "):
        return "这里进入一个异步的受控区域，常用来拿锁或管理资源，结束后会自动释放。"
    if stripped.startswith("with "):
        return "这里进入一个受控区域，常用来安全地打开文件或管理资源。"
    if stripped == "continue":
        return "跳过本轮循环剩下的代码，直接进入下一轮。"
    if stripped == "break":
        return "结束当前循环，不再继续往下迭代。"
    if stripped.startswith("return "):
        return "把这一行后面的结果返回给调用这个函数的地方。"
    if stripped == "return":
        return "这里直接结束函数，并把控制权交还给外层。"
    if stripped.startswith("await "):
        return "等待这个异步操作真正完成后，再继续执行下面的代码。"
    if stripped.startswith("logger.error"):
        return "把错误信息记到日志里，方便排查问题。"
    if re.match(r'self\.(\w+)\s*=\s*([A-Za-z_][A-Za-z0-9_]*)\(', stripped):
        attr, cls = re.match(r'self\.(\w+)\s*=\s*([A-Za-z_][A-Za-z0-9_]*)\(', stripped).groups()
        label = OBJECT_LABELS.get(cls, cls)
        return f"创建 `{label}` 对象，并保存到 `self.{attr}`，后面其他方法可以直接复用。"
    if " = await self.provider.chat_with_retry(" in stripped or stripped.startswith("response = await provider.chat_with_retry("):
        return "调用底层模型接口拿回复；如果失败，这个封装还会负责重试。"
    if " = await self.tools.execute(" in stripped:
        return "真正执行模型选中的工具，并把工具结果保存下来。"
    if " = await self._run_agent_loop(" in stripped:
        return "进入 Agent 主循环，让模型和工具来回协作，直到得到最终回答。"
    if stripped.startswith("self.tools.register("):
        return "把这个工具注册进工具表，后面模型才有机会调用它。"
    if stripped.startswith("self.tools.set_context("):
        return "把当前消息的路由信息传给工具，避免工具不知道消息来自哪个会话。"
    if stripped.startswith("session = self.sessions.get_or_create("):
        return "先按 channel 和 chat_id 找到当前会话；如果还没有，就顺手创建一个。"
    if stripped.startswith("history = session.get_history(") or stripped == "history = session.get_history()":
        return "读取这次真正需要回放的会话历史，而不是把所有历史都重新塞给模型。"
    if stripped.startswith("messages = self.context.build_messages("):
        return "开始组装这一轮真正要发给模型的消息列表。"
    if stripped.startswith("session.add_user_message("):
        return "把用户刚才这条输入写进会话日志里，方便后面继续接着聊。"
    if stripped.startswith("session.add_assistant_message("):
        return "把助手最后生成的回答写进会话日志里。"
    if stripped.startswith("await self.memory_consolidator"):
        return "必要时触发记忆压缩，把长会话沉淀成更短、更稳的长期信息。"
    if stripped.startswith("messages.extend("):
        return "把已有历史消息接到当前消息列表后面，保持上下文连续。"
    if stripped.startswith("messages.append("):
        return "把一条新消息追加到列表末尾，后面模型就能看到它。"
    if stripped.startswith("parts = []"):
        return "先准备一个空列表，后面把不同来源的内容逐步加进去。"
    if stripped.startswith("parts = ["):
        return "先创建一个列表，并把第一段最核心的内容先放进去。"
    if stripped.startswith("parts.append("):
        return "把当前这一段内容追加到列表中，稍后会统一拼成最终结果。"
    if stripped.startswith("parts.extend("):
        return "把一组内容整体接到列表后面，而不是只加一个元素。"
    if stripped.startswith("tool_defs = "):
        return "先取出所有工具定义，告诉模型现在有哪些动作可以选。"
    if stripped.startswith("runtime_ctx = "):
        return "先生成运行时元数据，比如时间、渠道和会话编号。"
    if stripped.startswith("user_content = "):
        return "把用户文字和附件整理成统一的输入内容。"
    if stripped.startswith("combined = "):
        return "把运行时信息和用户内容合并成最终给模型看的 user message。"
    if stripped.startswith("entries = self._read_all_messages()"):
        return "先把会话文件里所有历史消息完整读出来。"
    if stripped.startswith("entries = entries[self.last_consolidated"):
        return "跳过已经做过记忆压缩的旧消息，只保留增量部分。"
    if stripped.startswith("while entries and"):
        return "如果开头不是 user/system 消息，就不断往后裁，避免上下文从半截开始。"
    if stripped.startswith("with self.file.open("):
        return "以追加写入的方式打开会话文件，准备把新消息存盘。"
    if stripped.startswith("f.write("):
        return "把这一条结构化消息写入文件，每条占一行。"
    if stripped.startswith("memory_ctx = "):
        return "先从记忆存储里取出可注入的长期记忆内容。"
    if stripped.startswith("bootstrap = "):
        return "读取工作区里的引导文件，比如 AGENTS.md 或 TOOLS.md。"
    if stripped.startswith("always_skills, summaries = "):
        return "把需要常驻的技能和技能摘要拆出来，后面分别处理。"
    if stripped.startswith('return "\\n\\n".join'):
        return "把前面收集好的多段文本用空行拼起来，形成最终的系统提示词。"
    if stripped.startswith('return f"""'):
        return "开始返回一大段模板文本，里面会把运行环境信息一起写进去。"
    if stripped.startswith("now = "):
        return "取当前时间，后面会把它写进运行时元数据里。"
    if stripped.startswith("contents = []"):
        return "先准备一个列表，用来收集找到的引导文件内容。"
    if stripped.startswith("for name in "):
        return "依次遍历这些文件名，看看工作区里有没有对应文件。"
    if stripped.startswith("file_path = "):
        return "把当前文件名和工作区路径拼成完整路径。"
    if stripped.startswith("if file_path.exists()"):
        return "先确认这个文件真的存在，避免直接读取时报错。"
    if stripped.startswith("text = file_path.read_text"):
        return "把文件内容读成字符串，方便后面加入 prompt。"
    if stripped.startswith("if text:"):
        return "只有文件里真的有内容，才继续追加进去。"
    if stripped.startswith('contents.append('):
        return "把这个文件整理成带标题的文本块，放进列表里备用。"
    if stripped.startswith("messages = [{"):
        return "先放入一条 system message，用来告诉模型系统级规则和背景。"
    if stripped.startswith("if user_text.strip()"):
        return "如果用户真的输入了文字，就把这部分内容先收进去。"
    if stripped.startswith("parts.append({"):
        return "把当前这条输入组织成结构化片段，方便模型按类型理解。"
    if stripped.startswith("for attachment in "):
        return "依次处理所有附件，看看它们要不要一起发给模型。"
    if stripped.startswith('if attachment.mime_type.startswith("image/")'):
        return "如果附件是图片，就按图片输入的方式单独处理。"
    if stripped.startswith("data_url = "):
        return "把图片转成 data URL，这样模型接口就能直接读取。"
    if stripped.startswith("entry = {"):
        return "先创建一个字典，用来表示一条结构化消息或记录。"
    if re.match(r'["\']([A-Za-z_][A-Za-z0-9_]*)["\']\s*:', stripped):
        key = re.match(r'["\']([A-Za-z_][A-Za-z0-9_]*)["\']\s*:', stripped).group(1)
        return f"给这个字典里的 `{key}` 字段赋值。"
    if stripped.startswith("**kwargs"):
        return "把额外传进来的字段也一并合并到这个字典里。"
    if stripped.startswith("response = await provider.chat_with_retry("):
        return "调用模型做记忆压缩，并要求它通过工具调用来回写结果。"
    if stripped.startswith("chat_messages = "):
        return "先把这次记忆压缩要用到的消息准备好。"
    if stripped.startswith("if progress:"):
        return "只有外部真的传了进度回调，才继续往下发进度消息。"
    if stripped.startswith("hints = "):
        return "先把多个工具调用压成简短的人类可读提示。"
    if stripped.startswith("await progress("):
        return "把当前阶段和可读提示发出去，让用户知道系统正在做什么。"
    if stripped.endswith(",") and "=" in stripped and not stripped.startswith(("if ", "elif ", "for ", "while ")):
        key, value = stripped.rstrip(",").split("=", 1)
        return f"把参数 `{key.strip()}` 设成 `{value.strip()}`，继续传给上面的函数或对象。"
    if stripped.startswith((")", "]", "}")):
        return "这一行把上面的结构或函数调用结束掉。"
    if "=" in stripped:
        left, right = stripped.split("=", 1)
        return f"把右边计算出来的结果保存到 `{left.strip()}`，方便后面的代码继续使用。"
    return "这一行是在推进当前这段逻辑，让上面的数据继续流向下一步。"


def build_line_notes(text: str) -> list[str]:
    return [explain_python_line(line) for line in text.splitlines()]


def format_code_excerpt(text: str) -> str:
    rendered_lines = []
    for line in text.splitlines():
        leading = len(line) - len(line.lstrip(" "))
        rendered_lines.append("\u00a0" * leading + html.escape(line[leading:]))
    return "\n".join(rendered_lines)


def build_source_rail_html(spec: dict) -> str:
    cards = []
    for snippet in spec["snippets"]:
        notes_json = html.escape(json.dumps(build_line_notes(snippet["code"]), ensure_ascii=False), quote=True)
        cards.append(
            dedent(
                f"""
                <article class="source-code-card">
                  <div class="source-code-head">
                    <div>
                      <p class="source-code-label">{snippet["label"]}</p>
                      <p class="source-code-meta"><code>{snippet["file"]}</code> · {snippet["line_range"]}</p>
                    </div>
                    <a class="source-link" href="{snippet["url"]}" target="_blank" rel="noopener noreferrer">GitHub 对应位置</a>
                  </div>
                  <div class="code-block source-code-block">
                    <div class="code-lang">python</div>
                    <pre><code data-line-notes="{notes_json}">{format_code_excerpt(snippet["code"])}</code></pre>
                  </div>
                </article>
                """
            ).strip()
        )
    return f'<aside class="source-rail">{"".join(cards)}</aside>'


def enhance_source_reading_html(main_html: str) -> str:
    soup = BeautifulSoup(f"<main>{main_html}</main>", "html.parser")
    root = soup.main
    target_headings = [tag for tag in root.find_all(["h2", "h3"]) if tag.get("id") in SOURCE_SNIPPETS]

    for heading in target_headings:
        heading_id = heading.get("id")
        spec = SOURCE_SNIPPETS[heading_id]
        wrapper = soup.new_tag("section", attrs={"class": "source-pair", "data-source-id": heading_id})
        notes = soup.new_tag("div", attrs={"class": "source-notes"})
        rail = BeautifulSoup(build_source_rail_html(spec), "html.parser").aside

        heading.insert_before(wrapper)
        wrapper.append(notes)
        wrapper.append(rail)
        notes.append(heading.extract())

        cursor = wrapper.next_sibling
        while cursor is not None:
            stop = False
            if isinstance(cursor, Tag) and cursor.name in {"h2", "h3"}:
                if heading.name == "h3":
                    stop = True
                elif cursor.name == "h2":
                    stop = True
            if stop:
                break
            next_cursor = cursor.next_sibling
            notes.append(cursor.extract())
            cursor = next_cursor

    return root.decode_contents().strip()


FAQ_THEME_LABELS = {
    "architecture": "架构与主循环",
    "memory": "上下文与记忆",
    "retrieval": "财报检索与证据",
    "engineering": "工程化与性能",
    "reliability": "可靠性与治理",
}

FAQ_INTENT_BY_THEME = {
    "architecture": "面试官在看你能不能把 runtime 主执行流和边界分层讲清楚，而不是只会背模块名。",
    "memory": "面试官在看你是否真的理解状态分层、注入顺序，以及 memory 和 source of truth 的区别。",
    "retrieval": "面试官在看你能否把财报问答的证据链、检索、精排和引用治理讲成完整系统。",
    "engineering": "面试官在看你有没有延迟、稳定性、发布流程和长期运行约束的工程意识。",
    "reliability": "面试官在看你是否考虑过版本、污染、引用、过期信息和高风险答案治理。",
}

FAQ_DEFAULT_FOLLOW_UPS = {
    "architecture": ["主循环在哪一层真正收口？", "如果 provider 或 channel 变了，最小改动面在哪里？", "为什么这层不能和核心 agent 耦合？"],
    "memory": ["哪一层才是 source of truth？", "写错的 memory 怎么回滚或降级？", "什么时候宁可不注入 memory？"],
    "retrieval": ["召回和精排各解决什么问题？", "证据块应该怎样进上下文才不污染？", "如果新文档来了，旧结论怎么失效？"],
    "engineering": ["慢工具和慢模型怎么拆开看？", "哪些指标最值得长期打点？", "依赖异常时系统如何降级？"],
    "reliability": ["高风险答案怎么强制回到原文证据？", "如何阻断错误信息长期持久化？", "如何区分稳定事实和阶段性 observation？"],
}

FAQ_DIFFICULTY_LABELS = {
    "core": "高频基础",
    "advanced": "进阶追问",
    "deep": "深挖工程",
}


def strip_html_text(value: str) -> str:
    return BeautifulSoup(value, "html.parser").get_text(" ", strip=True)


def summarize_answer_html(answer_html: str) -> str:
    text = re.sub(r"\s+", " ", strip_html_text(answer_html)).strip()
    if not text:
        return "回答时优先按项目主执行流、上下文分层和证据来源三条线组织。"
    sentence = re.split(r"[。！？]", text, maxsplit=1)[0].strip()
    if len(sentence) > 84:
        sentence = sentence[:84].rstrip("，、；： ") + "…"
    return sentence


def infer_faq_theme(item: dict) -> str:
    text = f'{item["question"]} {" ".join(item.get("modules", []))}'.lower()
    if any(keyword in text for keyword in ["可靠", "幻觉", "污染", "source of truth", "版本", "citation", "引用", "过期"]):
        return "reliability"
    if any(keyword in text for keyword in ["benchmark", "财报", "rag", "检索", "召回", "rerank", "evidence", "citation"]):
        return "retrieval"
    if any(keyword in text for keyword in ["memory", "session", "上下文", "consolid", "记忆", "history.md", "memory.md"]):
        return "memory"
    if any(keyword in text for keyword in ["stream", "heartbeat", "cron", "scheduler", "延迟", "ci/cd", "上线", "gateway", "progress"]):
        return "engineering"
    return "architecture"


def infer_faq_difficulty(item: dict) -> str:
    question = item["question"]
    if any(keyword in question for keyword in ["分层", "注入机制", "向量数据库", "重要性评估", "CI/CD", "上线", "首个反馈", "完整链路", "chunk", "rerank"]):
        return "deep"
    if any(keyword in question for keyword in ["优化", "benchmark", "场景", "过长", "污染", "财报更新", "RAG", "召回"]):
        return "advanced"
    return "core"


def build_faq_follow_ups(item: dict, theme: str) -> list[str]:
    explicit = item.get("follow_ups")
    if explicit:
        return explicit
    return FAQ_DEFAULT_FOLLOW_UPS[theme]


def build_faq_html() -> str:
    items = []
    for index, item in enumerate(FAQ_ITEMS, start=1):
        theme = item.get("theme") or infer_faq_theme(item)
        difficulty = item.get("difficulty") or infer_faq_difficulty(item)
        quick_answer = item.get("quick_answer") or summarize_answer_html(item["answer"])
        intent = item.get("intent") or FAQ_INTENT_BY_THEME[theme]
        follow_ups = build_faq_follow_ups(item, theme)
        chips = "".join(f"<span>{module}</span>" for module in item["modules"])
        follow_up_items = "".join(f"<li>{text}</li>" for text in follow_ups)
        items.append(
            dedent(
                f"""
                <details class="faq-item" data-difficulty="{difficulty}" data-theme="{theme}" data-search="{html.escape((item['question'] + ' ' + ' '.join(item['modules']) + ' ' + quick_answer).lower(), quote=True)}">
                  <summary>
                    <span class="faq-index">Q{index}</span>
                    <span class="faq-summary-copy">
                      <span class="faq-question">{item["question"]}</span>
                      <span class="faq-summary-meta">
                        <span class="faq-pill faq-pill-{difficulty}">{FAQ_DIFFICULTY_LABELS[difficulty]}</span>
                        <span class="faq-pill faq-pill-theme">{FAQ_THEME_LABELS[theme]}</span>
                      </span>
                    </span>
                  </summary>
                  <div class="faq-body">
                    <div class="faq-chips">{chips}</div>
                    <p class="faq-label">30 秒快答</p>
                    <p class="faq-quick-answer">{quick_answer}</p>
                    <p class="faq-label">面试官想听什么</p>
                    <p class="faq-intent">{intent}</p>
                    <p class="faq-label">可能的追问</p>
                    <ul class="faq-followups">{follow_up_items}</ul>
                    <p class="faq-label">结合 Miniclaw 的回答</p>
                    {item["answer"]}
                    <p class="faq-label">面试表达建议</p>
                    {item["tip"]}
                  </div>
                </details>
                """
            ).strip()
        )
    return dedent(
        f"""
        <section class="report-panel faq-panel" id="high-frequency-interview-questions">
          <p class="eyebrow">Interview FAQ</p>
          <h2>高频面试问题（结合项目回答）</h2>
          <p class="lead">每个问题都直接贴住 Miniclaw 的文件边界、主执行流与工程取舍来回答。现在除了展开式回答，还额外给了 30 秒快答、面试官关注点和可能的追问，适合临近面试快速刷题。</p>
          <div class="faq-toolbar">
            <label class="search-field faq-search-field" for="faqSearch">
              <span>FAQ 检索</span>
              <input id="faqSearch" type="search" placeholder="输入关键词，例如 memory / 财报 / MCP / RAG / 首 token" />
            </label>
            <div class="faq-actions">
              <button class="faq-action-btn" id="faqExpandAll" type="button">全部展开</button>
              <button class="faq-action-btn" id="faqCollapseAll" type="button">全部收起</button>
            </div>
          </div>
          <div class="faq-filter-row" id="faqFilters">
            <button class="faq-filter active" type="button" data-difficulty="all">全部</button>
            <button class="faq-filter" type="button" data-difficulty="core">高频基础</button>
            <button class="faq-filter" type="button" data-difficulty="advanced">进阶追问</button>
            <button class="faq-filter" type="button" data-difficulty="deep">深挖工程</button>
          </div>
          <div class="faq-list" id="faqList">
            {"".join(items)}
          </div>
        </section>
        """
    ).strip()


def build_glossary_cards_html() -> str:
    return "".join(
        dedent(
            f"""
            <button class="glossary-card" type="button" data-term="{item["term"]}" data-category="{item["category"]}">
              <span class="glossary-card-head">
                <span class="glossary-category">{item["category_label"]}</span>
                <span class="glossary-term">{item["term"]}</span>
              </span>
              <span class="glossary-brief">{item["brief"]}</span>
              <span class="glossary-scene">{item["scene"]}</span>
              <span class="glossary-card-foot">点击查看完整解释与关联术语</span>
            </button>
            """
        ).strip()
        for item in GLOSSARY
    )


def build_glossary_filters_html() -> str:
    filters = ['<button class="glossary-filter active" type="button" data-category="all">全部</button>']
    for category_id, label in GLOSSARY_CATEGORY_LABELS.items():
        filters.append(
            f'<button class="glossary-filter" type="button" data-category="{category_id}">{label}</button>'
        )
    return "".join(filters)


def build_glossary_overview_html() -> str:
    descriptions = {
        "agent-runtime": "主循环、工具、Provider、MCP 与调度结构。",
        "context-memory": "上下文窗口、Session、Memory 与压缩策略。",
        "finance-qa": "财报阅读、指标解释、检索与引用方式。",
        "reliability-eval": "低幻觉、可解释性、评测与防污染机制。",
    }
    counts = {category_id: 0 for category_id in GLOSSARY_CATEGORY_LABELS}
    for item in GLOSSARY:
        counts[item["category"]] = counts.get(item["category"], 0) + 1
    return "".join(
        dedent(
            f"""
            <article class="glossary-overview-card" data-category="{category_id}">
              <span class="glossary-overview-kicker">{label}</span>
              <strong>{counts.get(category_id, 0)} 个术语</strong>
              <p>{descriptions[category_id]}</p>
            </article>
            """
        ).strip()
        for category_id, label in GLOSSARY_CATEGORY_LABELS.items()
    )


def build_eval_scenarios_html() -> str:
    return dedent(
        """
        <section class="report-panel" id="scenario-and-benchmark">
          <p class="eyebrow">Use Cases & Evaluation</p>
          <h2>使用场景、Benchmark 与 Memory 分层视角</h2>
          <p class="lead">这份页面现在把 Miniclaw 的主场景明确收敛到“公司财报问答助手”。因此这里不再泛泛谈多行业，而是直接回答：用什么财报数据测、适合哪些财报分析子任务、memory 怎么分层，以及生成长答案时该优先引用哪一层。</p>
          <h3>适用场景</h3>
          <div class="insight-grid">
            <article class="insight-card">
              <h3>单家公司财报问答</h3>
              <p>适合反复追问同一家公司最近一季或最近一年的收入、毛利率、现金流、指引和管理层口径。Miniclaw 的 session 与 memory 分层可以减少重复说明公司主体、季度和表格位置。</p>
            </article>
            <article class="insight-card">
              <h3>跨季度对比分析</h3>
              <p>适合比较连续几个季度的收入、利润率、FCF、CapEx 和业务 segment 变化。这里最需要的是 recent session 和记忆层协作，避免每次追问都重新解释比较基准。</p>
            </article>
            <article class="insight-card">
              <h3>电话会与指引解读</h3>
              <p>适合把财报电话会、8-K、管理层指引和正式报表放在一条链路里解释“数字为什么变”“管理层怎么预期后续季度”。这类任务最依赖 grounded answer 和证据回指。</p>
            </article>
          </div>
          <h3>Benchmark 数据与指标</h3>
          <table>
            <thead>
              <tr>
                <th>任务面</th>
                <th>建议数据</th>
                <th>核心指标</th>
                <th>为什么适合 Miniclaw</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>单文档财报问答</td>
                <td><code>10-K</code> / <code>10-Q</code>、电话会文本、<code>FinQA</code>、<code>ConvFinQA</code></td>
                <td>数字准确率、证据引用命中率、长答案覆盖度、token 成本、延迟</td>
                <td>能验证系统是否真的先回到财报原文，而不是靠记忆补全答案</td>
              </tr>
              <tr>
                <td>多季度连续追问</td>
                <td>同一家公司多期 <code>10-Q</code> / <code>10-K</code>、财报问答历史、季度电话会</td>
                <td>跨轮一致性、比较基准正确率、重复检索率、memory 命中收益</td>
                <td>能测 session 与 memory 是否真正减少长上下文负担，而不是把错误结论长期固化</td>
              </tr>
              <tr>
                <td>长答案解释型任务</td>
                <td>带表格的年报章节、管理层讨论与分析、guidance、segment 披露</td>
                <td>解释完整度、证据 span 对齐、口径一致性、幻觉率</td>
                <td>能直接检验系统是否把 memory 当作导航层，而不是把长期摘要误当作财报 source of truth</td>
              </tr>
            </tbody>
          </table>
          <h3>建议的 Memory 分层</h3>
          <table>
            <thead>
              <tr>
                <th>层级</th>
                <th>装什么</th>
                <th>典型载体</th>
                <th>何时注入</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>L0 运行时工作层</td>
                <td>当前问题、检索片段、工具 observation、临时计划、证据块</td>
                <td>当前 messages、tool results</td>
                <td>每轮都要优先注入，尤其用于财报这种高风险数字型回答</td>
              </tr>
              <tr>
                <td>L1 会话工作层</td>
                <td>recent turns、局部共指、未完成子任务、尚未 consolidate 的对话状态</td>
                <td><code>Session.get_history()</code></td>
                <td>当问题依赖最近几轮上下文时注入</td>
              </tr>
              <tr>
                <td>L2 事件与文档摘要层</td>
                <td>章节摘要、时间线、表格位置、条款索引、已验证的中间结论</td>
                <td><code>HISTORY.md</code> 风格的 episodic memory</td>
                <td>跨轮延续同一任务时注入，用来减少重复扫描长文档</td>
              </tr>
              <tr>
                <td>L3 稳定语义层</td>
                <td>长期偏好、长期稳定事实、已确认规则、输出格式约束</td>
                <td><code>MEMORY.md</code></td>
                <td>补充长期偏好或稳定知识时注入，不能替代原文证据</td>
              </tr>
            </tbody>
          </table>
          <h3>回答时如何选择层级</h3>
          <ol>
            <li>财报高风险问题，先给 L0 的原文证据和最新 tool observation，再考虑记忆层。</li>
            <li>如果用户的问题和最近对话强相关，再加 L1 recent session，解决共指与局部上下文连续性。</li>
            <li>如果任务跨了很多轮，才用 L2 事件摘要层减少重复检索和重复压缩。</li>
            <li>L3 稳定语义层更适合补偏好和长期规则，不应该直接替代表格、条文、合同段落这些 source of truth。</li>
          </ol>
          <h3>上下文注入顺序</h3>
          <div class="code-block"><div class="code-lang">pipeline</div><pre><code>System layer
  identity + bootstrap + stable memory + always skills + skills summary
Session layer
  last_consolidated 之后的 recent turns
Runtime layer
  time / channel / chat metadata only
Evidence layer
  retrieved chunks + assistant tool_calls + tool results
Assembly
  ContextBuilder.build_messages() -&gt; provider.chat_with_retry()</code></pre></div>
          <p class="section-note">关键原则：在这个页面设定下，memory 负责压缩与路由，不直接替代财报表格、电话会原话和管理层指引这些一手证据。</p>
        </section>
        """
    ).strip()


def build_interview_playbook_html() -> str:
    return dedent(
        """
        <section class="report-panel" id="interview-playbook">
          <p class="eyebrow">Answer Framework</p>
          <h2>面试速记与答题框架</h2>
          <p class="lead">如果你时间不多，建议先看这一节。它的目标不是替代源码，而是帮你把 Miniclaw 压成可复述的答题框架：30 秒能说清是什么，2 分钟能说清为什么这样设计，再把证据落回正文和右侧源码。</p>
          <div class="framework-grid">
            <article class="framework-card">
              <h3>30 秒版本</h3>
              <p>Miniclaw 可以概括成一个面向长期运行场景的 agent runtime。它不是单轮 chat wrapper，而是把 <code>ContextBuilder</code>、session、memory、tool calling、provider abstraction 和 channel adapter 组织成一条可持续执行的主循环。放到当前页面设定里，它最适合讲成“公司财报问答助手”。</p>
            </article>
            <article class="framework-card">
              <h3>2 分钟版本</h3>
              <ol>
                <li>先讲场景：财报问答、多季度追问、电话会解读需要长上下文和证据回指。</li>
                <li>再讲主循环：消息进来后由 channel adapter 收口到统一消息，再进入 <code>_dispatch()</code> 和 <code>_process_message()</code>。</li>
                <li>接着讲上下文：system、recent session、runtime metadata 和 observation 由 <code>ContextBuilder</code> 统一拼装。</li>
                <li>然后讲记忆与工具：recent session 保连续，memory 保长期稳定状态，tool calling 把检索和读文档变成显式动作。</li>
                <li>最后讲可靠性：答案要优先回到原文证据，memory 只做压缩和路由，不替代表格、条文和电话会原话。</li>
              </ol>
            </article>
            <article class="framework-card">
              <h3>答题顺序建议</h3>
              <ul>
                <li>先给结论，再落模块，不要一上来报文件名。</li>
                <li>先讲 source of truth，再讲 memory，不要把长期摘要说成一手事实。</li>
                <li>先讲为什么要解耦，再讲具体类名，这样更像系统设计而不是源码背诵。</li>
                <li>遇到财报问题，优先强调 citation、版本、证据 span 和时间点。</li>
              </ul>
            </article>
            <article class="framework-card">
              <h3>容易失分的点</h3>
              <ul>
                <li>把 session、memory、runtime metadata 混成一种“上下文”。</li>
                <li>把 memory 说成防幻觉万能药，而不提原文证据。</li>
                <li>把 tool calling 讲成“模型能调函数”，却讲不出 observation 如何回灌。</li>
                <li>只讲模型能力，不讲 token 成本、延迟、版本和错误隔离。</li>
              </ul>
            </article>
          </div>
        </section>
        """
    ).strip()


def build_interview_drills_html() -> str:
    return dedent(
        """
        <section class="report-panel" id="interview-drill-packs">
          <p class="eyebrow">Mock Drills</p>
          <h2>高频追问题组</h2>
          <p class="lead">这一节更像模拟面试清单。它不把每题都展开，而是把常见追问按主题收拢，适合你在正式面试前快速自测：能不能脱离页面直接答出主线、边界和取舍。</p>
          <div class="drill-grid">
            <article class="drill-card">
              <h3>架构与主循环</h3>
              <ul>
                <li>为什么 <code>_dispatch()</code> 要把外层并发和内层串行拆开？</li>
                <li><code>_process_message()</code> 为什么是一次消息处理的真正入口？</li>
                <li>provider abstraction 具体隔离了哪些供应商差异？</li>
                <li>为什么 channel adapter 不能直接下沉到 agent core 里？</li>
              </ul>
            </article>
            <article class="drill-card">
              <h3>财报问答与 RAG</h3>
              <ul>
                <li>如果你问“这家公司毛利率为什么变化”，系统应该先读哪类证据？</li>
                <li>chunk 应该按固定长度切，还是按财报结构切？为什么？</li>
                <li>为什么 citation 不能只写“来自年报”，而要定位到章节或表格？</li>
                <li>如果召回很多相似段落，你会在哪一层去重和精排？</li>
              </ul>
            </article>
            <article class="drill-card">
              <h3>Memory 与长上下文</h3>
              <ul>
                <li>为什么不能把 <code>MEMORY.md</code> 当成财报 source of truth？</li>
                <li><code>HISTORY.md</code> 和 <code>MEMORY.md</code> 最核心的职责差别是什么？</li>
                <li>什么样的信息应该留在 L0 observation，而不是写入长期 memory？</li>
                <li>如果新季度披露和旧记忆冲突，你会怎样让系统优先最新事实？</li>
              </ul>
            </article>
            <article class="drill-card">
              <h3>性能、流式与工程化</h3>
              <ul>
                <li>首反馈慢时，你会先优化 prompt、provider 还是工具链？</li>
                <li>为什么 progress streaming 对用户信任和可打断性有帮助？</li>
                <li>如果慢工具异常，怎么避免整条主 loop 被外部依赖拖死？</li>
                <li>如果真的上线，你会先补 benchmark 回归还是先补 tracing？为什么？</li>
              </ul>
            </article>
          </div>
          <p class="section-note">用法建议：先从这一节随机抽题，再回到 FAQ 和源码双栏核对自己的答案。如果你能把这里的追问答顺，正式面试时通常不会只停留在表层定义。</p>
        </section>
        """
    ).strip()


def build_new_sections_html() -> str:
    glossary_cards = build_glossary_cards_html()
    glossary_filters = build_glossary_filters_html()
    glossary_overview = build_glossary_overview_html()
    intro = dedent(
        f"""
        <section class="report-panel intro-panel" id="interview-study-guide">
          <p class="eyebrow">Interview Edition</p>
          <h2>面试使用说明</h2>
          <p class="lead">这份增强版报告保留原有源码讲解主线，并额外叠加了面试 FAQ、术语解释层和选中文本工具条。现在的主场景被明确设成“公司财报问答助手”，因此推荐先用 FAQ 建立口头表达，再回到 <code>loop.py</code>、<code>context.py</code>、<code>memory.py</code> 等章节寻找证据。</p>
          <div class="insight-grid">
            <article class="insight-card">
              <h3>如何快速复习</h3>
              <p>先看 FAQ，抓住 <code>Agent loop</code>、<code>Session</code>、<code>Memory</code>、<code>Tool calling</code> 与 <code>MCP</code> 的差异化表达，再回到正文逐章核对。</p>
            </article>
            <article class="insight-card">
              <h3>如何贴着项目回答</h3>
              <p>回答时优先引用 <code>ContextBuilder</code>、<code>Session.get_history()</code>、<code>MemoryConsolidator</code>、<code>_run_agent_loop()</code> 和 <code>_connect_mcp()</code> 这些主路径对象。</p>
            </article>
            <article class="insight-card">
              <h3>如何用术语层</h3>
              <p>正文中出现的常见术语会尽量转成可点击入口。你也可以直接在页面里选中一个短语，使用“解释 / 页内搜索 / 外部搜索”工具条继续追问。</p>
            </article>
          </div>
          <div class="path-strip">
            <div class="path-step"><span>1</span><div><strong>先建总图</strong><p>从 FAQ 理清总线、上下文、工具、记忆、调度几层职责。</p></div></div>
            <div class="path-step"><span>2</span><div><strong>再读证据</strong><p>返回主报告，看每个回答在正文中的源码依据与设计取舍。</p></div></div>
            <div class="path-step"><span>3</span><div><strong>最后复述</strong><p>用 Glossary 扫清术语，再把每个答案压缩成 30 秒和 2 分钟两个版本。</p></div></div>
          </div>
          <div class="action-row">
            <a class="action-btn" href="#high-frequency-interview-questions">跳转 FAQ</a>
            <a class="action-btn secondary" href="#glossary">打开术语表</a>
            <a class="action-btn ghost" href="#3-looppy-文件级精读">回到源码主线</a>
          </div>
          <p class="section-note">说明：当前工作区保留的是既有精读文档与 light 版 HTML，本增强版继续沿用这条证据链整理，不从零重写成一个脱离项目结构的新页面。</p>
        </section>
        """
    ).strip()
    glossary_section = dedent(
        f"""
        <section class="report-panel glossary-panel" id="glossary">
          <p class="eyebrow">Glossary</p>
          <h2>术语表（Glossary）</h2>
          <p class="lead">内置 {len(GLOSSARY)} 个术语解释，覆盖 Agent Runtime、上下文与记忆、财报问答、可信度与评测四类。这里不再只是“术语 + 一句定义”，而是补充了财报场景意义和它在 Miniclaw 里的对应位置。</p>
          <div class="glossary-overview">{glossary_overview}</div>
          <div class="glossary-toolbar-row">
            <label class="search-field" for="glossarySearch">
              <span>术语检索</span>
              <input id="glossarySearch" type="search" placeholder="输入术语，例如 10-K / Gross margin / MCP / Context window" />
            </label>
            <div class="glossary-help">先筛类别，再搜术语；选中文本后也可以直接点“解释”。</div>
          </div>
          <div class="glossary-filter-row" id="glossaryFilters">{glossary_filters}</div>
          <p class="section-note">解释结构：术语类别、通俗解释、在财报问答里怎么理解、在 Miniclaw 中对应哪一层。这样更适合拿来学习和展示，而不是只做一个零散名词表。</p>
          <div class="glossary-grid" id="glossaryGrid">{glossary_cards}</div>
        </section>
        """
    ).strip()
    return "\n\n".join([
        intro,
        build_eval_scenarios_html(),
        build_interview_playbook_html(),
        build_interview_drills_html(),
        build_faq_html(),
        glossary_section,
    ])


def build_html(main_html: str) -> str:
    glossary_json = json.dumps(GLOSSARY, ensure_ascii=False)
    hero = dedent(
        f"""
        <section class="hero">
          <div class="hero-copy">
            <p class="hero-kicker">Miniclaw Technical Report</p>
            <h1>Miniclaw 技术报告增强版：源码学习、面试问答与术语解释</h1>
            <p>在既有 light 版单页技术报告的基础上继续增强，保留源码讲解主线，同时把主场景明确收敛到“公司财报问答助手”：支持多轮追问季度变化、追踪管理层指引、解释表格数字，并用更合理的 Glossary 帮你理解 Agent 与财报术语。</p>
            <div class="pillbar">
              <span class="pill">源码主线保留</span>
              <span class="pill">财报问答主场景</span>
              <span class="pill">{len(FAQ_ITEMS)} 题 FAQ</span>
              <span class="pill">{len(GLOSSARY)} 个术语</span>
              <span class="pill">打印友好</span>
            </div>
            <div class="hero-actions">
              <a class="action-btn" href="#high-frequency-interview-questions">查看 FAQ</a>
              <a class="action-btn secondary" href="#glossary">查看 Glossary</a>
              <a class="action-btn ghost" href="#3-looppy-文件级精读">进入源码章节</a>
            </div>
          </div>
          <div class="stats">
            <div class="stat-card"><div class="stat-label">主线文件</div><div class="stat-value">loop.py · context.py · memory.py · session</div></div>
            <div class="stat-card"><div class="stat-label">新增能力</div><div class="stat-value">FAQ Accordion · Glossary Drawer · 选中文本工具条</div></div>
            <div class="stat-card"><div class="stat-label">阅读场景</div><div class="stat-value">公司财报问答 / 多季度对比 / 电话会解读</div></div>
            <div class="stat-card"><div class="stat-label">组织方式</div><div class="stat-value">主执行流 + 财报场景 + 术语层 + 问答层</div></div>
          </div>
        </section>
        """
    ).strip()
    sidebar = dedent(
        """
        <aside class="sidebar">
          <div class="sidebar-head">
            <h2>目录导航</h2>
            <p>FAQ、Glossary 和原报告主线已统一进入目录。当前章节会自动高亮。</p>
          </div>
          <div class="sidebar-actions">
            <a class="mini-link" href="#high-frequency-interview-questions">FAQ</a>
            <a class="mini-link" href="#glossary">Glossary</a>
            <a class="mini-link" href="#top">顶部</a>
          </div>
          <nav id="toc" aria-label="页面目录"></nav>
          <div class="sidebar-tip">阅读提示：点击正文中的术语可打开解释层；选中短语后会出现浮动工具条。</div>
        </aside>
        """
    ).strip()
    overlays = dedent(
        f"""
        <div class="glossary-drawer" id="glossaryDrawer" aria-hidden="true">
          <div class="drawer-backdrop" data-close-drawer="true"></div>
          <aside class="drawer-panel" role="dialog" aria-modal="true" aria-labelledby="drawerTitle">
            <button class="drawer-close" id="drawerClose" type="button" aria-label="关闭术语抽屉">×</button>
            <p class="drawer-kicker">术语解释</p>
            <div class="drawer-meta"><span class="drawer-category-pill" id="drawerCategory">Glossary</span></div>
            <h3 id="drawerTitle">Glossary</h3>
            <p class="drawer-brief" id="drawerBrief"></p>
            <div class="drawer-section">
              <h4>通俗解释</h4>
              <p class="drawer-definition" id="drawerDefinition"></p>
            </div>
            <div class="drawer-section">
              <h4>在财报问答里怎么理解</h4>
              <p id="drawerScene"></p>
            </div>
            <div class="drawer-section">
              <h4>在 Miniclaw 中对应哪里</h4>
              <p id="drawerMiniclaw"></p>
            </div>
            <div class="drawer-section">
              <h4>相关术语</h4>
              <div class="drawer-chip-row" id="drawerChips"></div>
            </div>
            <div class="drawer-note" id="drawerNote">提示：正文中点击术语，或选中一段短语后使用“解释”按钮，都可以打开这里。</div>
          </aside>
        </div>
        <div class="selection-toolbar" id="selectionToolbar" hidden>
          <button type="button" data-action="explain">解释</button>
          <button type="button" data-action="find">页内搜索</button>
          <button type="button" data-action="web">外部搜索</button>
        </div>
        <div class="toast" id="pageToast" aria-live="polite"></div>
        <script id="glossary-data" type="application/json">{glossary_json}</script>
        <a class="top-link" id="topLink" href="#top">回到顶部</a>
        """
    ).strip()
    return dedent(
        f"""
        <!doctype html>
        <html lang="zh-CN">
        <head>
          <meta charset="utf-8" />
          <meta name="viewport" content="width=device-width, initial-scale=1" />
          <title>Miniclaw 技术报告增强版：源码学习、面试问答与术语解释</title>
          <style>
        {STYLE}
          </style>
        </head>
        <body>
          <div class="shell" id="top">
            {hero}
            <section class="layout">
              {sidebar}
              <main class="main">
        {main_html}
              </main>
            </section>
            <div class="footer">生成时间：2026-03-17 · 基于既有 light 报告增强为面试展示与自学复习版 HTML</div>
          </div>
          {overlays}
          <script>
        {SCRIPT}
          </script>
        </body>
        </html>
        """
    ).strip() + "\n"


def main() -> None:
    source_html = SOURCE.read_text(encoding="utf-8")
    main_html = extract_main_html(source_html)
    main_html = insert_new_sections(main_html, build_new_sections_html())
    main_html = enhance_source_reading_html(main_html)
    final_html = build_html(main_html)
    OUTPUT.write_text(final_html, encoding="utf-8")
    print(OUTPUT)


if __name__ == "__main__":
    main()
