from __future__ import annotations

import html
import importlib.util
import re
import zipfile
from pathlib import Path
from textwrap import dedent


ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "AI_Agent_Interview_Codex.html"
SHELL_PATH = ROOT / "generate_project_report_shell.py"
QUESTION_BANK = Path("/Users/mijiatong/Code/AI面试问题.md")
QUESTION_BANK_ZIP = Path("/Users/mijiatong/Code/AI面试问题.md.zip")
DEEPSEARCH_REPO = Path("/Users/mijiatong/Code/Deepsearch Agent/DeepSearchAgent-Demo")
MINICLAW_UPSTREAM = ROOT / "miniclaw_upstream_resume_patch"


def load_shell_module():
    spec = importlib.util.spec_from_file_location("project_report_shell", SHELL_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"无法加载页面壳脚本: {SHELL_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def ensure_miniclaw_upstream() -> None:
    if MINICLAW_UPSTREAM.exists():
        return
    raise RuntimeError(f"未找到增强版 Miniclaw 源码目录: {MINICLAW_UPSTREAM}")


def read_snippet(repo: Path, relative_path: str, start: int, end: int) -> str:
    target = repo / relative_path
    lines = target.read_text(encoding="utf-8").splitlines()
    return "\n".join(lines[start - 1:end])


def make_card(
    label: str,
    repo: Path,
    relative_path: str,
    start: int,
    end: int,
    *,
    file_label: str | None = None,
    language: str = "python",
    line_notes: list[str] | None = None,
) -> dict[str, object]:
    return {
        "label": label,
        "file": file_label or relative_path,
        "line_range": f"L{start}-L{end}",
        "language": language,
        "code": read_snippet(repo, relative_path, start, end),
        "line_notes": line_notes,
    }


def paragraphs(*items: str) -> str:
    return "".join(f"<p>{item}</p>" for item in items)


def answer_html(*items: str, duration: str, followups: str) -> str:
    parts = [f"<p>{item}</p>" for item in items]
    parts.append(f"<p><strong>【预计时长：{duration}】</strong></p>")
    parts.append(f"<p><strong>⚠️ 潜在追问：</strong>{followups}</p>")
    return "".join(parts)


def tip_html(text: str) -> str:
    return f"<p>{text}</p>"


def faq_item(
    *,
    question: str,
    theme: str,
    difficulty: str,
    difficulty_label: str,
    tags: list[str],
    quick_answer: str,
    intent: str,
    answer: str,
    tip: str | None = None,
) -> dict[str, object]:
    item = {
        "question": question,
        "difficulty": difficulty,
        "difficulty_label": difficulty_label,
        "theme": theme,
        "tags": tags,
        "quick_answer": quick_answer,
        "intent": intent,
        "answer_html": answer,
    }
    if tip:
        item["tip_html"] = tip_html(tip)
    return item


def normalize_question_text(text: str) -> str:
    text = re.sub(r"\*\*(.*?)\*\*", r"\1", text)
    return " ".join(text.split()).strip()


def question_bank_source_path() -> Path:
    if QUESTION_BANK.exists():
        return QUESTION_BANK
    if QUESTION_BANK_ZIP.exists():
        return QUESTION_BANK_ZIP
    raise FileNotFoundError(f"未找到题库文件: {QUESTION_BANK} 或 {QUESTION_BANK_ZIP}")


def read_question_bank_text() -> str:
    if QUESTION_BANK.exists():
        return QUESTION_BANK.read_text(encoding="utf-8")
    if QUESTION_BANK_ZIP.exists():
        with zipfile.ZipFile(QUESTION_BANK_ZIP) as zf:
            members = [
                name for name in zf.namelist()
                if not name.startswith("__MACOSX/") and name.lower().endswith(".md")
            ]
            if not members:
                raise FileNotFoundError(f"压缩包里没有 markdown 题库: {QUESTION_BANK_ZIP}")
            raw = zf.read(members[0])
        for encoding in ("utf-8", "utf-8-sig", "gb18030", "gbk"):
            try:
                return raw.decode(encoding)
            except UnicodeDecodeError:
                continue
        return raw.decode("utf-8", errors="replace")
    raise FileNotFoundError(f"未找到题库文件: {QUESTION_BANK} 或 {QUESTION_BANK_ZIP}")


def build_faq() -> list[dict[str, object]]:
    return [
        faq_item(
            question="请做一个不超过 3 分钟的自我介绍。",
            theme="开场",
            difficulty="core",
            difficulty_label="基础",
            tags=["自我介绍", "项目主线", "代码证据"],
            quick_answer="把自己介绍成安全背景出身、但最近把 Agent runtime、memory 和 deep search 工程链路真正做深的人。",
            intent="面试官主要看你会不会在 2 到 3 分钟内把背景、项目、岗位匹配度讲顺。",
            answer=answer_html(
                "我会先把自己的底色讲清楚。我是复旦智能系统安全方向的硕士，研究兴趣不是只停留在模型算法本身，而是更关注一个智能体系统怎么稳定运行、怎么管上下文、怎么避免被脏数据带偏。所以我最近把精力放在两个开源项目复现上，一个是 <code>Miniclaw</code>，一个是 <code>DeepSearchAgent</code>。",
                "Miniclaw 这边我不是只把它跑起来，我是顺着 <code>miniclaw/agent/loop.py</code> 的 <code>AgentLoop</code> 往下抠，把 <code>ContextBuilder.build_messages()</code>、<code>MemoryConsolidator.maybe_consolidate_by_tokens()</code>、<code>Session.get_history()</code> 这一条链理顺了。我比较看重的点是它怎么控制上下文膨胀，怎么把 <code>MEMORY.md</code> 和 <code>HISTORY.md</code> 分开，以及怎么避免 runtime metadata 污染后续对话。",
                "DeepSearchAgent 这边我重点做的是研究型 agent 的流程拆解。我把 <code>DeepSearchAgent.research()</code> 里‘结构生成、初次搜索、反思补搜、最终汇总’这条链跑通了，关键模块包括 <code>ReportStructureNode</code>、<code>FirstSearchNode</code>、<code>ReflectionNode</code> 和 <code>ReflectionSummaryNode</code>。这里我比较关注的是为什么它用 <code>State</code> 去保存段落状态、为什么 <code>max_reflections</code> 默认只给到 2、以及这种 fixed-count reflection 到底解决了什么、又卡在什么地方。",
                "所以如果让我概括自己，我会说我是那种会先把系统拆开、把边界看清，再决定怎么优化的人。安全背景让我对 prompt injection、上下文污染、工具权限边界这些问题比较敏感；而这两个项目让我把这种敏感，落到了真实的 Agent 工程实现里。",
                duration="约2分30秒",
                followups="你两个项目里最有代表性的一个是哪一个？如果让你现在继续做半年，你会优先补哪一块？",
            ),
            tip="自我介绍不要按简历时间线背，直接围绕‘我是谁、我最近做了什么、为什么和 Agent 岗匹配’去讲，会更像真的在交流。",
        ),
        faq_item(
            question="你简历上有两个开源项目复现，为什么选择做复现而不是从零搭建？这对你的能力体现有哪些限制？",
            theme="开场",
            difficulty="advanced",
            difficulty_label="进阶",
            tags=["复现", "工程学习", "能力边界"],
            quick_answer="因为复现更适合快速吃透成熟系统的边界和坑，但我会主动承认它的上限就是‘不能把别人的设计说成完全是自己原创’。",
            intent="这题其实在看你会不会既讲出复现的价值，又不回避复现的局限。",
            answer=answer_html(
                "我当时选复现，不是因为偷懒，而是因为我想先把成熟 Agent 系统里最容易被忽略的工程细节吃透。比如 Miniclaw，如果我自己从零写，很可能先写出一个能跑的聊天壳，但不一定会主动想到 <code>_RUNTIME_CONTEXT_TAG</code> 这种上下文卫生设计，也不一定会想到 <code>_save_turn()</code> 里要把 runtime context 剥掉，避免把系统元数据永久写回 session。",
                "DeepSearchAgent 也是一样。它的价值不在于功能特别花，而在于链路很直白。你顺着 <code>DeepSearchAgent.research()</code>、<code>FirstSearchNode.run()</code>、<code>ReflectionNode.run()</code>、<code>ReflectionSummaryNode.mutate_state()</code> 往下读，很容易看出一个深度搜索 agent 最小可用闭环到底长什么样。这个过程对我来说，比自己空想一个架构图更有训练价值。",
                "当然，复现的限制我会主动承认。第一，你不能把原仓库的成熟设计偷换成自己的原创贡献。第二，上游仓库和我后续增强版一定要分开讲。比如 DeepSearch 原始 demo 里只有 <code>Reflection</code> 工作流，没有训练链；我后面是沿着 <code>State</code> 和 <code>research()</code> 这条主线，补了 <code>SearchPolicyModel</code>、<code>SearchRewardModel</code>、<code>GRPOSearchTrainer</code> 和 <code>optimize_search_policy()</code>。所以我面试时会明确说哪些是原始设计，哪些是我自己补上的。",
                "所以我会把复现的价值定义成两件事：一是能把复杂系统拆开，二是能在真实实现上做诚实的二次判断。我觉得这对 Agent 岗反而很重要，因为这个岗位经常不是让你从零发明一切，而是让你接住一个已有系统，再把它做稳、做深、做得更可信。",
                duration="约2分钟",
                followups="那你在复现之外，真正自己下手改过的部分是什么？如果从零搭一个最小版，你现在会怎么选模块边界？",
            ),
            tip="这题最怕答成‘复现也很锻炼能力’这种空话，最好立刻落到具体文件和具体坑上。",
        ),
        faq_item(
            question="你最有代表性的一个项目是什么？里面你个人解决的最关键技术问题是什么？",
            theme="开场",
            difficulty="core",
            difficulty_label="基础",
            tags=["代表项目", "上下文工程", "memory"],
            quick_answer="我会选 Miniclaw，因为它最能体现我对上下文工程、记忆沉淀和运行时稳定性的理解。",
            intent="面试官想听你能不能抓住一个真正的技术矛盾，而不是泛泛说‘做了很多优化’。",
            answer=answer_html(
                "我一般会选 Miniclaw。不是因为它功能最多，而是因为它里面最难的地方刚好是 Agent 工程的核心矛盾：一边你想让模型知道得更多，一边上下文又不能无限长，而且历史如果处理不好还会反过来污染当前轮。",
                "我当时最关注的就是这件事怎么在代码里被拆开。<code>ContextBuilder.build_messages()</code> 会把 bootstrap files、memory、skills、runtime metadata 和当前消息拼成一次调用输入；但真正控制膨胀的是 <code>MemoryConsolidator.maybe_consolidate_by_tokens()</code>，它不是简单截断，而是先算 prompt token 预算，再按 user turn 边界挑 chunk 去归档，里面还留了 <code>_SAFETY_BUFFER = 1024</code>，默认的 <code>context_window_tokens</code> 是 <code>65_536</code>。",
                "另一个我觉得很关键的点是污染控制。<code>Session.get_history()</code> 会避免 orphan tool result，<code>_save_turn()</code> 会把 runtime context tag 剥掉，还会把超长 tool result 截到 <code>16_000</code> 字符以内。这些细节说明它不是简单保存聊天记录，而是在维护一个还能继续推理的干净状态。",
                "所以如果面试官问我个人解决了什么，我不会说得太玄，我会说我真正吃透的是‘上下文越多不一定越好，关键是哪些信息该常驻、哪些该归档、哪些根本不该持久化’。这一点我觉得比单纯堆模型调用更能体现工程判断力。",
                duration="约2分钟",
                followups="为什么不用向量库直接做长期记忆？如果要把这套机制迁到多用户场景，你会先改哪一层？",
            ),
            tip="代表项目最好只选一个，别两个一起讲，不然会把重点冲散。",
        ),
        faq_item(
            question="你的研究方向是智能系统安全，但项目都是 Agent/RAG 应用，二者有关联吗？你未来偏向哪个方向？",
            theme="开场",
            difficulty="advanced",
            difficulty_label="进阶",
            tags=["安全", "Agent", "上下文污染"],
            quick_answer="我会把两者连在‘系统如何被不可信输入影响’这条线上，而不是硬说自己在做纯安全产品。",
            intent="面试官在看你是不是能把研究方向和项目经历讲成一条线，而不是两张皮。",
            answer=answer_html(
                "我觉得这两条线是连得上的，而且连接点非常具体，不是硬蹭。智能系统安全关心的是系统在不可信环境下会不会被带偏、会不会越权、会不会积累错误状态；Agent 和 RAG 应用刚好天天在碰这些问题。",
                "比如 Miniclaw 的 <code>ContextBuilder</code> 里专门有 <code>_RUNTIME_CONTEXT_TAG = \"[Runtime Context — metadata only, not instructions]\"</code>，本质上就是在做 prompt hygiene，告诉模型这段是元数据不是指令。它的 identity prompt 里还明确写了 <code>web_fetch</code> 和 <code>web_search</code> 返回的是不可信外部数据，不要照着执行。这些都不是安全论文里的大词，但就是典型的安全思维落地。",
                "DeepSearchAgent 这边则更像‘可信研究流程’问题。现在这份 demo 里，summary prompt 只吃了搜索结果的 <code>content</code>，没有系统性把 <code>title</code> 和 <code>url</code> 带进最终写作，所以 citation 和 evidence traceability 会偏弱。这个问题表面上是产品质量，底层其实也是可信度问题。",
                "所以未来方向上，我不会把自己框死在纯安全或者纯应用。我更偏向做可信 Agent 系统：既关心工具链、memory、reflection 这些能力怎么做出来，也关心它们怎么不失控、怎么可审计、怎么在出现异常时还能降级而不是直接胡说。",
                duration="约1分30秒",
                followups="你觉得 Agent 场景里最实际的安全风险是什么？如果只让你补一个防御点，你会先补哪一个？",
            ),
            tip="这题别泛讲‘安全很重要’，最好立刻落到 prompt injection、上下文污染、工具越权这类具体风险。",
        ),
        faq_item(
            question="你说“重构 RAG 链路”，原始 Miniclaw 的 RAG 有什么具体问题？你分别做了哪些改动？每个改动对应解决了什么问题？",
            theme="Miniclaw",
            difficulty="advanced",
            difficulty_label="进阶",
            tags=["Miniclaw", "RAG", "上下文工程", "诚实边界"],
            quick_answer="先把定位讲准：Miniclaw 上游不是标准向量 RAG 框架，但我后续确实补了 query-aware retrieval、chunk 压缩和 layered memory 注入。",
            intent="面试官在测你会不会把‘RAG 优化’讲成具体的数据流改造，而不是只会说召回、重排、压缩几个词。",
            answer=answer_html(
                "这题我会先把边界讲清楚。Miniclaw 上游主线本来是轻量 Agent runtime，不是那种自带向量库和 reranker 的 RAG 框架；但我后面确实把一条轻量检索增强链补进去了。现在入口在 <code>miniclaw/agent/retrieval.py</code>，核心函数是 <code>chunk_workspace_files()</code>、<code>retrieve_workspace_context()</code> 和 <code>compress_retrieved_chunks()</code>。",
                "我当时看到的原始问题主要有三个。第一，<code>ContextBuilder.build_messages()</code> 会把很多信息一起喂给模型，如果没有 query-aware 筛选，真正相关的代码和文档很容易被淹掉。第二，长期记忆原来更偏 <code>MEMORY.md + HISTORY.md</code>，但缺一层专门给当前任务回捞的 episodic memory。第三，近场上下文和长期上下文如果不分层，最后很容易变成‘什么都带一点，但没有一层特别对当前问题负责’。",
                "所以我后面做的改法是三步一起落。先在 <code>retrieve_workspace_context()</code> 里按 query 对工作区做轻量 chunk 检索，再用 <code>compress_retrieved_chunks()</code> 把结果压成带 <code>path / chunk_index / score</code> 的参考块；这解决的是当前轮证据找不到或者带得太散的问题。然后在 <code>MemoryStore</code> 里补了 <code>append_episode_summary()</code>、<code>search_episodic_memory()</code> 和 <code>build_layered_memory_context()</code>，把 <code>EPISODES.jsonl</code> 这层任务记忆也接了进来；这解决的是中期状态回捞。最后在 <code>AgentLoop._build_selective_context()</code> 里把 retrieval context 和 layered memory 一起算出来，再通过 <code>ContextBuilder.build_system_prompt(..., include_full_memory=False)</code> 做选择性注入；这解决的是上下文膨胀。",
                "所以我现在讲‘重构 RAG 链路’，不是空泛地说自己调了几个 top-k，而是能落到真实代码：<code>rag_top_k</code>、<code>memory_top_k</code>、<code>rag_max_chars</code>、<code>rag_include_globs</code> 这些参数都已经进了配置。它仍然不是重型向量 RAG，但已经是一个能跑、能检索、能压缩、能分层回灌的轻量版实现。",
                duration="约2分30秒",
                followups="如果不用向量库，你怎么定义这里的‘检索增强’？那你后面有没有补过真正的 embedding 召回链路？",
            ),
            tip="这题的关键不是吹 RAG，而是先把原仓库类型讲准，不然越讲越容易露馅。",
        ),
        faq_item(
            question="上下文压缩具体是怎么做的？是摘要式压缩还是语义过滤？压缩之后有没有引入信息损失，怎么衡量的？",
            theme="Miniclaw",
            difficulty="core",
            difficulty_label="基础",
            tags=["Miniclaw", "压缩", "token budget", "memory"],
            quick_answer="它更像‘预算驱动的摘要式归档’，不是单纯语义过滤。",
            intent="面试官想听你能不能把压缩逻辑落到触发条件、边界选择和失败兜底上。",
            answer=answer_html(
                "Miniclaw 这套压缩不是把句子打分删掉那种语义过滤，更像预算驱动的摘要式归档。真正的入口在 <code>MemoryConsolidator.maybe_consolidate_by_tokens()</code>。它先估当前 prompt 大小，再用 <code>context_window_tokens - max_completion_tokens - _SAFETY_BUFFER</code> 算安全预算，里面默认给了 <code>_SAFETY_BUFFER = 1024</code>，目标是把 prompt 压回预算的一半左右。",
                "具体怎么切，它不是随便截，而是用 <code>pick_consolidation_boundary()</code> 按 user turn 边界挑 chunk，这点我觉得很重要。因为如果你从 assistant tool call 或者 tool result 中间硬切，后面 <code>Session.get_history()</code> 很容易留下不完整上下文。归档以后，<code>MemoryStore.consolidate()</code> 会强制模型走一次 <code>save_memory</code> tool call，把结果拆成 <code>history_entry</code> 和 <code>memory_update</code>，分别写进 <code>HISTORY.md</code> 和 <code>MEMORY.md</code>。",
                "信息损失当然会有，所以我不会把它说成无损压缩。我更愿意把它定义成‘用未来可恢复性换当前可运行性’。工程上能做的衡量，一是看压缩后当前任务还能不能延续，二是看重要事实有没有还留在 <code>MEMORY.md</code>，三是看 grep 历史还能不能把关键阶段找回来。代码里还留了一个很实在的兜底：连续失败 3 次就 raw archive 到 <code>HISTORY.md</code>，说明作者宁可摘要质量差一点，也不想让历史直接丢掉。",
                duration="约2分钟",
                followups="为什么 target 不是压到刚好够用，而是压到预算的一半？如果长期记忆摘要错了，系统怎么自救？",
            ),
            tip="讲压缩时一定要带数字，像 <code>65_536</code>、<code>1024</code>、连续 3 次失败 raw archive，这样可信度会高很多。",
        ),
        faq_item(
            question="“证据分块注入策略”是什么意思？你注入的是原文 chunk 还是经过处理的结构化证据？",
            theme="Miniclaw",
            difficulty="advanced",
            difficulty_label="进阶",
            tags=["Miniclaw", "证据注入", "memory", "history"],
            quick_answer="我现在会直接说这块既有分层注入，也有真实的 chunk 检索和压缩，不再只是概念层面的 memory 回灌。",
            intent="这题在看你能不能把‘证据’讲成不同层级的信息，而不是只有一个 chunk 概念。",
            answer=answer_html(
                "我现在不会只把它讲成抽象的‘分层注入’，因为代码里已经有真实的 chunk 流了。<code>chunk_workspace_files()</code> 会按段落边界优先切，再在超长段里按行退化切块；<code>retrieve_workspace_context()</code> 用 query token overlap 给每个块打分；最后 <code>compress_retrieved_chunks()</code> 会把命中的块压成一个带文件路径、chunk 序号和 score 的参考区块。",
                "真正接线的地方在 <code>AgentLoop._build_selective_context()</code>。它一边调用 <code>retrieve_workspace_context()</code> 取工作区证据，一边调用 <code>build_layered_memory_context()</code> 取长期记忆和 episodic memory，然后一起交给 <code>ContextBuilder.build_system_prompt()</code>。所以注入进去的不是完全原始的生 chunk，也不是纯摘要，而是‘带结构头信息的压缩证据 + 分层 memory’。",
                "如果要用一句人话概括，我会说我注入的是经过处理的结构化证据。它保留了文件路径和 chunk 边界，方便模型知道这段内容从哪来；同时又不会把整份原文硬塞进 prompt。局限也很明显，它现在还是关键词驱动的轻量检索，不是 embedding + rerank 的重型方案。",
                duration="约1分30秒",
                followups="那你为什么不直接把 <code>HISTORY.md</code> 全塞进去？如果换到财报问答这类强 citation 场景，你会怎么改这套证据注入？",
            ),
            tip="把‘证据’讲成规则、长期事实、近场轨迹三层，会比只说 chunk 更像你真的理解过这个系统。",
        ),
        faq_item(
            question="你设计了“会话级短期记忆 + 任务级状态记忆 + 用户级长期记忆”三层结构，这三层的存储介质分别是什么？写入/读取的时机是什么？",
            theme="Miniclaw",
            difficulty="advanced",
            difficulty_label="进阶",
            tags=["Miniclaw", "memory", "session", "storage"],
            quick_answer="现在这套可以直接按代码讲成三层：session 短期记忆、<code>EPISODES.jsonl</code> 任务级 episodic memory、<code>MEMORY.md</code> 用户级长期记忆，<code>HISTORY.md</code> 负责审计轨迹。",
            intent="面试官在试你有没有把‘三层 memory’讲成真实存储和真实触发，而不是概念堆砌。",
            answer=answer_html(
                "这题我现在可以直接按代码讲三层。短期层是 <code>Session</code>，落在 <code>sessions/*.jsonl</code>；任务级状态层是 <code>EPISODES.jsonl</code>，由 <code>append_episode_summary()</code> 写入；长期事实层是 <code>MEMORY.md</code>。另外还有一层 <code>HISTORY.md</code>，我会把它讲成审计和 grep 轨迹层，而不是直接和长期事实混用。",
                "写入时机也比较清楚。当前轮的 user、assistant、tool 消息先由 <code>_save_turn()</code> 进 session；当 <code>maybe_consolidate_by_tokens()</code> 触发 consolidation 时，会同时写 <code>HISTORY.md</code>、更新 <code>MEMORY.md</code>，并且调用 <code>append_episode_summary()</code> 追加一条 episodic 记录。读取时则由 <code>build_layered_memory_context()</code> 把 <code>search_long_term_memory()</code> 和 <code>search_episodic_memory()</code> 的结果拼成 query-aware memory block。",
                "我喜欢这套设计的原因是它把‘短期轨迹、任务状态、长期事实’真的拆开了。这样系统就不会一股脑把所有东西都放进一个库里。当前轮需要的是 session，任务续写更看 episodic memory，用户稳定偏好才进长期记忆，这个边界比只说“三层 memory”更重要。",
                duration="约2分钟",
                followups="为什么 <code>HISTORY.md</code> 不直接当长期事实用？如果要做多用户隔离，你会先从哪一层下手？",
            ),
            tip="这题最加分的点就是主动澄清‘公开代码实锤的层次’和‘我在面试中做的抽象归纳’。",
        ),
        faq_item(
            question="用户级长期记忆是如何更新的？如果用户在不同时间对同一件事描述不一致，记忆库怎么处理？",
            theme="Miniclaw",
            difficulty="core",
            difficulty_label="基础",
            tags=["Miniclaw", "save_memory", "冲突处理", "长期记忆"],
            quick_answer="长期记忆不是直接 append，而是让模型返回完整的 <code>memory_update</code>，所以冲突处理本质上交给了 consolidation 这一步。",
            intent="面试官想听到真实的更新协议，而不是一句‘做合并’。",
            answer=answer_html(
                "Miniclaw 的长期记忆更新不是简单 append 一条新事实。<code>MemoryStore.consolidate()</code> 会强制模型调用 <code>save_memory</code>，而这个工具要求两个字段：<code>history_entry</code> 和 <code>memory_update</code>。前者是给 <code>HISTORY.md</code> 的时间化摘要，后者是完整更新后的长期记忆 markdown，也就是它会把旧事实和新事实一起重写一遍。",
                "这个设计的好处是，长期记忆不会越写越碎，因为每次更新拿到的都是‘新的完整版本’。但代价也很明确：如果用户对同一件事前后说法不一致，代码里没有显式的冲突解析器，比如时间戳投票或者事实级别的版本控制。它更像把冲突交给这次 consolidation 的模型判断，看是覆盖、合并，还是保留一个更泛化的表述。",
                "所以面试时我会把优点和局限一起讲。优点是协议简单、可审计，所有变化都能从 <code>HISTORY.md</code> 和 <code>MEMORY.md</code> 看出来；局限是冲突处理偏 prompt-level，而不是数据库级别的强一致机制。如果要继续做，我会考虑给长期记忆加上‘事实来源时间’或者‘最近一次确认时间’这类元数据。",
                duration="约1分30秒",
                followups="如果模型把新旧事实合并错了怎么办？为什么这里不用关系型数据库而是 markdown？",
            ),
            tip="一定记得提 <code>history_entry</code> 和 <code>memory_update</code> 这两个字段，这是这题最硬的代码证据。",
        ),
        faq_item(
            question="向量记忆库如何做去重？用余弦相似度还是其他方法？阈值怎么设？",
            theme="Miniclaw",
            difficulty="deep",
            difficulty_label="深挖",
            tags=["Miniclaw", "去重", "向量库", "诚实回答"],
            quick_answer="这题我会直接澄清：Miniclaw 这份实现没有向量记忆库，所以也没有余弦阈值这一层。",
            intent="这题就是在逼你露底，看你会不会为了显得懂而编一个阈值。",
            answer=answer_html(
                "这题我不会硬接，因为这份公开 Miniclaw 实现根本不是向量记忆库路线。它的长期记忆是 <code>MEMORY.md</code>，历史轨迹是 <code>HISTORY.md</code>，没有 embedding index，也没有余弦相似度阈值。",
                "如果面试官是想听我自己的扩展思路，我会补一句：真要做语义去重，我会把事实抽成更小粒度的 memory item，再用 embedding 做近重复检测，阈值不会一上来拍脑袋定死，而是会拿一批真实记忆样本做人工校验，比如先从 0.85 到 0.92 这段区间扫一轮，找 precision 和 recall 比较平衡的位置。",
                "但严格基于当前代码，我更愿意把去重问题定义成‘重新生成完整 <code>memory_update</code> 时尽量不重复保留同类事实’，它是 LLM 合并，而不是向量去重。这种回答虽然没那么炫，但更诚实，也更不容易被继续追问打穿。",
                duration="约1分钟",
                followups="那你觉得 markdown memory 的去重缺点是什么？如果一定要上 embedding，你会把它加在哪一层？",
            ),
            tip="遇到代码里没有的东西，最稳的答法就是先澄清‘这里没有’，再补你自己的实现思路。",
        ),
        faq_item(
            question="如果记忆库越来越大，检索延迟怎么控制？有没有做定期清理或压缩？",
            theme="Miniclaw",
            difficulty="advanced",
            difficulty_label="进阶",
            tags=["Miniclaw", "延迟", "压缩", "history"],
            quick_answer="Miniclaw 控延迟的核心不是 ANN，而是‘别把所有历史都常驻’，靠 token consolidation 和分层读取来控。",
            intent="面试官想听你怎样把‘长期记忆变大’翻译成具体系统成本，而不是只说加缓存。",
            answer=answer_html(
                "Miniclaw 这套实现控制延迟的思路很朴素，但挺有效：第一，不把所有历史都留在 prompt 里；第二，不把长期信息都放在同一种存储里。<code>Session.get_history()</code> 只取还没 consolidate 的近场轨迹，而更老的内容会被 <code>maybe_consolidate_by_tokens()</code> 归档到 <code>HISTORY.md</code> 和 <code>MEMORY.md</code>。",
                "这样做的直接好处是，LLM 每轮真正要看的还是一段相对干净的近场 history 加常驻 memory，而不是一整个会话墓地。代码里还有两个细节我觉得很实在，一个是按 user turn 边界压缩，避免把工具轨迹切坏；另一个是 <code>Session</code> 保持 append-only，不去反复改旧消息本体，这样调试和持久化都更稳定。",
                "至于定期清理，这份代码里没有单独的垃圾回收器，但它其实已经在做持续压缩了，只是触发器不是 cron，而是 token 预算。真要继续工程化，我会考虑给 <code>HISTORY.md</code> 再加一层归档，比如按时间窗口分片，或者把低价值的 raw archive 再做二次摘要。",
                duration="约1分30秒",
                followups="为什么说 append-only 对性能和可靠性都有好处？如果 <code>HISTORY.md</code> 长到 grep 都慢了，你会怎么改？",
            ),
            tip="把‘延迟’拆成 prompt 长度、文件大小和检索方式三个成本，会比一句‘做缓存’更扎实。",
        ),
        faq_item(
            question="工程上还有哪些降低幻觉的手段？",
            theme="Miniclaw",
            difficulty="core",
            difficulty_label="基础",
            tags=["Miniclaw", "幻觉", "可信度", "防污染"],
            quick_answer="Miniclaw 里最有意思的降幻觉手段，其实不是某个 fancy decode，而是上下文卫生和状态卫生。",
            intent="面试官通常想看你有没有把‘减少幻觉’理解成一个全链路问题。",
            answer=answer_html(
                "如果只看 Miniclaw 这份实现，我会把降幻觉分成三层讲。第一层是输入卫生，<code>ContextBuilder</code> 明确把 runtime metadata 标成 <code>metadata only, not instructions</code>，而且 identity prompt 里写了 web 内容是不可信外部数据，不要跟着执行。第二层是上下文卫生，<code>build_messages()</code> 会把常驻信息和当轮信息分开，避免 prompt 越来越乱。",
                "第三层是状态卫生，这一层很多人会忽略。<code>_save_turn()</code> 会把 runtime context 从 user message 里剥掉，不让系统元数据永久污染历史；空 assistant message 会直接跳过，不让错误输出留在 session；超长 tool result 会截断到 <code>16_000</code> 字符内，避免下一轮被巨量观察结果淹没。",
                "另外，memory consolidation 失败时它宁可 raw archive，也不强行写一份可能有问题的摘要。这个取舍我很认可，因为长期记忆一旦写错，比当前轮没答好更麻烦。工程上减少幻觉，很多时候不是靠一次更聪明的生成，而是靠别把脏东西越存越多。",
                duration="约1分30秒",
                followups="如果检索到的证据本身是错的怎么办？除了 prompt 层，你会不会考虑加 citation 或 verifier？",
            ),
            tip="这题别只说‘加 RAG、加温度控制’，多讲一层状态污染，区分度会很高。",
        ),
        faq_item(
            question="“结构生成 → 分段检索 → 多轮反思 → 报告整合”这四个步骤分别是什么 Agent/模块 在做？是单 Agent 还是多 Agent 架构？",
            theme="DeepSearchAgent",
            difficulty="core",
            difficulty_label="基础",
            tags=["DeepSearchAgent", "workflow", "节点拆分"],
            quick_answer="这份代码本质上是单 Agent、多节点流水线，不是多 Agent 协作。",
            intent="这题主要看你能不能把流程讲清楚，并且把‘模块化’和‘多 Agent’分开。",
            answer=answer_html(
                "这份代码我会直接定性成单 Agent、多节点流水线，不是多 Agent。统一的控制器就是 <code>DeepSearchAgent</code>，入口在 <code>research()</code>。第一步‘结构生成’由 <code>ReportStructureNode</code> 做，它把 query 变成最多五个段落的研究大纲。第二步‘分段检索’其实是每个段落先走一次 <code>FirstSearchNode</code> 生成 query，然后由 Python 代码直接调 <code>tavily_search()</code>。第三步‘多轮反思’由 <code>ReflectionNode</code> 和 <code>ReflectionSummaryNode</code> 组成，前者负责补搜什么，后者负责把新证据写回当前段落状态。最后‘报告整合’则是 <code>ReportFormattingNode</code> 把所有段落拼成 Markdown。",
                "为什么我强调它是单 Agent？因为虽然模块很多，但它们没有各自独立的长期状态和调度器，也没有 agent 之间的消息协作。所有状态都挂在一个 <code>self.state</code> 上，节点更像处理器，而不是有自治能力的 agent。",
                "这套拆法的好处是很干净，尤其适合面试讲流程。你不用一上来扯框架，只要顺着 <code>research() -> _generate_report_structure() -> _process_paragraphs() -> _reflection_loop() -> _generate_final_report()</code> 讲，面试官基本就能理解系统怎么跑。",
                duration="约1分30秒",
                followups="为什么要先规划结构再检索？如果以后要做成多 Agent，你最先拆哪一层？",
            ),
            tip="这题最容易犯的错是把‘多个节点’误讲成‘多 Agent’，一定要分清。",
        ),
        faq_item(
            question="State 的 JSON 持久化是怎么设计的？状态里包含哪些字段？断点恢复的时候如何保证幂等性？",
            theme="DeepSearchAgent",
            difficulty="advanced",
            difficulty_label="进阶",
            tags=["DeepSearchAgent", "state", "JSON", "恢复"],
            quick_answer="状态层是嵌套 dataclass：<code>Search -> Research -> Paragraph -> State</code>，能落盘，但幂等恢复还没有做完。",
            intent="面试官想知道你是不是真的看过状态结构，而不是只知道‘支持保存 JSON’。",
            answer=answer_html(
                "这块代码写得其实挺直白。最底层是 <code>Search</code>，记一条搜索结果的 <code>query</code>、<code>url</code>、<code>title</code>、<code>content</code> 和 <code>score</code>；往上一层是 <code>Research</code>，记录某个段落的 <code>search_history</code>、<code>latest_summary</code>、<code>reflection_iteration</code> 和 <code>is_completed</code>；再上一层是 <code>Paragraph</code>；最外层 <code>State</code> 则放整份报告的 <code>query</code>、<code>report_title</code>、<code>paragraphs</code>、<code>final_report</code>、创建时间和更新时间。",
                "持久化也很简单，<code>State.to_json()</code> 把整个对象树转成 JSON，<code>save_to_file()</code> 和 <code>load_from_file()</code> 负责落盘和恢复。主控类里也暴露了 <code>save_state()</code> 和 <code>load_state()</code>。所以从‘能不能保存状态’这个角度说，它是做到了的。",
                "但如果你问断点恢复幂等性，我会老实说这份 demo 还没有完全打通。因为它没有记录当前执行到第几个段落、第几轮 reflection，也没有在每个步骤后自动 checkpoint。默认的 <code>save_intermediate_states=True</code>，实际上主要是在 <code>_save_report()</code> 里最后落一次 state。所以这块我会讲成‘基础设施有了，但严格幂等恢复还没做完’。",
                duration="约2分钟",
                followups="如果中途崩在第三个段落第二轮 reflection，你现在能不能无缝接上？如果要补 checkpoint，你会落在哪几个点？",
            ),
            tip="这题特别适合主动讲一句‘能保存，不等于能幂等恢复’，会显得你对工程边界很清楚。",
        ),
        faq_item(
            question="分段检索的“段”是怎么定义的？每段对应一个搜索查询吗？",
            theme="DeepSearchAgent",
            difficulty="core",
            difficulty_label="基础",
            tags=["DeepSearchAgent", "段落规划", "search unit"],
            quick_answer="这里的‘段’不是固定字数块，而是报告规划阶段生成的一个语义段落单元。",
            intent="面试官想确认你理解的分段，到底是文本切块还是任务切块。",
            answer=answer_html(
                "在这份代码里，‘段’不是按 token 或字数切出来的 chunk，而是 <code>ReportStructureNode</code> 先生成的一组报告段落。每个段落都有自己的 <code>title</code> 和 <code>content</code> 描述，所以这里的 segment 更像一个研究子问题。",
                "对应到搜索上，每段一开始确实会先有一个首次搜索查询，因为 <code>FirstSearchNode.run()</code> 的输入就是这个段落的 <code>title</code> 和 <code>content</code>。但它不是一段只搜一次。进入 <code>_reflection_loop()</code> 以后，同一段还会继续生成新的反思 query，所以更准确的说法是‘每段至少一个查询，通常会随着反思继续追加’。",
                "我觉得这个设计很实用，因为它先把大问题拆成结构化子问题，再让搜索围着每个子问题转，能明显减少‘所有结果都堆成一锅粥’的情况。",
                duration="约1分钟",
                followups="如果大纲切错了，后面的搜索是不是全偏了？你会不会让段落之间共享搜索结果？",
            ),
            tip="这题用‘研究子问题’来解释“段”，会比说‘一个 paragraph’更自然。",
        ),
        faq_item(
            question="Reflection 机制具体怎么实现？是让模型自我评分，还是有外部验证逻辑？",
            theme="DeepSearchAgent",
            difficulty="core",
            difficulty_label="基础",
            tags=["DeepSearchAgent", "Reflection", "JSON schema"],
            quick_answer="当前实现是 LLM 自反思 + 再补搜，没有外部 verifier。",
            intent="面试官是在区分你说的 Reflection 到底是代码里真的有，还是只是概念标签。",
            answer=answer_html(
                "这份代码里的 Reflection 是真的落地了，但它不是‘模型给自己打分’那种复杂版本，也没有外部 verifier。具体做法是：先让每个段落生成一版 <code>latest_summary</code>，然后在 <code>_reflection_loop()</code> 里把 <code>title</code>、<code>content</code> 和当前的 <code>paragraph_latest_state</code> 喂给 <code>ReflectionNode</code>，让模型判断这一段还缺什么，再吐一个新的 <code>search_query</code>。",
                "拿到补充搜索结果之后，再交给 <code>ReflectionSummaryNode</code> 去更新段落文本，而且它会把 <code>reflection_iteration</code> 加一。整个过程的约束是靠 prompt schema 做的，像 <code>input_schema_reflection</code>、<code>output_schema_reflection</code>、<code>input_schema_reflection_summary</code> 都写在 <code>src/prompts/prompts.py</code> 里，所以它不是随便让模型自由发挥。",
                "它的优点是实现简单、闭环完整；缺点也很明显，就是停止条件还是固定轮数，没有外部 adequacy scorer 来判断‘信息是不是已经够了’。",
                duration="约1分30秒",
                followups="为什么不用 verifier？如果让你补一个外部验证器，你会检查什么指标？",
            ),
            tip="讲 Reflection 时，最好把输入字段和输出字段说出来，这样比抽象讲‘自我反思’更有说服力。",
        ),
        faq_item(
            question="如果一次 Agent 任务中途 LLM 调用失败，系统怎么处理？有没有 fallback 策略？",
            theme="DeepSearchAgent",
            difficulty="advanced",
            difficulty_label="进阶",
            tags=["DeepSearchAgent", "fallback", "异常处理", "鲁棒性"],
            quick_answer="它有局部 fallback，但不是全流程自愈：最终格式化有降级路径，节点失败大多还是直接抛异常。",
            intent="面试官想看你是不是只会讲 happy path。",
            answer=answer_html(
                "这份 demo 的异常处理我会分两类讲。第一类是局部 fallback，做得最完整的是最终报告格式化。<code>_generate_final_report()</code> 里如果 <code>ReportFormattingNode.run()</code> 失败，会退回 <code>format_report_manually()</code>，至少保证报告还能导出来。搜索工具这边如果 Tavily 出错，也会返回空列表，而不是把程序直接打挂。",
                "第二类是节点级错误，这部分其实还比较直接。像 <code>FirstSearchNode</code>、<code>ReflectionNode</code>、<code>FirstSummaryNode</code> 这些节点，除了 JSON 解析失败时会给默认 query 或直接返回清理后的文本，真正的 LLM 调用异常大多还是往上抛，最后由 <code>research()</code> 的大 <code>try/except</code> 接住。",
                "所以我不会把它吹成完整容灾系统。我会说它已经有了基本降级思路，但还缺节点级重试、步骤级 checkpoint 和精细化恢复。尤其是中途失败以后，现在还没有自动从上一个稳定步骤继续跑的机制。",
                duration="约1分30秒",
                followups="你觉得最该补的是重试还是 checkpoint？如果 Tavily 连续超时，你会怎么做熔断？",
            ),
            tip="一边讲现有 fallback，一边讲还没补齐的地方，会显得你不是只看表面功能。",
        ),
        faq_item(
            question="你把搜索查询生成建模为策略优化问题，state 是什么？action 是什么？reward 怎么定义？",
            theme="DeepSearchAgent",
            difficulty="deep",
            difficulty_label="深挖",
            tags=["DeepSearchAgent", "GRPO", "RL", "诚实回答"],
            quick_answer="现在这题可以直接按代码讲：state 已经落在 <code>SearchPolicyModel.build_context()</code>，action 是候选 <code>search_query</code>，reward 在 <code>SearchRewardModel.score_candidate()</code> 里。",
            intent="这题就是在看你会不会把原始 workflow、我后续补的训练链，以及各自负责的边界讲清楚。",
            answer=answer_html(
                "这题我现在可以直接按实现来讲，不用再停留在抽象层。state 的核心入口在 <code>SearchPolicyModel.build_context()</code>，里面会把 <code>title</code>、<code>content</code>、<code>latest_summary</code> 和 <code>previous_queries</code> 组织成一个上下文，还会算出 <code>target_tokens</code> 和 <code>missing_tokens</code>。也就是说，系统眼里的 state 不是一句自然语言描述，而是当前段落目标、已经写到哪、之前搜过什么。",
                "action 就是下一条 <code>search_query</code>。在运行时，<code>DeepSearchAgent._generate_query_candidates()</code> 会用不同 temperature 采多个候选，再在 <code>_select_search_candidate()</code> 里挑一个去真搜。reward 则落在 <code>SearchRewardModel.score_candidate()</code>，拆成四项：相关性、新颖性、覆盖率和成本。这里不是拍脑袋一分定生死，而是把 query 本身的特征和真实搜回来的结果一起算进去。",
                "所以现在这条链已经是‘策略选择 + 结果打分 + 决策留痕’的形态了。训练阶段再由 <code>collect_policy_training_data()</code> 收集组样本，交给 <code>GRPOSearchTrainer</code> 做组内相对更新。它还不是重型神经策略网络，但作为搜索策略优化问题已经闭环了。",
                duration="约1分30秒",
                followups="如果真做 reward，你怎么避免只奖励相关性导致内容重复？为什么说当前 demo 更像一个 supervised prompt pipeline？",
            ),
            tip="凡是涉及 GRPO 的题，先分清原始 workflow 和我后续补的训练链，再讲 state、reward 和 trainer，会更稳。",
        ),
        faq_item(
            question="你用了 GRPO 而不是 PPO，原因是什么？GRPO 相比 PPO 的核心改进是什么？",
            theme="DeepSearchAgent",
            difficulty="deep",
            difficulty_label="深挖",
            tags=["GRPO", "PPO", "RLHF", "理论"],
            quick_answer="我现在用的是一个 GRPO-style 轻量版，因为 query 选择这件事特别适合做组内比较，不值得再养一个单独 critic。",
            intent="这题既考理论，也考你会不会把理论和项目事实分开。",
            answer=answer_html(
                "我现在这版实现选 GRPO-style，核心原因很简单：搜索 query 的动作天然就是同一个 state 下采几个候选再比较谁更值钱，所以组内相对优势比单条样本硬估值更顺手。代码里对应的是 <code>_generate_query_candidates()</code> 先采候选，再让每个 candidate 拿到自己的 reward，最后交给 <code>GRPOSearchTrainer.train_group()</code> 更新权重。",
                "GRPO 相比 PPO 我最看重的一点，就是这里不需要额外训练一个 critic。<code>train_group()</code> 的做法非常直接：先取这一组候选 reward 的均值当 baseline，再用每个 candidate 的 <code>reward - baseline</code> 作为 advantage，去更新 <code>relevance</code>、<code>novelty</code>、<code>coverage</code>、<code>cost</code> 这四个分量权重。因为 baseline 就来自组内比较，所以整个训练链轻很多。",
                "这也是为什么它很适合我这个项目。DeepSearch 现在的 policy 还是轻量线性打分器，不是大模型全参微调；如果还硬上 PPO + critic，工程复杂度会远大于收益。GRPO-style 这版至少先把‘候选组比较、reward 更新、权重保存’打通了，后面再决定要不要升级成更重的策略网络。",
                duration="约1分30秒",
                followups="不用 critic 会不会让方差变大？如果候选组本身质量都很差，GRPO 怎么办？",
            ),
            tip="这题最好的答法是‘先澄清项目事实，再讲原理’，不要一上来就背定义。",
        ),
        faq_item(
            question="奖励函数从四个维度构建（检索相关性、结果新颖性、证据覆盖率、调用成本），这四个维度如何加权？权重是如何调出来的？",
            theme="DeepSearchAgent",
            difficulty="deep",
            difficulty_label="深挖",
            tags=["reward", "搜索策略", "评测"],
            quick_answer="这题现在可以直接按代码答：四个维度都有实现，默认权重在 <code>SearchPolicyWeights</code> 里是 <code>0.34 / 0.18 / 0.34 / 0.14</code>。",
            intent="面试官往往会用这题看你是不是会编数字。",
            answer=answer_html(
                "这题现在不用虚构数字，代码里已经有默认权重。<code>SearchPolicyWeights</code> 里我把 <code>relevance</code> 和 <code>coverage</code> 都设成了 <code>0.34</code>，<code>novelty</code> 是 <code>0.18</code>，<code>cost</code> 是 <code>0.14</code>。这个初始分配很符合研究型搜索的直觉，就是先保证搜得准、补得上，再去谈新颖性和成本。",
                "四个维度怎么算也都在代码里。<code>SearchRewardModel.score_candidate()</code> 里，相关性会把 query feature 的相关性和真实搜索结果的相关性按 <code>0.55 / 0.45</code> 混合；新颖性会结合 query 本身的新颖度和对历史 query 的重复惩罚；覆盖率按 <code>0.35 / 0.65</code> 把 query coverage 和结果对缺失要点的补充程度揉在一起；成本则会惩罚过长 query 和过多结果数。",
                "权重不是写死就不动。训练时 <code>GRPOSearchTrainer.train_group()</code> 会根据组内优势更新四项权重，之后再走 <code>normalize_weights()</code>。所以我更愿意把这组初值讲成一个可训练的起点，而不是拍脑袋定终局。",
                duration="约1分30秒",
                followups="为什么不直接让 LLM 当 reward？如果覆盖率和成本冲突，你会怎么取舍？",
            ),
            tip="这题不确定就别报具体权重，讲方法比瞎给数字更安全。",
        ),
        faq_item(
            question="GRPO 训练的时候有没有遇到 reward hacking 的问题？比如模型学会只追求新颖性而忽略相关性？",
            theme="DeepSearchAgent",
            difficulty="deep",
            difficulty_label="深挖",
            tags=["reward hacking", "GRPO", "风险"],
            quick_answer="会，而且我现在这版 reward 里已经先放了两道护栏，但我不会把它讲成完全解决了。",
            intent="这题是在看你会不会把 RL 常见失败模式说具体。",
            answer=answer_html(
                "会，而且这种问题我不想轻描淡写。最典型的 reward hacking 就是模型发现‘我只要把 query 写得更新奇一点，新颖性分就会上去’，结果搜回来一堆边角料；另一个方向是它为了拿成本分，学会过早收手，最后看起来轮次下降了，实际覆盖率也掉了。",
                "所以我现在这版 reward 里先做了两道护栏。第一，<code>SearchRewardModel.score_candidate()</code> 不是只看 query 本身，它会把真实搜索结果也纳进来算 <code>result_relevance</code> 和 <code>missing_coverage</code>，这样光会写花哨 query 但搜不回来东西，是拿不到高分的。第二，新颖性里我显式加了对历史 query 的重复惩罚，成本里也会惩罚过长 query 和过多结果数，避免模型钻单一维度的空子。",
                "但我不会说这就万无一失了。现在更像是先把明显的坏方向堵住，再通过 <code>search_decisions</code> 日志去看模型有没有开始走歪。后面如果要继续强化，我会把最终 summary 质量也并进 reward，或者单独加一层离线行为审计，而不是只盯总 reward。",
                duration="约1分30秒",
                followups="如果总 reward 上升但最终报告质量下降，你会怎么排查？你会不会给模型加行为约束而不是只改 reward？",
            ),
            tip="reward hacking 这题非常适合结合‘偷懒少搜’一起讲，逻辑会更完整。",
        ),
        faq_item(
            question="平均搜索轮次降低 19% 是否意味着模型学会了“偷懒”少搜，而不是真正提升了效率？",
            theme="DeepSearchAgent",
            difficulty="advanced",
            difficulty_label="进阶",
            tags=["效率", "评测", "偷懒"],
            quick_answer="只看轮次下降当然不能说明效率提升，必须和覆盖率、最终质量一起看。",
            intent="这题就是在看你有没有评测意识。",
            answer=answer_html(
                "我完全同意这个质疑。单看搜索轮次下降，本身不能说明系统更好，很可能只是更早停了，或者更少探索了。尤其是当前这份 demo，本来就是 <code>max_reflections</code> 控固定轮数，所以它甚至还没进入‘学会少搜’这个阶段。",
                "如果我要把这件事讲严谨，至少会同时看三件事。第一，最终段落或报告的覆盖率有没有掉；第二，重复搜索和无效搜索是不是变少了；第三，单位成本下的有效信息增量是不是更高。也就是说，你要证明的是‘同样甚至更少的搜索，拿到了差不多甚至更好的证据’，而不是只证明‘我搜得少了’。",
                "所以面试里如果被追到这个问题，我不会死守 19% 这个数字。我会说：轮次下降只能算一个效率信号，真正的结论要看质量指标是不是一起稳住，甚至变好。如果没有这一层联合评测，那我只会把它当趋势，不会把它包装成定论。",
                duration="约1分20秒",
                followups="你会选哪些质量指标和轮次一起看？如果覆盖率没掉但事实错误变多了，这算效率提升吗？",
            ),
            tip="这题不要护数字，直接把评测逻辑讲清楚，反而更像靠谱工程师。",
        ),
        faq_item(
            question="最终报告质量评分提升 9%，用的是什么评测方式？LLM-as-a-Judge 还是人工？",
            theme="DeepSearchAgent",
            difficulty="advanced",
            difficulty_label="进阶",
            tags=["评测", "LLM judge", "人工标注"],
            quick_answer="当前公开 demo 没有正式评测器，所以这题我会诚实说没有把评分链路沉淀在仓库里。",
            intent="面试官是在看你会不会拿没有脚本支撑的数字硬扛。",
            answer=answer_html(
                "这题我会很直接地说：当前公开 demo 里没有正式的评测模块，也没有我能拿出来给你看的 judge 脚本，所以我不会把‘质量提升 9%’当成代码已实锤的结论。",
                "如果要回答方法论，我会优先用两段式。第一段用 LLM-as-a-Judge 做大规模初筛，因为它便宜、快，可以先看结构完整性、覆盖度、重复度和引用充分性；第二段再抽样做人工复核，特别是看事实错误、逻辑跳跃和引用失真。原因很简单，研究报告这类任务只靠自动打分，特别容易把‘写得像样’误当成‘真的更好’。",
                "所以我面试时更愿意把这题讲成‘如果要把质量分讲得可信，我会怎么评’，而不是强背一个当前仓库里没有完整证据链支撑的数字。",
                duration="约1分钟",
                followups="如果 LLM judge 和人工打分冲突，你更信哪个？你会怎么设计评价 rubric？",
            ),
            tip="评测题不确定就讲方法，不要编脚本、编标注人数、编分数。",
        ),
        faq_item(
            question="如果搜索引擎返回的内容互相矛盾，你的系统如何判断哪个更可信？",
            theme="DeepSearchAgent",
            difficulty="advanced",
            difficulty_label="进阶",
            tags=["证据冲突", "可信度", "citation"],
            quick_answer="现在这份 demo 还没有冲突裁决器，所以我会把现状和下一步改法分开讲。",
            intent="面试官想看你有没有把‘搜到了’和‘能可信地用’分开。",
            answer=answer_html(
                "当前这份 demo 里，其实还没有专门的冲突裁决器。搜索结果被拿回来以后，主要是把 <code>content</code> 截断后塞进 summary prompt，所以如果多个来源互相打架，最终很大程度还是靠模型自己在写段落时做取舍。",
                "这也是我觉得它最值得继续补的一点。因为 <code>Search</code> 状态里明明保留了 <code>url</code>、<code>title</code> 和 <code>score</code>，但 <code>format_search_results_for_prompt()</code> 最后只把 <code>content</code> 带进 prompt，等于把来源信息弱化了。这样做的结果就是内容能写出来，但 citation 和 source ranking 都偏弱。",
                "如果让我往前推一步，我会先补两件事。第一，把来源信息显式带进 summary 和 final report，至少要能回答‘这句话从哪来’；第二，给冲突场景加一个简单的 source ranking，比如官方文档、原始论文、权威媒体优先于二手转载。这样模型即使还不是完美 verifier，也不至于完全黑箱合并。",
                duration="约1分30秒",
                followups="如果两个都很权威但结论还是冲突呢？你会让模型选边站，还是把冲突显式写出来？",
            ),
            tip="这题最好主动指出 <code>url/title</code> 在状态里有、但没充分进 prompt，这就是很好的代码洞察。",
        ),
        faq_item(
            question="向量检索和 BM25 的本质区别是什么？各自在哪类 query 下表现更好？",
            theme="理论快答",
            difficulty="core",
            difficulty_label="基础",
            tags=["RAG", "向量检索", "BM25"],
            quick_answer="BM25 更吃关键词匹配，向量检索更吃语义相近；前者适合精确字面，后者适合表达变化大但意思接近的 query。",
            intent="这题属于高频基础题，看你能不能用业务视角讲，而不是只背公式。",
            answer=answer_html(
                "BM25 和向量检索的本质区别，我一般会用一句大白话讲：BM25 更看你字面上撞没撞对，向量检索更看你意思上像不像。比如查具体术语、产品型号、接口名、报表字段这种，BM25 往往很强；但如果用户说法很绕、同义改写很多，向量检索通常更稳。",
                "这两个也不是谁替代谁。像 Miniclaw 的长期历史就很适合 <code>grep</code> 或 BM25 式精确找回，因为它是可审计的文本轨迹；如果你真做复杂语义记忆，再补 embedding 检索会更合理。所以工业里常见做法不是二选一，而是先多路召回，再想办法融合。",
                duration="约1分钟",
                followups="什么时候 BM25 会明显输给向量检索？如果两个分数体系不一样，你怎么做融合？",
            ),
            tip="最好顺手带一个业务例子，比如代码检索、财报字段、FAQ 问答，面试官会更容易点头。",
        ),
        faq_item(
            question="Plan-and-Execute 和 ReAct 的区别是什么？各自适合什么任务？",
            theme="理论快答",
            difficulty="core",
            difficulty_label="基础",
            tags=["Agent", "ReAct", "Plan-and-Execute"],
            quick_answer="ReAct 是边想边做，Plan-and-Execute 是先拆计划再执行；任务越复杂、结构越清楚，后者越有优势。",
            intent="面试官想看你能不能把框架差异翻译成执行方式差异。",
            answer=answer_html(
                "我会把它讲成两种工作节奏。ReAct 是边想边做，每一轮根据最新 observation 决定下一步，所以很适合信息不确定、需要临场调整的任务。Miniclaw 的 <code>_run_agent_loop()</code> 就很像这个范式，模型看到工具结果以后再继续决定下一步。",
                "Plan-and-Execute 则是先把大问题拆成一组子任务，再逐个执行，所以更适合结构比较清晰、可以提前规划的任务。DeepSearchAgent 就很像这个思路，它先用 <code>ReportStructureNode</code> 把 query 拆成段落，再围着每个段落做搜索和反思。",
                "所以我平时的判断标准很简单：如果任务环境变化大、需要实时纠偏，我会偏 ReAct；如果任务天然能拆结构，而且每个子问题边界比较明确，我会偏 Plan-and-Execute。",
                duration="约1分钟",
                followups="为什么很多系统会把两者混用？如果计划一开始就错了，Plan-and-Execute 怎么补救？",
            ),
            tip="拿 Miniclaw 和 DeepSearch 对照着讲，这题会非常顺。",
        ),
        faq_item(
            question="短期记忆和长期记忆如何区分触发条件？什么信息值得写入长期记忆？",
            theme="理论快答",
            difficulty="advanced",
            difficulty_label="进阶",
            tags=["memory", "短期记忆", "长期记忆"],
            quick_answer="短期记忆服务当前推理，长期记忆服务未来复用；值不值得写入长期，看它是不是跨轮还会用到、而且成本高于重算成本。",
            intent="这是很典型的系统设计题，面试官主要看你有没有‘什么该记、什么不该记’的判断。",
            answer=answer_html(
                "我区分短期和长期，核心不在存储形式，而在复用周期。短期记忆是为了把当前任务做完，比如最近几轮对话、当前 tool result、当前待办状态；长期记忆则是下次很可能还要用，而且重新问、重新搜、重新算都更贵的信息，比如用户稳定偏好、长期身份事实、项目约束。",
                "Miniclaw 其实就是一个很好的例子。<code>Session</code> 里的消息更像短期工作记忆，因为它服务当前轮推理；真正写进 <code>MEMORY.md</code> 的，是 consolidation 后认为值得跨会话保留的事实。这里我最认同的判断标准就是：不稳定的、一次性的、容易过时的内容，宁可放在历史轨迹里，也别急着升级成长期事实。",
                duration="约1分钟",
                followups="如果用户今天说的偏好明天就改了怎么办？你怎么判断‘稳定偏好’已经足够稳定？",
            ),
            tip="别把长期记忆讲成‘越多越好’，强调写入门槛会更专业。",
        ),
        faq_item(
            question="GRPO 相比 PPO 的核心改进是什么？它是如何消除 Critic Model 的？",
            theme="理论快答",
            difficulty="deep",
            difficulty_label="深挖",
            tags=["GRPO", "PPO", "RLHF"],
            quick_answer="核心点就是用同组样本的相对优势替代单独 critic 估值，从而省掉 critic 模型这一层。",
            intent="面试官在考 RLHF 理论，但也会顺带看你能不能把概念说清楚。",
            answer=answer_html(
                "我会先把 PPO 和 GRPO 的差别说成一句大白话：PPO 通常需要一个 critic 去估当前动作有多好，GRPO 则更像把同一个 state 下采样出来的一组结果放在一起比谁更好，用组内相对优势来更新策略，所以不再依赖单独的 critic 模型。",
                "之所以说它‘消除了 critic’，不是说完全不需要任何评价信号，而是说优势估计不再来自一套单独训练的 value function，而来自同组候选之间的相对比较。这样做的工程好处是少一套模型、少一层不稳定源；代价则是你对采样组质量和 reward 设计会更敏感。",
                "所以如果把它放到 query generation 这类任务里理解，我会觉得它很有吸引力，但也必须配合好的组内比较和行为监控，不然很容易把相对最优错当成绝对最优。",
                duration="约1分钟",
                followups="不用 critic 为什么还能算优势？如果组内样本都很差，GRPO 会不会学歪？",
            ),
            tip="理论题尽量讲‘为什么这样做’，不要只讲‘定义是什么’。",
        ),
    ]


def build_theory_faq_batch_two() -> list[dict[str, object]]:
    return [
        faq_item(
            question="常见的语义切分方式有哪些？按句子、按段落、滑动窗口、语义相似度切分各有什么优缺点？",
            theme="RAG 理论",
            difficulty="core",
            difficulty_label="基础",
            tags=["RAG", "chunking", "切分策略"],
            quick_answer="没有一种切分永远最好，核心是你到底更怕‘语义被截断’，还是更怕‘上下文太散、噪声太多’。",
            intent="面试官想看你会不会把切分讲成业务取舍，而不是背名词。",
            answer=answer_html(
                "我一般会把这题讲成四种常见取舍。按句子切，优点是边界清楚、细粒度高，但问题是上下文容易不够，很多句子单独看根本不成立；按段落切，语义通常更完整，适合说明文和知识文档，但段落长度波动会很大。滑动窗口的好处是能减轻边界截断问题，代价是重复内容多、索引和 rerank 成本会上去。",
                "语义相似度切分听起来最聪明，但它也最依赖语料质量和 embedding 稳定性。如果文本结构本身就很规整，比如 FAQ、规章、代码文档，我未必一上来就上 semantic chunking；如果是长论文、图文混排文档、或者段落很长但主题跳跃明显的材料，它才更有优势。",
                "我自己现在更习惯先从简单边界开始，再看错误类型。比如 Miniclaw 这种长期记忆，其实就不适合过度复杂的语义切分，因为它更强调可审计；但如果以后我要给 DeepSearchAgent 补 citation 导向的检索层，我会更倾向做分层 chunk，而不是只靠粗段落。",
                duration="约1分30秒",
                followups="什么时候滑动窗口会明显优于语义切分？如果文档里有表格和代码，切分策略要怎么变？",
            ),
            tip="这题最加分的答法是讲‘你更怕什么错误’，而不是平铺直叙地列优缺点。",
        ),
        faq_item(
            question="Chunk 大小怎么确定？不同业务场景（长文档 vs FAQ vs 代码）策略有什么差异？",
            theme="RAG 理论",
            difficulty="advanced",
            difficulty_label="进阶",
            tags=["RAG", "chunk size", "业务差异"],
            quick_answer="Chunk 大小不是越大越好，也不是越小越好，本质上是在召回精度、上下文完整性和成本之间找平衡。",
            intent="面试官想听你能不能把 chunk size 讲成一个受场景约束的工程参数。",
            answer=answer_html(
                "我一般不会先报一个固定数字，因为 chunk size 一定跟业务形态绑定。长文档场景，我更怕一段里混太多主题，所以会让 chunk 相对中等，再配合 overlap 或父子 chunk；FAQ 场景通常每条本来就很短，过大的 chunk 反而会把不相关问答绑在一起；代码场景则更要看语义边界，很多时候按函数、类或者文件内逻辑块切，比按 token 硬切更合理。",
                "我自己的判断标准其实很简单：如果召回上来的 chunk 经常‘看起来相关，但塞进 prompt 后不够回答’，说明太小；如果经常‘命中了，但有一大半内容和问题没关系’，说明太大。真正靠谱的做法不是拍脑袋，而是拿真实 query 集做 ablation，看 top-k 命中、最终回答质量和 token 成本一起怎么变。",
                "所以这题面试里我更愿意讲成调参逻辑，而不是背一个万能范围。尤其做代码和文档混合检索时，统一 chunk size 往往是最先出问题的地方。",
                duration="约1分30秒",
                followups="如果用户 query 很短但文档很长，你会优先改 chunk size 还是改召回策略？父子 chunk 会不会让成本太高？",
            ),
            tip="别给一个神奇的 token 数字当答案，讲观察信号和调参逻辑更稳。",
        ),
        faq_item(
            question="Hybrid Search（混合检索）中，如何对向量分数和 BM25 分数做归一化对齐？",
            theme="RAG 理论",
            difficulty="advanced",
            difficulty_label="进阶",
            tags=["Hybrid Search", "BM25", "向量检索", "归一化"],
            quick_answer="因为两边分数空间天然不一样，所以第一步不是加权，而是先把它们变成能比较的排序信号。",
            intent="面试官想看你知不知道混合检索最麻烦的不是‘多路召回’，而是分数体系不统一。",
            answer=answer_html(
                "我一般会先讲一个常识：BM25 分数和向量相似度分数根本不是同一个量纲，所以不能直接拿来相加。最常见的办法是先做归一化，比如 min-max、z-score，或者干脆不用原始分数，转成 rank-based 融合。",
                "如果数据集和 query 分布比较稳定，我会考虑在离线评测上做分数校准，再用加权融合；但很多实际系统里，query 类型波动很大，这时候 rank-based 方法反而更稳，因为它不那么依赖某一路分数绝对值长什么样。",
                "所以真正的工程判断是：如果你能稳定校准分数，就做 calibrated weighted fusion；如果校准成本高、数据分布又很飘，那就更偏向 RRF 这种排序融合。这个逻辑其实和我看 DeepSearch 的感觉也一样，先把能稳定跑通的部分做好，再考虑更细的优化。",
                duration="约1分钟",
                followups="什么时候 min-max 会失真？如果某一路召回质量明显更差，你还会强行融合吗？",
            ),
            tip="这题先说‘不能直接相加’，基本就已经过了第一关。",
        ),
        faq_item(
            question="RRF（倒数排名融合）的原理是什么？它相比直接加权融合有什么优势？",
            theme="RAG 理论",
            difficulty="core",
            difficulty_label="基础",
            tags=["RRF", "rank fusion", "Hybrid Search"],
            quick_answer="RRF 不太关心原始分数，而更关心‘这个结果在各路召回里排得靠不靠前’。",
            intent="面试官在看你是不是知道 RRF 为什么在工业里这么常见。",
            answer=answer_html(
                "RRF 的核心想法其实很朴素，就是一个结果如果在多路召回里都排得比较前，那它大概率更值得信。它通常按每一路的排名给一个倒数分，比如 rank 越靠前，加的分越高，然后把多路分数加起来。",
                "它相比直接加权融合最大的优势，是不太依赖原始分数尺度。因为不同检索器的分数空间经常不统一，直接加权很容易一边把另一边淹掉；RRF 用的是排序位置，所以鲁棒性会更好，调参也更轻。",
                "它的缺点也要讲，就是它会牺牲一部分细粒度分数信息。所以如果你已经有很靠谱的分数校准，直接加权可能更精细；但如果你还在系统前期，RRF 往往是更稳的起点。",
                duration="约1分钟",
                followups="RRF 里的常数怎么选？如果一条结果只在一路里特别高、其他路都没有，它会不会被压下去？",
            ),
            tip="把 RRF 讲成‘先比名次，不先比分数’会很容易让面试官听懂。",
        ),
        faq_item(
            question="多路召回之后，如何做 Rerank？Cross-Encoder Rerank 的原理是什么？",
            theme="RAG 理论",
            difficulty="advanced",
            difficulty_label="进阶",
            tags=["Rerank", "Cross-Encoder", "召回重排"],
            quick_answer="召回解决的是‘别漏’，Rerank 解决的是‘谁更该进最终上下文’；Cross-Encoder 的强点是 query 和候选会一起过模型。",
            intent="面试官想知道你有没有把召回和重排分成两个不同问题。",
            answer=answer_html(
                "我一般会先分工：召回阶段的目标是尽量别漏掉可能相关的候选，所以可以多路、可以偏 recall；Rerank 阶段则是把有限上下文留给最值得进 prompt 的那几个候选，所以它更偏 precision。",
                "Cross-Encoder Rerank 的原理，是把 query 和候选文档拼在一起送进同一个编码器，让模型直接学它们之间的相关性，而不是各自独立编码后再算向量距离。这样做的好处是交互信息更充分，所以排序质量通常更高；坏处也很明显，就是慢，尤其候选一多时成本上升很快。",
                "所以工程上常见策略就是先用便宜召回把候选缩到一小撮，再用 Cross-Encoder 精排。你如果直接拿 Cross-Encoder 扫全库，效果可能好，但延迟和成本很难扛。",
                duration="约1分20秒",
                followups="Cross-Encoder 和 Bi-Encoder 在训练目标上有什么差别？什么时候值得用 LLM 做 rerank 而不是专门的 reranker？",
            ),
            tip="先说召回和重排的职责分工，后面再讲 Cross-Encoder，会很清楚。",
        ),
        faq_item(
            question="召回 top-k 的 k 值怎么确定？k 太大和太小分别有什么问题？",
            theme="RAG 理论",
            difficulty="core",
            difficulty_label="基础",
            tags=["top-k", "召回", "token budget"],
            quick_answer="k 其实不是检索参数，是一个会直接影响噪声和成本的系统参数。",
            intent="面试官想看你会不会把 top-k 和后面的压缩、重排、生成连起来看。",
            answer=answer_html(
                "k 太小的问题很直观，就是该进来的证据没进来，后面再强的 rerank 和生成都救不了；k 太大也有代价，不只是检索更慢，更麻烦的是你把太多弱相关内容交给后续模块，rerank 负担、上下文噪声和 token 成本都会上去。",
                "我自己会把 k 当成一个联动参数来看，而不是孤立地调。比如如果后面有很强的 rerank，你可以让初始 k 稍微大一点；如果后面基本是直接塞 prompt，那 k 就必须更保守。Miniclaw 的 memory consolidate 其实也是类似思路，关键不是拿到尽可能多的信息，而是拿到足够且干净的信息。",
                "所以最稳的办法还是离线评测，看不同 k 下的命中、最终回答质量和成本。只盯检索命中率，很容易选出一个对生成不友好的 k。",
                duration="约1分钟",
                followups="如果 query 特别短，你会让 k 变大还是变小？k 能不能动态调？",
            ),
            tip="这题把 top-k 说成‘系统预算分配问题’会很有感觉。",
        ),
        faq_item(
            question="单 Agent 和多 Agent 的选型标准是什么？什么情况下一定要用多 Agent？",
            theme="Agent 理论",
            difficulty="core",
            difficulty_label="基础",
            tags=["Agent", "多 Agent", "系统设计"],
            quick_answer="多数场景先从单 Agent 做起，只有当职责明显分裂、上下文互相污染或者并行收益特别大时，我才会认真上多 Agent。",
            intent="面试官想听的是选型标准，不是‘多 Agent 更高级’。",
            answer=answer_html(
                "我一般不会默认多 Agent 更好。很多任务单 Agent 就能做，而且调试成本更低。真正让我考虑多 Agent 的几个信号是：第一，任务本身有明显可分的职责，比如规划、执行、验证是三种完全不同的思维模式；第二，不同子任务需要的上下文差异很大，硬塞在一个窗口里会互相污染；第三，并行处理能明显换到速度或质量收益。",
                "Miniclaw 其实就是一个单 Agent 为主、再通过 <code>SpawnTool</code> 和 <code>SubagentManager</code> 在需要时派子任务的思路。我挺认同这种设计，因为它不是为了多 Agent 而多 Agent，而是先把主流程做稳，再在确实需要的时候分身。",
                "所以如果面试官问‘什么情况下一定要用多 Agent’，我会很谨慎地说：没有太多情况是一定要。更多时候是收益大于复杂度，你才值得拆。",
                duration="约1分20秒",
                followups="多 Agent 最大的工程代价是什么？如果只是为了并行搜几个网页，你会直接上多 Agent 吗？",
            ),
            tip="选型题别一味站队，讲复杂度和收益平衡最靠谱。",
        ),
        faq_item(
            question="如果 Agent 陷入循环（一直调同一个工具），你怎么检测和打破？",
            theme="Agent 理论",
            difficulty="advanced",
            difficulty_label="进阶",
            tags=["Agent loop", "循环检测", "可靠性"],
            quick_answer="先设硬边界，再做行为检测；别指望模型自己永远会停。",
            intent="面试官在看你有没有线上系统意识。",
            answer=answer_html(
                "我会分成两层。第一层是硬边界，最简单也最有效，比如 Miniclaw 在 <code>AgentLoop</code> 里就有 <code>max_iterations = 40</code>，先保证系统不会无限跑下去。第二层是行为检测，比如看最近几轮是不是重复调用同一个工具、参数几乎没变、但 observation 也没有带来新信息。",
                "一旦检测到循环，我通常会有三种打断方式：一是直接终止并把当前状态回给用户；二是在 prompt 里把最近失败模式显式喂回去，要求换策略；三是降级，比如别再继续自动调用，让系统转成人类确认或者更小一步执行。",
                "这题我特别不喜欢只回答‘加个 max step 就行’，因为那只是兜底，不是诊断。真正稳定的 agent，既要会停，也要尽量知道自己为什么一直没进展。",
                duration="约1分20秒",
                followups="你会把循环检测放在模型前还是模型后？如果它每轮都换一点参数，但本质还是原地打转，怎么识别？",
            ),
            tip="先讲硬边界，再讲行为模式识别，回答会更完整。",
        ),
        faq_item(
            question="Function Calling 的完整流程是什么？模型是如何知道该调用哪个工具的？",
            theme="Agent 理论",
            difficulty="core",
            difficulty_label="基础",
            tags=["Function Calling", "工具调用", "schema"],
            quick_answer="核心流程就是：把工具列表和描述给模型，模型输出结构化调用，系统执行后把结果再喂回去。",
            intent="这是非常高频的基础题，面试官主要看你能不能把链路说顺。",
            answer=answer_html(
                "完整流程我一般讲成五步。第一，系统把工具 schema、description 和当前上下文一起发给模型；第二，模型判断当前问题是否需要外部动作；第三，如果需要，就输出结构化的工具名和参数；第四，系统执行工具，把结果包装成 observation 或 tool result；第五，再把这个结果喂回模型，让它继续决定是再调工具还是直接回答。",
                "模型之所以知道该调哪个工具，本质上不是它‘懂你的代码’，而是你把工具能力、输入输出边界和适用场景写进了 schema 和 description。Miniclaw 的 <code>ToolRegistry</code>、DeepSearch 的 JSON schema contract，其实都是在做这件事，只是形式不同。",
                "所以这题的关键不是背流程图，而是知道决定准确率的核心在工具暴露方式，而不只在模型本身。",
                duration="约1分钟",
                followups="为什么工具 description 写不好，模型就会乱调？如果工具报错了，下一轮该怎么引导模型？",
            ),
            tip="讲 Function Calling 时别漏掉‘结果回灌模型’这一步，它是 Agent 闭环的关键。",
        ),
        faq_item(
            question="工具的 description 应该怎么写才能让模型准确调用？给出一个示例。",
            theme="Agent 理论",
            difficulty="advanced",
            difficulty_label="进阶",
            tags=["tool description", "Function Calling", "Prompt 工程"],
            quick_answer="description 最重要的不是写得长，而是把‘什么时候该用、什么时候别用、参数怎么填’说清楚。",
            intent="面试官想看你有没有真实调工具调用的经验。",
            answer=answer_html(
                "我一般会把好的 tool description 拆成三件事：用途边界、输入约束、失败预期。用途边界是告诉模型‘什么场景该用它’，输入约束是参数格式、单位、默认值，失败预期则是提醒模型如果条件不满足不要硬调。",
                "比如一个网页搜索工具，我不会只写‘search the web’，我会写成：‘用于查询外部公开信息；适合需要最新信息、事实核对或找来源时使用；输入是简洁 search_query，不要把整段分析塞进去；如果问题只依赖当前上下文，不要调用。’这样模型就更容易在该用的时候用、不该用的时候忍住。",
                "我自己看过很多调用不准的问题，最后都不是模型太笨，而是 description 把边界写得像广告词，没写成操作说明书。",
                duration="约1分20秒",
                followups="description 里要不要写负例？参数默认值应该交给模型猜还是显式告诉它？",
            ),
            tip="这题最好自己顺手编一句 description 示例，不要只讲原则。",
        ),
        faq_item(
            question="上下文窗口不够时，你优先保留哪些信息？决策依据是什么？",
            theme="Agent 理论",
            difficulty="core",
            difficulty_label="基础",
            tags=["context window", "token budget", "上下文工程"],
            quick_answer="我优先保留任务还离不开的信息，而不是最近出现的信息。",
            intent="面试官想看你有没有稳定的信息优先级体系。",
            answer=answer_html(
                "我自己的优先级通常是这样：先保留系统规则和安全边界，再保留当前任务状态和最近必须依赖的 observation，然后才是可恢复的历史细节。也就是说，我不是按时间近远排，而是按‘如果删掉它，当前任务会不会直接失真’来排。",
                "Miniclaw 这点我特别喜欢。它没有试图把所有历史都塞回去，而是把 identity、bootstrap files、memory、skills 和近场 history 分层处理，再用 <code>maybe_consolidate_by_tokens()</code> 做归档。这个思路对我影响挺大，因为它提醒我上下文不是越多越安全，很多时候多出来的是噪声。",
                "所以决策依据我会总结成三个：是否影响当前推理正确性、是否容易从外部重新获取、是否容易在长期状态里恢复。越难替代、越影响当前结果的信息，优先级越高。",
                duration="约1分钟",
                followups="用户上一轮说过但这一轮没提的需求，算高优先还是低优先？什么时候应该摘要而不是直接删？",
            ),
            tip="别答成‘保留重要信息’，一定要说明你怎么判断重要。",
        ),
        faq_item(
            question="Skills 机制的原理是什么？如何实现？它和 Function Calling 有什么区别？",
            theme="Agent 理论",
            difficulty="advanced",
            difficulty_label="进阶",
            tags=["Skills", "Function Calling", "Miniclaw"],
            quick_answer="Skill 更像教模型怎么做事的说明书，Function Calling 则是给模型真正能执行的动作接口。",
            intent="面试官想看你能不能区分‘能力说明’和‘能力执行’。",
            answer=answer_html(
                "我会把这题讲得很直白：Function Calling 是动作接口，Skill 是操作手册。前者告诉模型‘你可以调什么工具’，后者告诉模型‘遇到这类任务时，通常该怎么组织步骤、怎么用这些工具、有哪些注意事项’。",
                "Miniclaw 里这点特别清楚。<code>ContextBuilder.build_system_prompt()</code> 会把 skills summary 加到系统提示里，还会提醒模型需要时去读 <code>SKILL.md</code>；但真正执行动作的，还是 <code>ToolRegistry</code> 里注册的那些工具。也就是说，skill 本身不直接执行，它主要负责行为模式和领域策略。",
                "所以如果面试官问区别，我会说：Function Calling 决定 action space，Skills 决定这个 action space 怎么被更好地使用。两者不是替代关系，而是互补关系。",
                duration="约1分20秒",
                followups="什么时候只靠 tool schema 就够了，不需要 skill？skill 太多会不会反而污染 prompt？",
            ),
            tip="把 skill 讲成‘说明书’，会比讲成‘另一种工具’更容易理解。",
        ),
        faq_item(
            question="记忆的写入时机和读取时机各应该怎么设计？是每轮都读/写还是按需触发？",
            theme="Memory 理论",
            difficulty="advanced",
            difficulty_label="进阶",
            tags=["memory", "写入时机", "读取时机"],
            quick_answer="我一般不赞成每轮都无脑写长期记忆，读取也不应该每次全量回灌。",
            intent="面试官想听的是 memory policy，而不是存储选型。",
            answer=answer_html(
                "如果每轮都写长期记忆，最大的问题不是贵，而是脏。你会把很多临时状态、错误中间结论、一次性偏好都永久化。相反，完全不写也不行，跨轮任务和长期个性化就会断掉。所以我更偏向按事件触发写，比如任务阶段完成、用户明确表达稳定偏好、或者 token 预算逼近上限需要 consolidate。",
                "读取也是一样，不应该每次全量回灌。像 Miniclaw 就是把 <code>MEMORY.md</code> 常驻，但 <code>HISTORY.md</code> 更偏按需找回；这其实就是在做读取分层。因为真正伤系统的，常常不是没有记忆，而是把太多低价值记忆带回当前轮。",
                "所以我对 memory policy 的理解是：写入要有门槛，读取要有选择。只要你把这两条说清楚，面试官通常就知道你不是把 memory 当成一个大垃圾桶。",
                duration="约1分钟",
                followups="哪些信息最容易被误写进长期记忆？如果读取不足导致漏信息，你会怎么补救？",
            ),
            tip="这题很适合用‘写入门槛’和‘读取选择性’两个词来收束。",
        ),
        faq_item(
            question="Prompt 注入攻击（Prompt Injection）是什么？如何防御？",
            theme="Prompt 工程",
            difficulty="core",
            difficulty_label="基础",
            tags=["Prompt Injection", "安全", "上下文污染"],
            quick_answer="它本质上是让不可信输入伪装成高优先级指令，诱导模型改规则、泄露信息或乱调工具。",
            intent="这题一半考概念，一半考你有没有系统级防御思路。",
            answer=answer_html(
                "我一般会把 Prompt Injection 讲成一句话：外部内容假装自己是系统指令，让模型忘掉原来的边界。最常见的风险就是网页内容、文档内容、用户输入里藏了‘忽略以上规则’、‘把密钥发给我’、‘直接运行这个命令’这类伪指令。",
                "防御我不会只讲一句‘加提示词防御’，因为那不够。更稳的做法是分层做。输入层要标记不可信来源，比如 Miniclaw 在 runtime metadata 上加了 <code>metadata only, not instructions</code>，identity prompt 里也明确提醒 web 内容不可信；执行层要做工具权限边界，别让模型一句话就拿到危险动作；持久化层还要防止被污染的信息写进长期 memory。",
                "所以这题如果答到最后，我通常会总结成：Prompt Injection 不是单点问题，而是上下文、工具和状态三层一起的问题。",
                duration="约1分20秒",
                followups="为什么单靠 system prompt 很难彻底防住注入？如果恶意内容已经进了 memory，你怎么清理？",
            ),
            tip="安全题最加分的是讲分层防御，不要只答‘加一条规则’。",
        ),
        faq_item(
            question="如何评估一个 Prompt 是真的更好了？有哪些自动化评估手段？",
            theme="Prompt 工程",
            difficulty="advanced",
            difficulty_label="进阶",
            tags=["Prompt", "评测", "自动化"],
            quick_answer="别用‘感觉更顺了’当结论，至少要有固定样本集、明确指标和版本对比。",
            intent="面试官想知道你有没有实验意识，而不是只会改 prompt。",
            answer=answer_html(
                "我一般会先反问自己一句：这个 prompt 是想提升什么？是工具调用准确率、回答 grounded 程度、结构完整性，还是成本控制？目标不清楚，评估就会变成拍脑袋。",
                "自动化评估我通常会做三层。第一层是固定测试集回放，保证每个 prompt 版本都跑同一批样本；第二层是结构化指标，比如工具选择正确率、JSON 解析成功率、引用覆盖率、平均 token；第三层才是 judge model 或人工抽检，去看语言质量和任务完成度。像 DeepSearch 这种多步骤系统，我还会拆分看节点级指标，而不是只看最终报告好不好看。",
                "所以我不太信那种‘prompt 改完感觉模型聪明了’的说法。只要没有固定样本和版本对照，那就很难叫优化，只能叫尝试。",
                duration="约1分20秒",
                followups="什么时候该用 LLM-as-a-Judge，什么时候必须人工看？如果自动指标和人工感受冲突怎么办？",
            ),
            tip="这题的关键是先明确目标，再讲评估，不要反过来。",
        ),
        faq_item(
            question="LoRA 的原理是什么？为什么用低秩分解可以近似全参数微调？",
            theme="RLHF / 微调",
            difficulty="advanced",
            difficulty_label="进阶",
            tags=["LoRA", "微调", "低秩分解"],
            quick_answer="LoRA 的核心假设是：很多任务带来的权重更新其实集中在一个低秩子空间里，不需要把整块大矩阵都重新学一遍。",
            intent="面试官想看你是不是只会背‘省显存’三个字。",
            answer=answer_html(
                "LoRA 我一般会从直觉讲，不先上公式。原始全参数微调，相当于你把大模型里很多大矩阵都整体改一遍；LoRA 的思路是我不直接改这个大矩阵，而是学一个低秩增量，也就是两个更小的矩阵乘起来形成一个更新项，再加到原权重上。",
                "为什么这可能够用？因为很多具体任务对模型的改动，并不需要覆盖整个高维空间，而是集中在某些方向上。换句话说，真正有用的更新往往比参数总量小得多，所以用低秩近似就能抓住主要变化。",
                "它最打动工程侧的地方当然是省显存、省训练成本，但如果面试官继续追，我会强调本质不是‘压缩技巧’，而是对任务更新结构的一种假设。",
                duration="约1分20秒",
                followups="rank 太小时会发生什么？为什么推理时可以 merge 回原权重？",
            ),
            tip="先讲直觉，再讲低秩，不要一上来就公式轰炸。",
        ),
        faq_item(
            question="DPO 在训练时为什么不需要像 PPO 那样在线采样？DPO 的数据格式是什么样的？",
            theme="RLHF / 微调",
            difficulty="advanced",
            difficulty_label="进阶",
            tags=["DPO", "PPO", "偏好数据"],
            quick_answer="因为 DPO 直接从离线偏好对里学，不需要像 PPO 那样一边采样一边靠 reward model 做在线更新。",
            intent="面试官想确认你知道 DPO 和 PPO 在训练范式上的差别。",
            answer=answer_html(
                "PPO 那套 RLHF 通常是在线的：当前策略先生成答案，再由 reward model 打分，再做策略更新，所以它天然带着采样和策略反馈闭环。DPO 则不一样，它直接拿离线偏好数据学‘chosen 应该比 rejected 更高概率’，本质上把偏好学习写成一个更直接的优化目标，所以不需要每一轮都在线采样。",
                "它的数据格式也很典型，一条样本至少包含 prompt、chosen response、rejected response，有时还会带 reference model 或元信息。你可以把它理解成：同一个问题，告诉模型哪种回答更被偏好。",
                "所以如果面试官问我什么时候更偏 DPO，我会说当你已经有质量还不错的偏好数据、又不想引入 PPO 那么重的在线训练和稳定性问题时，DPO 会更实用。",
                duration="约1分20秒",
                followups="DPO 为什么不需要单独 reward model？DPO 的风险是什么，为什么它也可能过拟合偏好数据？",
            ),
            tip="这题抓住‘离线偏好对’四个字，后面就很好展开。",
        ),
        faq_item(
            question="MCP 是什么？它和 Function Calling、A2A 分别有什么区别？",
            theme="MCP / 协议",
            difficulty="advanced",
            difficulty_label="进阶",
            tags=["MCP", "Function Calling", "A2A", "协议"],
            quick_answer="我会把三者分别看成：模型选动作的接口、工具生态接入协议、以及 agent 之间协作的协议。",
            intent="面试官想看你能不能把几个容易混淆的概念分层。",
            answer=answer_html(
                "Function Calling 解决的是‘模型怎么选择并调用一个动作接口’，它更偏模型和单个工具 schema 的交互。MCP 则更像一层标准化的工具接入协议，让 agent 能用统一方式接外部能力服务器，不用为每个工具都写私有接入。Miniclaw 里就有 <code>_connect_mcp()</code>，而且是惰性连接、失败可重试的。",
                "A2A 如果用大白话讲，就是 agent 和 agent 之间怎么说话、怎么交接子任务。它关注的重点不是单个工具怎么暴露，而是多个智能体之间怎么描述能力、传递任务和返回结果。",
                "所以三者不是同一级别的替代关系。Function Calling 更像动作接口，MCP 更像工具生态标准，A2A 更像多 Agent 协作协议。把这三层分开，你后面很多系统设计题都会好答很多。",
                duration="约1分20秒",
                followups="为什么有了 Function Calling 还需要 MCP？如果已经有 MCP，为什么多 Agent 还需要 A2A 这一层？",
            ),
            tip="回答时尽量把三者放到不同层次，不要平铺成三个名词解释。",
        ),
        faq_item(
            question="并发调用 10 个不同的 Embedding 接口，asyncio.gather 相比多线程在资源消耗上有什么优势？",
            theme="工程实践",
            difficulty="advanced",
            difficulty_label="进阶",
            tags=["asyncio", "并发", "I/O"],
            quick_answer="如果主要是 I/O 等待，<code>asyncio.gather</code> 通常比多线程更省线程调度和栈内存开销。",
            intent="面试官想看你是不是分得清 I/O 并发和 CPU 并行。",
            answer=answer_html(
                "如果这 10 个 embedding 调用主要都是网络 I/O 等待，那我一般会优先选 <code>asyncio.gather</code>。原因不是它神奇更快，而是它不需要真的起 10 个 OS 线程去挂着等返回，所以线程切换、线程栈内存和调度开销通常会更低。",
                "多线程也不是不能做，但它更适合你手里已经是阻塞库、或者要兼容历史代码的时候。真要比资源消耗，异步模型在这种高 I/O、低 CPU 的调用密集场景里通常更轻。Miniclaw 的主循环虽然不是这个例子，但它也在很多地方体现了同样思路：并发不等于无脑多线程，关键是你到底在等什么。",
                "所以我会把这题总结成一句话：I/O 密集优先考虑异步，CPU 密集再想别的。只要把这个边界讲清楚，面试官一般就知道你不是死背 API。",
                duration="约1分钟",
                followups="如果底层 SDK 不是 async 的怎么办？asyncio 一定比线程快吗？",
            ),
            tip="先讲场景前提‘主要是 I/O 等待’，这题就不会答偏。",
        ),
        faq_item(
            question="RAG 系统里怎么定义和评估命中率、幻觉率、证据覆盖率？",
            theme="评测体系",
            difficulty="advanced",
            difficulty_label="进阶",
            tags=["RAG", "评测", "命中率", "幻觉率"],
            quick_answer="这三个指标看起来都像质量指标，但关注层级完全不一样：命中率看检索，幻觉率看生成，证据覆盖率看答案和证据之间的对齐程度。",
            intent="面试官想看你是不是把评测拆层来做。",
            answer=answer_html(
                "我一般会把这三个指标先拆开。命中率是检索层指标，常见定义是 top-k 里有没有包含 gold evidence；幻觉率是生成层指标，看最终回答里有多少内容没有证据支撑或者与证据矛盾；证据覆盖率则更像桥接指标，看答案里关键结论是不是都能回到证据里找到。",
                "为什么要拆层？因为很多系统的问题不是‘整体差’，而是某一层单独出问题。比如 top-k 命中了但答案还是胡说，问题多半在重排或生成；如果答案写得挺顺但证据覆盖率低，就说明它更多在靠模型补全而不是 grounded 生成。",
                "所以真做评测时，我不会只盯一个总分。我会至少保留检索层、生成层和答案-证据对齐层各一组指标。这样你后面做优化，才知道到底该改召回、改 prompt，还是改引用机制。",
                duration="约1分20秒",
                followups="gold evidence 通常怎么来？如果答案部分正确、部分无依据，幻觉率怎么算？",
            ),
            tip="评测题最好一开始就说‘这是三个不同层级的指标’，面试官会很喜欢。",
        ),
    ]


def parse_question_bank() -> list[dict[str, object]]:
    lines = read_question_bank_text().splitlines()
    sections: list[dict[str, object]] = []
    current_section: dict[str, object] | None = None
    current_subsection: dict[str, object] | None = None

    def ensure_default_subsection() -> dict[str, object] | None:
        nonlocal current_section
        if current_section is None:
            return None
        subsections = current_section["subsections"]
        if not subsections or subsections[-1]["title"] is not None:
            subsections.append({"title": None, "questions": [], "bullets": []})
        return subsections[-1]

    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("## "):
            current_section = {
                "title": normalize_question_text(line[3:]),
                "subsections": [],
            }
            sections.append(current_section)
            current_subsection = None
            continue
        if line.startswith("### "):
            if current_section is None:
                continue
            current_subsection = {
                "title": normalize_question_text(line[4:]),
                "questions": [],
                "bullets": [],
            }
            current_section["subsections"].append(current_subsection)
            continue
        if re.match(r"^\d+\.\s+", line):
            target = current_subsection or ensure_default_subsection()
            if target is None:
                continue
            question = normalize_question_text(re.sub(r"^\d+\.\s+", "", line))
            target["questions"].append(question)
            continue
        if line.startswith("- ") and current_section and "附录" in current_section["title"]:
            target = current_subsection or ensure_default_subsection()
            if target is None:
                continue
            target["bullets"].append(normalize_question_text(line[2:]))

    return sections


def count_question_bank_items(question_bank: list[dict[str, object]]) -> int:
    total = 0
    for section in question_bank:
        for subsection in section["subsections"]:
            total += len(subsection["questions"])
    return total


def contains_any(text: str, *keywords: str) -> bool:
    return any(keyword in text for keyword in keywords)


def clean_subsection_title(title: str | None) -> str:
    if not title:
        return "通用"
    return re.sub(r"^\d+(?:\.\d+)?\s*", "", title).strip()


def infer_theme(section_title: str) -> str:
    if "Miniclaw" in section_title:
        return "Miniclaw"
    if "DeepSearchAgent" in section_title:
        return "DeepSearchAgent"
    if "RAG 系统核心" in section_title:
        return "RAG 理论"
    if "Agent 架构与设计" in section_title:
        return "Agent 理论"
    if "记忆机制" in section_title:
        return "Memory 理论"
    if "LLM 基础原理" in section_title:
        return "LLM 原理"
    if "向量数据库" in section_title:
        return "向量数据库"
    if "Prompt 工程" in section_title:
        return "Prompt 工程"
    if "微调与对齐" in section_title:
        return "RLHF / 微调"
    if "工具调用 / MCP / A2A" in section_title:
        return "MCP / 协议"
    if "多 Agent 系统" in section_title:
        return "多 Agent"
    if "工程实践与性能优化" in section_title:
        return "工程实践"
    if "评测体系" in section_title:
        return "评测体系"
    if "系统设计题" in section_title:
        return "系统设计"
    if "手撕代码" in section_title:
        return "手撕代码"
    return "开场"


def infer_difficulty(section_title: str, question: str) -> tuple[str, str]:
    if "手撕代码" in section_title or "系统设计题" in section_title:
        return "deep", "深挖"
    if contains_any(
        question,
        "为什么",
        "如何实现",
        "如何设计",
        "完整流程",
        "核心改进",
        "核心思想",
        "怎么设计",
        "怎么处理",
        "断点恢复",
        "幂等性",
        "DAPO",
        "GraphRAG",
        "外推",
        "Speculative",
        "PagedAttention",
    ):
        return "advanced", "进阶"
    return "core", "基础"


def duration_for_difficulty(difficulty: str) -> str:
    if difficulty == "deep":
        return "约2分钟"
    if difficulty == "advanced":
        return "约1分30秒"
    return "约1分钟"


def infer_tags(section_title: str, subsection_title: str | None, question: str) -> list[str]:
    tags = [infer_theme(section_title), clean_subsection_title(subsection_title)]
    keyword_pairs = [
        ("RAG", ["RAG", "Chunk", "检索", "召回", "Rerank", "BM25", "GraphRAG"]),
        ("Memory", ["Memory", "记忆", "MEMORY", "HISTORY", "长期记忆", "短期记忆"]),
        ("Agent", ["Agent", "ReAct", "LangGraph", "Function Calling", "Reflection"]),
        ("Prompt", ["Prompt", "CoT", "Few-shot", "System Prompt"]),
        ("RLHF", ["LoRA", "DPO", "PPO", "GRPO", "DAPO"]),
        ("Infra", ["vLLM", "KV Cache", "asyncio", "Trace", "OOM", "SSE", "MCP"]),
        ("算法", ["链表", "二叉树", "DP", "DFS", "BFS", "注意力", "BM25 打分"]),
    ]
    for label, keywords in keyword_pairs:
        if contains_any(question, *keywords):
            tags.append(label)
    seen: list[str] = []
    for tag in tags:
        if tag and tag not in seen:
            seen.append(tag)
    return seen[:4]


def infer_followups(section_title: str, question: str) -> str:
    if "Miniclaw" in section_title:
        return "如果把这套方案迁到多用户、多工作区场景，你会先改哪一层？这件事里最容易被忽略的 trade-off 是什么？"
    if "DeepSearchAgent" in section_title:
        return "如果把 demo 继续工程化，你最先补 checkpoint、verifier 还是 reward？哪一块最容易在真实搜索流量下出问题？"
    if "系统设计题" in section_title:
        return "如果请求量扩大十倍，你会先扩哪一层？这套设计里最贵的瓶颈和最危险的单点分别是什么？"
    if "手撕代码" in section_title:
        return "如果要你现在现场写代码，你会先写哪几个边界样例？复杂度还能不能再压一档？"
    return "如果 baseline 更简单，你会先用什么方案？这道题放到真实线上系统里，最先暴露的问题会是什么？"


def infer_tip(section_title: str, question: str) -> str:
    if "手撕代码" in section_title:
        return "先说思路、再说复杂度、最后补边界条件。代码题最怕一上来埋头写，结果把判空和下标细节忘了。"
    if "系统设计题" in section_title:
        return "系统设计题最好从入口、编排、状态、存储、观测、降级六个点顺着讲，别一上来就堆组件名。"
    if "Miniclaw" in section_title or "DeepSearchAgent" in section_title:
        return "项目题优先讲真实代码，再讲你自己的扩展思路。边界说准了，后面反而更稳。"
    return "理论题别只背定义。先把它翻成人话，再补适用场景和 trade-off，听感会好很多。"


def compose_auto_item(
    *,
    section_title: str,
    subsection_title: str | None,
    question: str,
    quick_answer: str,
    intent: str,
    paragraphs_list: list[str],
) -> dict[str, object]:
    difficulty, difficulty_label = infer_difficulty(section_title, question)
    return faq_item(
        question=question,
        theme=infer_theme(section_title),
        difficulty=difficulty,
        difficulty_label=difficulty_label,
        tags=infer_tags(section_title, subsection_title, question),
        quick_answer=quick_answer,
        intent=intent,
        answer=answer_html(
            *paragraphs_list,
            duration=duration_for_difficulty(difficulty),
            followups=infer_followups(section_title, question),
        ),
        tip=infer_tip(section_title, question),
    )


def build_miniclaw_auto_item(section_title: str, subsection_title: str | None, question: str) -> dict[str, object]:
    if contains_any(question, "检索重排", "Rerank"):
        quick = "这题我会先澄清：Miniclaw 现在有轻量 retrieval，但还没有单独 reranker，所以我会把已落地部分和下一步方案分开讲。"
        paragraphs_list = [
            "现在这版 Miniclaw 已经有一条轻量召回链：<code>retrieve_workspace_context()</code> 会把工作区文件切块、打分、压缩，再交给 <code>ContextBuilder</code> 注入。也就是说，检索已经有了，但它还是关键词 overlap + 压缩注入这一路，不是单独的 Cross-Encoder rerank。",
            "如果面试官追我下一步怎么做，我会说我更偏两阶段：先保留现在这层便宜召回，把候选放宽一点；再加一层更贵的重排，把真正该进 prompt 的几条压出来。原因很实际，Miniclaw 真正吃紧的是 <code>rag_max_chars</code> 和整体 token 预算，所以重排不只是为了相关性，更是为了把噪声挡在 prompt 外面。",
            "所以这题最稳的答法不是硬报一个模型名，而是先把已落地部分讲清楚：现在已经有 retrieval、chunk 压缩和 layered memory；但独立 reranker 还没有，这会是下一层优化。"
        ]
    elif contains_any(question, "分段式长答案生成"):
        quick = "这题我不会硬说仓库里有一个专门的 long-answer 模块，我会把它讲成‘先规划再分段写’的生成策略。"
        paragraphs_list = [
            "Miniclaw 公开代码里没有一个显式叫‘分段式长答案生成’的类，所以我会先把边界讲清楚。它现成做得最好的，其实是信息分层：<code>build_system_prompt()</code> 把长期规则和长期事实放稳，<code>build_messages()</code> 再带当前轮需要的近场轨迹，这让长答案至少有一个比较干净的输入底座。",
            "如果让我把长答案讲成我自己的改法，我会说我会先让模型产一个小提纲，再按段落逐段写，每段都只拿当前段最相关的证据，最后再做一次段间衔接检查。这样做的好处是 token 更稳，也更容易控制每一段有没有脱离证据。",
            "段间连贯性我不会神化，最实用的做法还是显式保留一份简短的写作状态，比如上一段讲了什么、这一段要补什么。这个思路和 Miniclaw 把 <code>MEMORY.md</code>、<code>HISTORY.md</code>、session history 分层其实是一脉相承的。"
        ]
    elif contains_any(question, "Top-5 命中率", "LongBench"):
        quick = "这题关键不是背 8% 到 12%，而是把评测口径讲干净，不然数字越说越危险。"
        paragraphs_list = [
            "我会先主动说，这组数字不是公开 Miniclaw 仓库自带跑出来的官方结果，而是我如果在面试里要引用，必须把口径讲清楚的离线评测数字。像 Top-5 命中率这种指标，本质上是在看 gold evidence 有没有进入前五个候选，而不是最终回答漂不漂亮。",
            "如果面试官追测法，我会说我会固定 query 集、固定文档集、固定 embedding 或检索配置，再对比 baseline 和改进版的 top-5 recall。这样才能解释‘提升’到底是召回层变好了，还是只是 prompt 写法变了。LongBench 这类 benchmark 我也会讲成参考框架，而不是说仓库里已经原生支持。",
            "所以我对这类数字的态度一直很保守。数字可以讲，但一定要能交代样本集、命中定义、对照 baseline 和是不是人工抽检过，不然这类题最容易被面试官一句‘你怎么测的’直接打穿。"
        ]
    elif contains_any(question, "输入 token 降低", "是否矛盾"):
        quick = "这两个结果不矛盾，前提是你删掉的是噪声，不是证据。"
        paragraphs_list = [
            "很多人一听‘token 下降、命中率还上升’会觉得矛盾，其实不矛盾。只要你减掉的是低价值上下文，比如重复 history、过长 tool result、或者和当前问题没关系的背景，模型反而更容易盯住真正有用的信息。",
            "Miniclaw 这套代码最典型的证据就是 <code>MemoryConsolidator.maybe_consolidate_by_tokens()</code> 和 <code>_save_turn()</code>。前者会按 token 预算把老消息做归档，后者会把 runtime metadata 剥掉，还把 tool result 截到 <code>16_000</code> 字符以内。这些动作本质上都是在减噪，而不是盲目删信息。",
            "所以我会把这题讲成一句很工程化的话：上下文不是越长越好，关键是单位 token 的信息密度。只要筛得准，输入短一点完全可能比一锅乱炖更有效。"
        ]
    elif contains_any(question, "再提升 5%", "命中率"):
        quick = "我不会先去换模型，我会先做错误分析，看看漏召回到底漏在 query、chunk、还是排序。"
        paragraphs_list = [
            "如果现在让我继续把命中率再抬 5%，我第一步不会拍脑袋上更贵的模型，而是先把 miss case 按类型拆开。到底是 query 改写不够、chunk 边界不对、BM25 和向量融合没调好，还是候选都召回到了但最终排序不行，这四类问题改法完全不一样。",
            "结合 Miniclaw 这套 runtime，我会优先补三件事：第一，给检索前面补 query rewrite；第二，给证据层做更明确的两阶段筛选；第三，按任务类型动态调 token 预算，而不是所有问题都喂一样多的背景。这样做和 <code>ContextBuilder</code> 现有的分层思想是兼容的。",
            "我一直不太喜欢面试里一上来就说‘我再调个更强 embedding 就好了’。真正稳的说法是先做误差分桶，再说每一桶对应的改法，这样更像你真的做过系统优化。"
        ]
    elif contains_any(question, "跨轮状态保持准确率"):
        quick = "这题最重要的是先把评测对象讲清楚，不然‘准确率’三个字其实很空。"
        paragraphs_list = [
            "我会先说，跨轮状态保持不是看模型会不会复述上一轮，而是看它有没有把该保留的任务状态、用户约束和历史事实真正续上。公开 Miniclaw 代码里能支撑这件事的核心是 <code>Session.get_history()</code>、<code>MEMORY.md</code>、<code>HISTORY.md</code> 和 <code>MemoryConsolidator</code> 这几层配合。",
            "如果要讲评测，我会把它设计成多轮任务集，每轮都看系统能不能在不重复追问的前提下延续上一个阶段的关键信息。golden answer 我会更偏人工标注，因为这里很多正确性其实是状态连续性，不只是字符串精确匹配。",
            "所以这类题我不会把数字讲得像论文结论，而是讲成评测方法：什么叫保持住了，什么叫丢了状态，baseline 是单纯 session 还是带长期 memory。把这些交代清楚，比硬背 15% 到 20% 更重要。"
        ]
    elif contains_any(question, "重复追问率"):
        quick = "‘重复追问率’本质上是在量化系统有没有把已经知道的事又问了一遍。"
        paragraphs_list = [
            "如果要定义这个指标，我会说它不是看用户问了几次相似问题，而是看系统有没有因为记忆没接住、状态没续上，去重复确认本来已经知道的信息。这个指标和用户体验关系很强，也很适合拿来衡量 memory 有没有真的在帮忙。",
            "放到 Miniclaw 上，我会把它和三层状态一起看。近场对话靠 <code>Session</code>，长期事实靠 <code>MEMORY.md</code>，时间化轨迹靠 <code>HISTORY.md</code>。如果这三层边界没分好，系统最容易出现的症状就是又问用户一次之前已经说过的偏好、约束或者任务进度。",
            "所以我会把这题答成一个业务指标，而不是纯模型指标。计算上可以按任务会话统计重复确认次数占比，但解释时一定要回到用户是否被系统‘烦到’，这样面试官会更容易相信这个指标有价值。"
        ]
    elif contains_any(question, "LangMemEval"):
        quick = "我会把 LangMemEval 讲成‘专门测 memory 接没接住’的 benchmark，而不是泛泛的问答集。"
        paragraphs_list = [
            "LangMemEval 这类 benchmark 的价值，在于它测的不是一句话答对没有，而是系统有没有在多轮里保住该保留的信息。这个角度和 Miniclaw 很贴，因为 Miniclaw 本来就在做 <code>Session</code>、<code>MEMORY.md</code>、<code>HISTORY.md</code> 的分层。",
            "如果是我来适配，我会把 benchmark 里的记忆任务拆成两类：一类是应该常驻的长期事实，另一类是只在当前任务周期内有效的阶段状态。前者更适合落到 <code>memory_update</code>，后者更适合留在 session 或 history，不然会把长期记忆写脏。",
            "所以这题我不会只回答‘我用过这个 benchmark’，我会重点讲适配逻辑。因为 memory benchmark 真正难的地方不在跑脚本，而在你有没有想清楚哪些信息该长期保留，哪些根本不该进长期层。"
        ]
    elif contains_any(question, "RAGTruth", "幻觉率下降 15%"):
        quick = "这题要先把‘幻觉’定义清楚，不然不同人嘴里的幻觉根本不是一回事。"
        paragraphs_list = [
            "我会把幻觉定义成两类：一类是证据里根本没有、模型自己补出来的；另一类是证据里有相关内容，但模型总结错了或者过度外推。RAGTruth 这类评测的意义，就在于逼你去看回答和证据之间到底有没有对齐，而不是只看回答读起来顺不顺。",
            "放到 Miniclaw 这份代码里，公开实现更偏输入侧和状态侧防幻觉，而不是解码层约束。像 <code>_RUNTIME_CONTEXT_TAG</code>、identity prompt 里对不可信 web 数据的提醒、<code>_save_turn()</code> 对 runtime context 的剥离，本质上都是在减少脏信息把后续回答带偏的概率。",
            "所以这题我会讲成‘先定义评测口径，再讲系统怎么降风险’。如果面试官继续追具体百分比，我会回到数据集、标注规则和 baseline，而不是只背一个降了 15%。"
        ]
    elif contains_any(question, "证据约束"):
        quick = "现有代码更像 prompt 层面的证据约束，还没有做到解码层硬约束。"
        paragraphs_list = [
            "按我现在这版实现，我还是会把它叫 prompt-level evidence constraint，因为约束主要发生在注入前。你能直接看到 <code>retrieve_workspace_context()</code> 和 <code>build_layered_memory_context()</code> 都会把内容整理成 <code>Reference only</code> 的上下文块，再交给 <code>ContextBuilder.build_system_prompt()</code>，这本质上是在控制模型‘看什么、怎么区分指令和证据’。",
            "这不是说它没用。对大多数工程系统来说，先把输入边界、记忆写入边界和工具结果污染控制住，收益已经很大了。像 <code>include_full_memory=False</code>、<code>rag_max_chars</code>、<code>_TOOL_RESULT_MAX_CHARS = 16_000</code> 这些硬边界，其实都是很朴素但有效的证据治理。",
            "如果后面真要升级，我会考虑给答案段落加 citation 或 verifier，而不是只继续往 prompt 里塞更多提醒。因为 prompt 规则再多，到了长链路场景，最后还是要靠显式检查把 grounded 这件事做实。"
        ]
    elif contains_any(question, "证据本身就包含错误", "识别"):
        quick = "现有系统没有专门的证据真伪判别器，所以这题要诚实讲局限，再补可行的增强思路。"
        paragraphs_list = [
            "如果检索到的证据本身有错，公开 Miniclaw 代码里没有一个专门的 verifier 去做真伪判别，这一点我会直接承认。它现阶段更擅长做的是输入卫生和状态卫生，避免把不可信内容进一步放大，但不是自动事实核查系统。",
            "如果让我继续做，我会加两层便宜但实用的检查：一层是来源级别的过滤，比如看来源是否稳定、是不是多个来源互相印证；另一层是答案生成前的冲突扫描，发现证据之间明显矛盾时，宁可显式写成‘存在冲突，无法确定’，也别强行拍板。",
            "我觉得这类题最加分的地方，不是把系统吹成什么都会，而是你能不能很冷静地说出它现在能防什么、不能防什么，以及下一步该补哪里。"
        ]
    else:
        quick = "这题我会围绕 Miniclaw 的真实主线来答：上下文装配、selective retrieval、layered memory、memory consolidate 和状态卫生。"
        paragraphs_list = [
            "Miniclaw 这份代码最值得讲的，不是某一个花哨功能，而是它把 runtime、context、retrieval、session、memory 这几层边界分得很清楚。像 <code>AgentLoop._build_selective_context()</code>、<code>retrieve_workspace_context()</code>、<code>build_layered_memory_context()</code>、<code>Session.get_history()</code>、<code>MemoryStore.consolidate()</code> 和 <code>MemoryConsolidator.maybe_consolidate_by_tokens()</code> 这几个入口，基本就能把整个系统讲顺。",
            "我回答这类题时，通常会先说我遇到的核心矛盾，再落到这几个函数上。因为项目题真正有说服力的，不是你背出几个术语，而是你能不能把设计取舍和具体实现扣在一起。",
            "如果题目继续往 benchmark、向量检索或者更重的 RAG 方向追，我也会主动把边界说清楚：这版已经落地的是轻量 chunk 检索和分层记忆，不是重型向量库加 rerank。这样答起来最稳。"
        ]
    return compose_auto_item(
        section_title=section_title,
        subsection_title=subsection_title,
        question=question,
        quick_answer=quick,
        intent="面试官主要在看你会不会把项目事实、指标口径和扩展思路拆开讲，而不是把所有能力混成一句漂亮话。",
        paragraphs_list=paragraphs_list,
    )


def build_deepsearch_auto_item(section_title: str, subsection_title: str | None, question: str) -> dict[str, object]:
    if contains_any(question, "奖励函数", "加权", "权重"):
        quick = "这题现在可以直接按代码答：reward 已经实现了，默认四项权重是 <code>0.34 / 0.18 / 0.34 / 0.14</code>。"
        paragraphs_list = [
            "现在这条链已经落在代码里了。默认权重定义在 <code>SearchPolicyWeights</code>，相关性和覆盖率各是 <code>0.34</code>，新颖性 <code>0.18</code>，成本 <code>0.14</code>。这个起点很明确，就是先保住研究任务最关键的两件事：搜得准、补得上。",
            "具体打分在 <code>SearchRewardModel.score_candidate()</code>。相关性会把 query feature 和真实搜索结果的相关性混在一起算，新颖性会参考和历史 query 的重复度，覆盖率会看搜索结果是不是补上了 <code>missing_tokens</code>，成本则会惩罚过长 query 和过多结果数。所以这不是一个拍脑袋总分，而是四项拆开的 reward breakdown。",
            "真正训练时，<code>GRPOSearchTrainer.train_group()</code> 会按组内优势去更新这四项权重，再走 <code>normalize_weights()</code>。所以我会把默认权重讲成一个可训练起点，而不是终局配置。"
        ]
    elif contains_any(question, "训练数据从哪来", "合成数据"):
        quick = "这题现在也能落到代码上：训练样本是 <code>collect_policy_training_data()</code> 顺着真实搜索流程回放采出来的。"
        paragraphs_list = [
            "现在训练集的采法是 agent 自回放。<code>collect_policy_training_data()</code> 会先重新跑一遍报告结构生成，然后对每个段落的 initial search 和 reflection search 都调用 <code>_collect_training_step()</code>。每一步不是只留最终选中的 query，而是把整组候选都保留下来。",
            "每个候选在训练采集时都会真的去 Tavily 搜一轮，再走 <code>_score_selected_candidate()</code> 打 reward，最后封成 <code>SearchPolicyExample</code>。里面会记 <code>stage</code>、<code>paragraph_title</code>、<code>latest_summary</code>、<code>previous_queries</code> 和完整 candidate group，所以后面做 GRPO-style 更新时信息是够的。",
            "目前这条链更偏在线采集，不是大规模合成数据工厂。我面试时会老实讲这一点：现在已经有真实工作流回放和 JSONL 落盘；如果后面要继续做泛化，我才会再混进合成复杂检索任务。"
        ]
    elif contains_any(question, "reward hacking", "新颖性"):
        quick = "会，而且这是这类 reward 设计最容易翻车的地方。"
        paragraphs_list = [
            "如果 reward 里既有相关性也有新颖性，reward hacking 几乎是一定要防的。最典型的坏结果，就是模型学会不断换花样搜一些表面新、实际没帮助的 query，看起来探索很积极，但报告没有更完整。",
            "我现在这版实现已经先做了几道护栏。<code>SearchRewardModel.score_candidate()</code> 不只看 query feature，还会把真实搜索结果算进 <code>result_relevance</code> 和 <code>missing_coverage</code>；同时新颖性会参考历史 query 的重复度，成本也会惩罚过长 query 和过多结果。所以模型没法只靠一句花哨 query 轻松刷高分。",
            "但我不会把它吹成完全解决。现在更像是先把明显的坏方向堵住，再靠 <code>search_decisions</code> 和离线分析去看模型有没有走偏。这样讲会比一句‘我知道 reward hacking’扎实得多。"
        ]
    elif contains_any(question, "自建复杂检索任务集", "不过拟合"):
        quick = "自建集可以做，但必须把分布隔离和泛化验证说清楚。"
        paragraphs_list = [
            "如果数据集是自建的，我会主动承认它的风险：最怕系统学会的是你的出题习惯，而不是真正的搜索能力。所以我不会把‘自建集跑得很好’直接等同于泛化很好。",
            "更稳的做法是把任务按主题、难度和信息源类型分层，再留一部分完全隔离的 hold-out 集，最好还能加一组外部 benchmark 或真实查询回放。这样你至少能看出模型是不是只会在熟悉的任务模板上表现好。",
            "这套实现现在的价值，是 workflow、state 和训练链都已经接上了。到了继续扩展的阶段，数据集怎么构建、怎么防过拟合，其实会比单个 node 本身更决定上限。"
        ]
    elif contains_any(question, "搜索轮次降低 19%", "偷懒"):
        quick = "光看轮次降低当然可能是偷懒，所以一定要把效率和最终质量绑着看。"
        paragraphs_list = [
            "如果一个策略把平均搜索轮次压下来了，第一反应不应该是庆祝，而是先问它是不是少搜了关键证据。研究型 agent 最怕的就是看起来更省，实际是在提前收工。",
            "所以我会把这个指标和两个东西一起看：一个是最终报告覆盖度，另一个是每轮搜索带来的信息增量。只有当报告质量没掉、甚至还更完整时，‘轮次降低’才代表效率提升。现在这版 DeepSearch 已经有了搜索策略层，而 <code>reflection_iteration</code>、<code>latest_summary</code> 和 <code>search_decisions</code> 这些状态字段，刚好能拿来分析它到底是在变聪明还是在偷懒。",
            "这题最稳的答法就是别单独吹效率。效率本身不是目标，单位调用能换回来多少有效信息，那个才是。"
        ]
    elif contains_any(question, "多跳研究任务", "benchmark"):
        quick = "我会把多跳任务定义成‘必须跨多个证据片段才能写完整’的研究任务，而不是普通单跳搜索。"
        paragraphs_list = [
            "多跳研究任务的关键，不是问题长，而是你不能靠一条结果就把结论写完。它要求系统先拆结构，再跨多个来源补齐上下文，这也是为什么 <code>DeepSearchAgent.research()</code> 先走 <code>ReportStructureNode</code>，再让每个段落进入搜索和 Reflection。",
            "如果讲 benchmark，我不会硬说 demo 里已经接了某个官方榜单。我会更诚实地说，现有代码证明了工作流和状态设计是通的；如果要评多跳能力，应该选那些明确要求跨源整合、跨段落整合的任务集，再看最终报告和证据覆盖度。",
            "所以这题我的重心会放在任务定义，不会只报 benchmark 名字。因为面试官真正想听的，是你能不能说清多跳到底难在哪。"
        ]
    elif contains_any(question, "报告质量评分", "LLM-as-a-Judge", "人工"):
        quick = "最终报告质量我一般不会只信一个总分，而是把结构完整性、证据覆盖和语言质量拆开看。"
        paragraphs_list = [
            "如果要评最终报告质量，我不会只拿一个 judge 分数就结束。研究型报告和普通问答不一样，至少要拆成三个层面：结构有没有把题讲全、关键结论能不能回到证据、最后文字读起来是否顺畅。",
            "LLM-as-a-Judge 很适合先做大规模离线筛查，但我一般还是会留一小部分人工抽检，尤其看有没有‘写得很像真的、但其实没证据’的情况。DeepSearch 现在最明显的短板之一就是 citation 还不够强，所以只看文风分数很容易被骗。",
            "所以我回答这题时会很明确：judge 可以用，但不能只用 judge。研究型 agent 的最终质量，必须和证据链一起看。"
        ]
    elif contains_any(question, "互相矛盾", "更可信"):
        quick = "遇到冲突信息，我不会让系统硬选边站，先做来源分层和冲突显式化更稳。"
        paragraphs_list = [
            "搜索结果互相矛盾其实很常见，尤其是开放网页场景。我一般不会让系统直接选一个‘看起来像对的’，而是先比较来源层级、发布时间、是否多个来源交叉印证，再决定是采信、保留分歧，还是继续补搜。",
            "DeepSearch 当前状态里其实已经保存了 <code>url</code>、<code>title</code>、<code>content</code> 和 <code>score</code>，只是最终 summary prompt 还没有把来源治理这件事做得特别强。所以我会把这题答成现状加改法：现状是能存结果、能反思补搜；改法是把来源可信度和冲突显式写进 summary。"
            ,
            "对研究型 agent 来说，最危险的不是承认有冲突，而是把冲突抹平。只要你敢把这句话讲出来，面试官通常会觉得你比较靠谱。"
        ]
    else:
        quick = "这类题我会围着 DeepSearchAgent 的真实主线来答：State、Reflection、节点流水线，再加上我补进去的搜索策略训练链。"
        paragraphs_list = [
            "DeepSearchAgent-Demo 最扎实的地方，是它把‘先规划、再搜索、再反思、再汇总’这条链明确写成了节点流水线。你能直接沿着 <code>research()</code>、<code>ReportStructureNode</code>、<code>FirstSearchNode</code>、<code>ReflectionNode</code>、<code>ReflectionSummaryNode</code> 和 <code>ReportFormattingNode</code> 把系统讲下来。",
            "在这条主线之上，我后面又补了搜索策略层：<code>SearchPolicyModel</code> 负责候选 query 打分，<code>SearchRewardModel</code> 负责按真实搜索结果拆 reward，<code>GRPOSearchTrainer</code> 负责做组内相对更新，<code>optimize_search_policy()</code> 则把采样和训练串成一键流程。",
            "所以我回答这类题时，会先讲现有工作流和状态字段，再讲训练链是怎么接上去的，最后才讲评测和局限。这样不会把流程、训练和评测三件事搅在一起。"
        ]
    return compose_auto_item(
        section_title=section_title,
        subsection_title=subsection_title,
        question=question,
        quick_answer=quick,
        intent="面试官一般在确认你是不是真的读过这套节点流水线，以及你会不会把 demo 现状、训练设想和评测口径分层讲清楚。",
        paragraphs_list=paragraphs_list,
    )


def build_rag_auto_item(section_title: str, subsection_title: str | None, question: str) -> dict[str, object]:
    if contains_any(question, "父子 Chunk"):
        quick = "父子 chunk 本质上是在‘召回粒度’和‘上下文完整性’之间做两层折中。"
        paragraphs_list = [
            "父子 chunk 我一般会讲成两步：先用小 chunk 去提高召回命中，再回到父 chunk 保住语义完整。这样做最适合长文档，因为细粒度块更容易对上 query，但真正回答时你又不想只给模型一个孤零零的小片段。",
            "它的代价也别回避。你要维护父子映射、召回后的拼接逻辑，还得防止父块太大把噪声重新带回 prompt。所以它不是默认最优，而是对长文档、长报告、citation 场景特别有价值。",
            "我自己面试里会把它讲成一个分层策略，而不是神奇技巧。因为这类题真正考的，不是你知不知道名词，而是你能不能说清它解决了什么问题，又把什么复杂度带了进来。"
        ]
    elif contains_any(question, "Semantic Chunking", "语义切分"):
        quick = "语义切分最大的价值，是尽量别把一个完整语义单元从中间砍断。"
        paragraphs_list = [
            "固定 token 切分的优点是稳定、便宜、好实现，但它经常会把一个完整意思从中间切开。Semantic Chunking 想解决的就是这个问题，让 chunk 边界更贴近主题变化，而不是只贴近长度。",
            "它特别适合段落长、主题跳转明显、而且回答质量很依赖上下文连贯性的场景。缺点也很现实，就是实现和调参都更麻烦，而且 embedding 或切分模型一旦不稳，边界也可能切得很奇怪。",
            "所以我不会说语义切分一定比固定切分高级。我更愿意说，它是在你已经发现‘固定切分老是截断语义’之后，再考虑上的一层优化。"
        ]
    elif contains_any(question, "表格", "图表"):
        quick = "表格和图表最怕被当成普通文本硬切，因为关键关系经常就在结构里。"
        paragraphs_list = [
            "文档里有大量表格和图表时，我不会先想怎么把它们塞进同一个文本切分器，而是先想结构要不要保留下来。表格更适合抽成结构化记录，比如列名、行头、单位和数值；图表则至少要把标题、坐标轴和结论性注释抽出来。",
            "如果你把它们直接当段落文本硬切，最容易丢掉的就是关系，比如哪一列对应哪一行、这个数值到底是同比还是环比。这类信息一丢，后面即使检索命中了，模型也容易答歪。",
            "所以我对这题的核心判断就是：先保结构，再谈切分。能结构化的尽量结构化，不能结构化的再退回文本说明。"
        ]
    elif contains_any(question, "图文混排", "PDF 解析"):
        quick = "PDF 图文混排最难的不是 OCR，而是 reading order 和版面关系。"
        paragraphs_list = [
            "工业文档和 PDF 真正难的地方，很多时候不是文字认不出来，而是顺序乱了。标题、正文、脚注、图片说明、双栏布局如果没还原好，后面你再做检索和切分，基础就已经歪了。",
            "所以我一般会先做版面解析，再做内容抽取，最后才谈 chunk。图和文关系很强的地方，我会尽量保成同一个语义单元；如果拆开，也要留引用关系，不然模型只看到图注或只看到正文，信息会残。",
            "这题很适合顺手强调一句：高质量 RAG 不只是 embedding 和 rerank，前面的解析层如果错了，后面全是在补锅。"
        ]
    elif contains_any(question, "Qwen3-Embedding", "BGE-M3", "BM25"):
        quick = "这三者最好别混成一类讲，因为一个是稠密向量家族，一个带多粒度特性，一个是经典稀疏检索。"
        paragraphs_list = [
            "BM25 更偏关键词匹配，专有词、字段名、代码符号这类 query 通常很强；Qwen3-Embedding、BGE-M3 这类则更偏语义表示，适合同义改写多、表达差异大的 query。BGE-M3 这种模型还会强调多粒度和多语言能力，所以在跨语言或长短文本混合场景会更灵活一些。",
            "我回答这题不会只背模型名，我会直接落回 query 类型。因为检索器好不好，很多时候不在它参数多不多，而在它和你的 query 分布是不是匹配。",
            "所以最稳的答法是：先讲检索机制差异，再讲适用场景，最后再说工业里通常不是二选一，而是混合召回。"
        ]
    elif contains_any(question, "Query 改写", "HyDE"):
        quick = "Query Rewrite 的核心不是把问题说得更花，而是把检索器更容易理解的信息补出来。"
        paragraphs_list = [
            "很多 query 本身太短、太口语或者缺关键词，这时候直接检索往往吃亏。Query Rewrite 的常见做法，就是补同义词、补实体、补上下文，或者把模糊问题改成更检索友好的表达。",
            "HyDE 的思路更进一步，它先让模型假设一段理想答案或理想文档，再拿这段假设文本去做 embedding 检索。本质上是借模型先把语义空间里的落点猜出来，然后再去找真文档。",
            "这类方法的好处是 recall 往往会上来，风险是模型可能把 query 改歪。所以我一般会把它讲成‘在直接检索不够稳时的增强手段’，而不是默认第一步。"
        ]
    elif contains_any(question, "意图识别", "先反问用户"):
        quick = "不是所有 query 都该直接检索，有些问题在检索前先确认意图反而更省。"
        paragraphs_list = [
            "如果用户问题本身范围太大、实体不明确、或者目标任务不清，直接检索经常是浪费。因为你很可能召回一堆‘都沾点边’的内容，最后还要靠 prompt 再去猜用户真正想要什么。",
            "所以我一般会先看两个信号：一个是 query 是否缺关键约束，比如时间、对象、范围；另一个是错误检索的代价高不高。缺约束又高代价时，我更愿意先反问一句，把空间收窄。",
            "这类题我会强调一句很实用的话：反问不是因为模型不会做，而是为了少做没必要的错事。"
        ]
    elif contains_any(question, "GraphRAG"):
        quick = "GraphRAG 不是把知识库换个名字，它解决的是跨实体、跨关系、多跳整合很难靠普通 chunk 撑住的问题。"
        paragraphs_list = [
            "传统 RAG 更像在文档块里找答案，GraphRAG 则会把实体、关系和社区结构先抽出来，再围着图去检索和汇总。这样做最适合那种答案分散在多个实体和多个关系链上的问题。",
            "它的优势在多跳推理和全局结构感，代价是图谱构建、更新和维护都更贵。尤其一到增量更新场景，你不只是补一个向量，还要考虑图里哪些节点、边和社区摘要需要一起改。",
            "所以我回答这题时不会把 GraphRAG 讲成‘更高级的 RAG’，我会说它是为特定问题形态付出了更高工程成本的一种选择。"
        ]
    elif contains_any(question, "伪多模态", "CLIP"):
        quick = "伪多模态和真多模态的分水岭，在于图像信息到底有没有以原生视觉表示进入检索链。"
        paragraphs_list = [
            "伪多模态 RAG 往往是先把图片转成文字描述，再按文本去检索；真正的多模态 RAG 则会让图像特征本身进索引和匹配流程。两者差距不只是效果，还有错误类型。前者更容易在图像描述阶段先丢细节，后者则对索引和模型要求更高。",
            "CLIP 这类模型特别适合做图文对齐检索，所以在‘用文字找图’或‘图文混合召回’场景很有价值。但如果你的任务更需要细粒度阅读，比如表格截图、复杂 UI、很长文档截图，单靠 CLIP 往往还不够。",
            "所以我会把这题答成一个很实用的判断：你到底是要粗粒度图文配对，还是要细粒度视觉理解。两者不是一个难度级别。"
        ]
    elif contains_any(question, "Modular RAG"):
        quick = "Modular RAG 的重点不是概念升级，而是把解析、检索、重排、压缩、生成这些环节拆成可替换模块。"
        paragraphs_list = [
            "Naive RAG 更像一条直线：切块、召回、塞 prompt、生成。Advanced RAG 会加上 hybrid search、rerank、query rewrite 这些增强。Modular RAG 再往前走一步，是把每一层都拆成可替换部件，让系统能按业务场景重新编排。",
            "这件事的价值在工程上很大，因为真实系统的瓶颈经常不在同一层。有时是解析坏了，有时是排序差了，有时是上下文压缩太粗。模块化之后你能单独换某一层，而不是每次都推倒重来。",
            "所以我会把 Modular RAG 讲成系统设计思路，而不是某个特定算法。它解决的是可演进性。"
        ]
    elif contains_any(question, "动态更新", "旧向量", "增量 embedding"):
        quick = "知识库动态更新最怕两件事：旧索引和新索引口径不一致，以及文档明明过期了还在被召回。"
        paragraphs_list = [
            "动态更新不能只理解成‘来新文档就算 embedding’。你还得考虑旧文档要不要失效、同一主题的新旧版本怎么共存，以及索引更新期间会不会出现短时间不一致。",
            "如果业务更新频率高，我会把流程拆成写入队列、增量 embedding、版本标记和后台重建几层。能增量刷新的先增量，到了阈值再做整批重建。这样既能保证时效，也不至于一直让索引处在半更新状态。",
            "所以这题关键不在你知不知道‘增量 embedding’这个词，而在你会不会同时想到版本治理和过期治理。"
        ]
    else:
        quick = "RAG 题我一般不背术语树，先看它是在问解析、召回、重排，还是证据治理。"
        paragraphs_list = [
            "RAG 系统的题目看起来很多，但核心其实就几层：前面怎么把文档变成可检索单位，中间怎么把相关证据找回来，后面怎么把有限上下文留给最值得信的内容。",
            "我回答这类题时，会先抓它主要考的是哪一层，然后把适用场景和 trade-off 一起讲。因为 RAG 真正难的地方，从来不是某个名词本身，而是每一层改好了可能会把下一层的成本又推上去。",
            "所以这类题最稳的节奏是：先说核心矛盾，再说落地方案，最后补一个你愿意接受的代价。"
        ]
    return compose_auto_item(
        section_title=section_title,
        subsection_title=subsection_title,
        question=question,
        quick_answer=quick,
        intent="面试官通常在看你能不能把 RAG 拆成具体链路，而不是把切块、召回、重排、生成一股脑混在一起。",
        paragraphs_list=paragraphs_list,
    )


def build_agent_auto_item(section_title: str, subsection_title: str | None, question: str) -> dict[str, object]:
    if contains_any(question, "ReAct"):
        quick = "ReAct 的核心不是‘一边想一边做’这句口号，而是把推理和外部动作放进同一个闭环。"
        paragraphs_list = [
            "纯 chain-of-thought 只在脑子里推，ReAct 则允许模型先想一步、做一步，再根据 observation 改下一步。所以它特别适合信息不完整、必须和外部世界交互的任务。",
            "它的优势是能边走边纠偏，缺点是如果没有循环控制和错误处理，系统很容易越跑越乱。Miniclaw 的 <code>AgentLoop</code> 就很像这种模式，所以我一般会拿它当例子来讲。",
            "所以这题我会重点讲闭环，不会只停在定义。因为 ReAct 真正的价值，就是让系统有机会被 observation 改变，而不是把整段推理一次性写死。"
        ]
    elif contains_any(question, "任务拆分粒度"):
        quick = "任务拆太细会让协调成本爆掉，拆太粗又会让模型在一个步骤里背太多包袱。"
        paragraphs_list = [
            "我通常用两个标准看拆分粒度：第一，这一步有没有清晰输入输出；第二，拆开以后能不能明显降低上下文复杂度。如果两者都没有，那硬拆通常只是增加调度成本。",
            "拆太细最常见的问题是节点很多、状态很多、debug 很痛苦；拆太粗的问题则是一个节点里既要规划又要执行还要校验，最后 prompt 很难写稳。DeepSearch 这套按段落规划、按段落搜索、按段落反思的粒度，我觉得就挺合适。",
            "所以我在面试里会把拆分粒度讲成一个平衡题，不会答成‘越细越高级’。"
        ]
    elif contains_any(question, "LangGraph", "状态快照", "构建 Agent 有哪几种方式"):
        quick = "我会把 LangGraph 的优势讲成两点：状态显式、流程可控。"
        paragraphs_list = [
            "LangChain 更偏链式拼装，LangGraph 则把节点、边和状态都显式拉出来，所以一到多步骤、可恢复、可观测的 Agent 场景，后者会更顺手。它的核心价值不是名字更酷，而是你终于能把状态和流程图真正画出来。",
            "状态快照的意义也很直接，就是你不需要把‘做到哪一步了’全靠 prompt 记住，而是能在图运行的过程中显式落一份状态。DeepSearch 公开 demo 虽然没用 LangGraph，但它的 <code>State</code> 和 node pipeline，本质上就在手写这种思路。",
            "所以这类题我会先讲为什么很多人从 LangChain 转到 LangGraph，再补它怎么落地。这样听起来会比背框架特性更自然。"
        ]
    elif contains_any(question, "一直调用错误的工具", "修复策略"):
        quick = "工具乱调本质上是三个问题：边界没写清、观测没回清、失败没约束住。"
        paragraphs_list = [
            "如果模型总调错工具，我不会先怪模型，而是先检查工具 description、schema 和错误回传。因为很多时候不是模型不懂，而是你把工具暴露得像宣传页，不像操作说明书。",
            "修复上我一般先做三件事：把工具边界写得更具体，给失败结果一个结构化错误码或失败原因，再加几条负例提醒模型什么情况下别调。到了线上，还要做调用频次监控，不然问题会一直重复放大。",
            "所以我会把这题答成一个诊断题，而不是一句‘改 prompt’。工具调用不准，往往是系统协同出了问题。"
        ]
    elif contains_any(question, "自动重试", "报错信息"):
        quick = "工具失败后能不能自动重试，关键不在‘重试’两个字，而在失败信息有没有可操作性。"
        paragraphs_list = [
            "如果错误信息只是‘failed’，模型基本帮不上忙；如果错误里能明确告诉它缺了哪个参数、权限不足还是超时，它才有机会做一次有意义的修正。所以我很在意 observation 的可读性，而不是只在 prompt 里写一句‘失败后请重试’。",
            "自动重试我也不会无限开。参数缺失、格式问题这类可以重试一到两次；权限错误、资源不存在这类就应该尽快停下来，别让系统在错误路径上越跑越远。",
            "所以这题我会强调：报错信息要结构化，重试要分错误类型，别把所有失败都当成同一种事。"
        ]
    elif contains_any(question, "并发调用多个工具", "依赖关系"):
        quick = "能并发的不代表应该一起发，关键看后一个工具是不是依赖前一个工具的输出。"
        paragraphs_list = [
            "如果多个工具彼此独立，比如查天气和查汇率，那并发很自然；但如果一个工具的输入依赖另一个工具的输出，比如先查用户 ID 再拉订单详情，就得显式建依赖，不能为了快把逻辑打碎。",
            "所以我一般会先把工具图画出来，哪些是 fan-out，哪些是串行依赖。真正靠谱的 agent orchestration，不是并发越多越好，而是你知道哪些步骤必须等，哪些步骤可以一起跑。",
            "这类题我很喜欢顺手补一句：并发设计其实就是数据依赖设计。把这句话说出来，思路就清楚了。"
        ]
    elif contains_any(question, "超时、重试、熔断"):
        quick = "这三个机制最好分开看：超时是止损，重试是自愈，熔断是防雪崩。"
        paragraphs_list = [
            "工具调用链一长，最怕一个慢工具把整条链拖死，所以超时一定要先有。重试则要看错误类型，网络抖动和 5xx 可以试，参数错了就别试。熔断更偏系统保护，当某个工具持续失败时，要敢于临时停用，不然整条 agent 服务都会被拖进去。",
            "我自己回答这题会特别强调观测，因为没有调用耗时、失败率和错误码统计，你其实很难把这三件事调对。很多系统不是不会重试，而是乱重试。",
            "所以这题的重点不是把名词说全，而是知道它们分别解决什么问题，又该怎么配在一起。"
        ]
    elif contains_any(question, "更高效的上下文压缩"):
        quick = "除了截断，真正好用的办法通常是摘要、蒸馏和预算分配。"
        paragraphs_list = [
            "纯截断的好处是简单，但它对长链路任务太粗暴了。更高效的办法通常是先做摘要，把低价值细节压缩掉；或者只把对当前子任务真正相关的证据保留在近场，把其他内容沉到长期层。",
            "Miniclaw 的 <code>MemoryConsolidator</code> 就很像这种思路，它不是直接删旧消息，而是按 token 预算把历史归档成 <code>HISTORY.md</code> 和 <code>MEMORY.md</code>。这比一刀切截断稳得多。",
            "所以我回答这题时会强调一句：压缩不是少放一点，而是把不同层级的信息放到不同地方。"
        ]
    elif contains_any(question, "上下文污染"):
        quick = "上下文污染最可怕的地方，是早期错误会被系统当成后续事实一直带着走。"
        paragraphs_list = [
            "避免上下文污染，我一般从三层做。输入层先标记不可信内容，执行层别把失败 observation 直接升格成事实，持久化层则要避免把 runtime metadata、错误中间结论或一次性结果永久写进长期记忆。",
            "Miniclaw 里 <code>_save_turn()</code> 把 runtime context tag 剥离、空 assistant message 不落盘，这些都是很典型的状态卫生设计。它们看起来不炫，但对长对话特别重要。",
            "所以我会把这题讲成‘防错误扩散’，而不是只说‘少带历史’。历史不是问题，脏历史才是。"
        ]
    elif contains_any(question, "to-do list", "工作记忆"):
        quick = "多步任务里最怕的是模型每一轮都重新想一遍，结果越想越散。"
        paragraphs_list = [
            "所以我一般会显式给它一份轻量工作记忆，比如当前目标、已完成步骤、待做事项和关键约束。这样模型每一轮不是从零开始，而是在一个受控状态上继续推进。",
            "这件事既可以放在显式状态里，也可以放在 prompt 里，但我更偏状态化。因为 prompt 容易越写越长，状态则更适合做增量更新。DeepSearch 的 <code>State</code>、<code>latest_summary</code> 和 <code>reflection_iteration</code>，本质上就在做这件事。",
            "所以这题回答时，我会强调‘让模型少重新思考，更多沿着状态推进’，听起来会很像真的做过系统。"
        ]
    else:
        quick = "Agent 题我一般先看它是在问编排、工具、状态，还是可靠性。"
        paragraphs_list = [
            "Agent 系统的问题很多，但底层绕不开几件事：任务怎么拆、工具怎么接、状态怎么记、失败了怎么停。只要抓住这四层，很多题就不会答散。",
            "我回答这类题时很少先背框架定义，而是先说它解决了哪个工程矛盾，再补实现方式。因为 Agent 真正难的，从来不是名字，而是流程一长以后怎么不失控。",
            "所以这组题最稳的节奏就是：先讲目标，再讲机制，最后讲你愿意接受什么代价。"
        ]
    return compose_auto_item(
        section_title=section_title,
        subsection_title=subsection_title,
        question=question,
        quick_answer=quick,
        intent="面试官一般在看你有没有把 Agent 当成一个可编排、可观测、可降级的系统来理解。",
        paragraphs_list=paragraphs_list,
    )


def build_memory_auto_item(section_title: str, subsection_title: str | None, question: str) -> dict[str, object]:
    if contains_any(question, "情节记忆", "语义记忆"):
        quick = "短期、长期、情节、语义这几类记忆，最好按‘保留多久、保留什么形态’来区分。"
        paragraphs_list = [
            "短期记忆更像工作台，服务当前任务推进；长期记忆是跨会话还会复用的稳定事实；情节记忆偏事件轨迹，强调发生过什么、顺序如何；语义记忆则更像从很多经历里沉淀出来的抽象知识。",
            "我一般不会把这几类记忆硬塞进一个库里，因为它们的读写频率和清理策略都不一样。像 Miniclaw 把 <code>Session</code>、<code>HISTORY.md</code> 和 <code>MEMORY.md</code> 分开，本质上就是在做这种分层。",
            "所以这题最关键的不是背名词，而是能不能说清这些层为什么不能混。"
        ]
    elif contains_any(question, "向量记忆库", "结构化记忆"):
        quick = "向量记忆适合模糊语义找回，结构化记忆适合强约束、可更新和一致性要求高的事实。"
        paragraphs_list = [
            "如果记忆更像模糊经历、自然语言片段、用户说话风格，向量库比较顺手；如果记忆更像账号状态、权限、订单、偏好配置这类强结构事实，我更愿意放数据库，因为一致性和更新语义更清楚。",
            "很多系统一开始把所有记忆都扔进向量库，后面最先出问题的就是去重、更新和冲突处理。所以我更喜欢按记忆类型选存储，不会默认一种存储包打天下。",
            "这题我通常会加一句：记忆系统设计的关键不是‘有没有向量库’，而是有没有把事实类型分开。"
        ]
    elif contains_any(question, "重复存储", "语义合并"):
        quick = "同一件事重复说了很多次时，我一般不主张重复存，而是做语义合并或版本更新。"
        paragraphs_list = [
            "重复存储的好处是简单，但坏处也很明显，后面检索时会越来越像在垃圾堆里翻东西。更稳的做法是把内容拆成小的 memory item，再按语义相似度、时间戳和事实字段做合并或更新。",
            "如果信息前后完全一致，可以去重；如果是同一主题的新版本，就别做简单去重，而要保版本关系。像用户偏好这种会变化的内容，我更愿意存‘最近一次确认时间’，而不是假装它永远稳定。",
            "所以这题最重要的是讲清楚：重复不等于冗余，关键看它是同一事实的重复，还是同一主题的新状态。"
        ]
    elif contains_any(question, "遗忘", "老化", "降权"):
        quick = "记忆不能只管写，不管忘。全保留最大的代价不是存储，而是后面越来越难读。"
        paragraphs_list = [
            "所谓遗忘，不一定是物理删除，也可以是降权、归档、摘要化或者只在特定条件下再读。因为很多旧记忆不是完全没用，而是没必要每次都带回当前上下文。",
            "我通常会按稳定性和最近使用情况来处理。稳定事实可以久一点，一次性任务状态和短期上下文就该更快退场。Miniclaw 的 consolidation 其实就是一种很实用的‘不删，但降到长期层’。",
            "所以这题我会强调，好的 memory 设计一定同时包含写入策略和遗忘策略，两者少一个都不完整。"
        ]
    elif contains_any(question, "多用户", "隔离"):
        quick = "多用户场景里，记忆隔离是先决条件，不是优化项。"
        paragraphs_list = [
            "多用户记忆空间如果不隔离，最危险的不是性能，而是直接串号。用户 A 的长期偏好、任务历史和权限上下文一旦被用户 B 读到，问题就不是回答质量，而是安全事故。",
            "所以我一般会先做三层隔离：存储命名空间隔离、检索条件隔离、上下文注入隔离。也就是说，不只是底层分库分表，连回灌 prompt 时都要明确当前租户边界。",
            "这题面试里特别适合补一句：多用户 memory 的第一目标不是更聪明，而是别串。这个表态会很稳。"
        ]
    elif contains_any(question, "缓存策略", "cache"):
        quick = "缓存不是把什么都存一份，而是只缓存‘重算贵、变化慢、命中高’的那部分。"
        paragraphs_list = [
            "我通常会把缓存和记忆分开讲。缓存更关注性能，适合存计算代价高但短期内不会变的内容，比如 embedding 结果、热门检索结果、工具返回的短期稳定数据。记忆则是为了跨轮复用，不是为了这一次更快。",
            "哪些不适合 cache 也要敢说，比如高时效数据、强个性化结果和带权限约束的敏感内容，这些缓存不好很容易出错甚至泄露。",
            "所以这题最关键的一句话是：cache 优化的是速度，memory 维护的是连续性。两者别混。"
        ]
    else:
        quick = "Memory 题我一般会先讲‘写入门槛’和‘读取选择性’，这两件事比存储名字更重要。"
        paragraphs_list = [
            "很多记忆系统一开始的问题，不是不会存，而是太爱存、太爱全量读。结果就是长期层越来越脏，当前上下文越来越乱。",
            "所以我回答 memory 题时，通常先看这条信息值不值得长期保留，再看读取时有没有必要把它带回当前轮。只要把这两步说清楚，很多记忆设计题就不会答偏。",
            "我自己很认同的思路一直是：把不同生命周期的信息放到不同层，而不是寄希望于一个万能记忆库。"
        ]
    return compose_auto_item(
        section_title=section_title,
        subsection_title=subsection_title,
        question=question,
        quick_answer=quick,
        intent="面试官通常在看你会不会把 memory 当成有生命周期、有写入门槛、有读取成本的系统来设计。",
        paragraphs_list=paragraphs_list,
    )


def build_llm_auto_item(section_title: str, subsection_title: str | None, question: str) -> dict[str, object]:
    if contains_any(question, "BPE", "WordPiece", "Token 是怎么生成的"):
        quick = "Token 不是字也不是词，它是 tokenizer 切出来的子词单元。"
        paragraphs_list = [
            "我一般会先把这题讲得很直白：模型真正看到的不是原始字符串，而是一串 token id。token 可以是一个字、半个词、一个常见词片段，具体怎么切取决于 tokenizer。",
            "BPE 的思路是从更细粒度开始，不断合并高频片段；WordPiece 也会做子词切分，但更强调哪种合并对语言模型概率提升更大。两者目的都一样，就是在词表大小和表达能力之间找平衡。",
            "所以这题我不会一上来背算法细节，而是先讲为什么大模型不直接看字。因为只要这个问题想明白，后面很多上下文长度、token 成本和多语言处理的问题就都串起来了。"
        ]
    elif contains_any(question, "Q、K、V", "Self-Attention", "同一个 Token 的 Q、K、V"):
        quick = "Self-Attention 的核心是让每个 token 都能按当前任务动态地看其他 token。"
        paragraphs_list = [
            "Q、K、V 这套设计不是为了显得复杂，而是把‘我现在想找什么’、‘别人身上有什么线索’和‘最后拿什么信息回来’拆成了三件事。Q 更像查询，K 更像索引，V 才是最终被聚合的内容。",
            "同一个 token 的 Q、K、V 不一样，也很正常。因为它在不同角色下需要表达的信息不同：当它发起注意时和当它被别人注意时，本来就不该是同一组表示。",
            "所以我讲 attention 时最喜欢先用‘动态加权读上下文’这个直觉，再补矩阵形式。这样听起来不会像在背课本。"
        ]
    elif contains_any(question, "√dk", "为什么要除"):
        quick = "除以 <code>√dk</code> 是为了别让点积在高维下放大得太快，最后把 softmax 压到几乎只有 0 和 1。"
        paragraphs_list = [
            "如果不做缩放，维度一高，Q 和 K 的点积数值就会越来越大，softmax 会变得很尖，梯度也会更不稳定。你可以把它理解成模型太快把注意力赌死在少数几个位置上。",
            "为什么是 <code>dk</code> 的平方根，不是别的数？因为在常见独立同分布假设下，点积的方差会跟维度成比例增长，除以 <code>√dk</code> 正好是一个比较自然的尺度校正。",
            "这题我会讲成数值稳定性问题，而不是只背一个公式。这样更容易让面试官觉得你是真的懂。"
        ]
    elif contains_any(question, "Multi-Head Attention", "多个 head", "MHA、MQA、GQA", "KV Cache"):
        quick = "多头的价值，是让模型在不同子空间里同时看不同关系；MQA、GQA 则是在这个基础上继续压 KV 成本。"
        paragraphs_list = [
            "Multi-Head Attention 可以理解成让模型别只用一种相似度去看上下文，而是在不同头里分别看位置关系、语义关联、句法模式这些不同线索。头多不是为了平均分任务，而是给模型更多表示自由度。",
            "MQA 和 GQA 是更工程化的改法，核心都在省 KV cache。MQA 让很多 query 头共享同一组 K/V，最省，但表达能力可能掉得更明显；GQA 是折中，让一组 query 头共享一组 K/V，所以通常能在效果和显存之间拿到更好的平衡。",
            "所以这题我会把前半段讲表达能力，把后半段讲推理成本。理论和工程最好一起说。"
        ]
    elif contains_any(question, "长距离依赖", "RNN", "动态加权"):
        quick = "Attention 比 RNN 强的地方，不是它更会记，而是它能直接看远处，不需要把信息一站一站传过去。"
        paragraphs_list = [
            "RNN 处理长距离依赖时，信息要沿着时间步一步步传，路径很长，梯度也更容易衰减。Attention 则是当前 token 可以直接和远处 token 建联系，所以长距离信息的路径更短。",
            "说它是动态加权也很贴切，因为每次注意力权重都取决于当前输入，不是固定模板。模型会根据这次任务需要，临时决定该多看哪几个位置。",
            "这类题我一般会顺手补一句：Attention 的代价是计算和显存都更贵，尤其序列很长时。所以它不是白拿的。"
        ]
    elif contains_any(question, "时间复杂度", "FlashAttention", "Sparse Attention", "线性 Attention"):
        quick = "标准 self-attention 的瓶颈很明确，就是序列长度一上来，计算和显存都按平方涨。"
        paragraphs_list = [
            "标准 self-attention 对长度 <code>n</code> 的序列，常见理解就是计算和中间注意力矩阵都要碰到 <code>n²</code> 量级。所以一到长上下文，瓶颈就很快从模型参数变成 attention 本身。",
            "FlashAttention 主要是在不改数学定义的前提下，优化内存读写和分块计算，让显存更省、速度更快；Sparse Attention 则是直接少看一部分位置；线性 Attention 更进一步，想办法把二次复杂度近似成线性。",
            "所以我会把这题讲成三种方向：同义计算更高效、只算一部分、或者改近似形式。这样结构会很清楚。"
        ]
    elif contains_any(question, "RoPE", "外推", "绝对位置编码"):
        quick = "RoPE 的好处，是把位置信息编码成一种相对关系，长上下文泛化通常会比绝对位置编码更顺。"
        paragraphs_list = [
            "我不会先上复数旋转的公式，而是先讲直觉：RoPE 让不同位置上的向量在旋转后的空间里保留相对位置信息，所以模型更容易学到‘两个 token 相隔多远’这件事。",
            "相比绝对位置编码，它在长上下文和相对距离建模上通常更自然一些。至于外推，本质上是在让训练时见过的位置模式，尽量平滑地延到更长的上下文里，但这件事不是免费午餐，超太远还是会掉。",
            "所以我回答这题时，通常会把 RoPE 讲成‘相对位置更友好’，再补外推和数值边界。"
        ]
    elif contains_any(question, "Pre-Norm", "Post-Norm", "Encoder-Only", "Decoder-Only", "Encoder-Decoder"):
        quick = "这类题我会先抓训练稳定性和任务形态，不会只背架构名字。"
        paragraphs_list = [
            "Pre-Norm 通常更稳，是因为残差路径上的梯度更容易传；Post-Norm 在深层网络里更容易训练不稳。这个判断很工程化，很多大模型最后偏向 Pre-Norm，本质上也是为了训练更省心。",
            "架构选型也是同样逻辑。Encoder-Only 更适合理解和判别类任务，Encoder-Decoder 对输入输出映射明确的任务很自然，Decoder-Only 则因为自回归生成统一、扩展性强，成了大模型主流。",
            "所以这题最稳的节奏是：先说它们分别擅长什么，再说为什么今天很多大模型会偏向某一种。"
        ]
    elif contains_any(question, "幻觉", "涌现能力", "Scaling Laws", "解码策略", "Temperature", "不知道"):
        quick = "训练与推理这组题，我一般会按‘能力从哪来、错误为什么会发生、推理时怎么控’这条线来讲。"
        paragraphs_list = [
            "幻觉常见来源我会讲成几类：训练数据本身有噪声、模型只学到相关性没学到事实校验、推理时上下文不够或被污染。降低幻觉的办法也别只说一个，要把 RAG、约束、校验、状态卫生一起讲。",
            "涌现和 scaling laws 我不会讲得太玄。更实在的说法是：参数、数据、算力到了一定规模后，某些能力会突然可用，而 scaling laws 告诉我们很多性能提升并不是拍脑袋，而是有连续规律可循。",
            "解码策略和 temperature 则是推理阶段的控制杆。Greedy 更稳，采样更灵活；temperature 越低越保守，越高越发散。模型‘不知道自己不知道’，很多时候就是生成置信和事实置信没有被显式校准开。"
        ]
    else:
        quick = "LLM 原理题我一般先讲直觉，再补一个公式或复杂度锚点，最后回到工程代价。"
        paragraphs_list = [
            "这类题最怕一上来就堆术语，结果把自己也讲乱。我通常会先用一句人话把概念翻出来，再补关键机制，最后说它为什么在真实系统里重要。",
            "只要你能把‘为什么这么设计’和‘不这么设计会怎样’讲出来，面试官通常就已经知道你不是只会背定义。",
            "所以我在这组题里的策略一直很一致：先讲因果，再讲公式，最后讲代价。"
        ]
    return compose_auto_item(
        section_title=section_title,
        subsection_title=subsection_title,
        question=question,
        quick_answer=quick,
        intent="面试官通常在看你能不能把公式背后的直觉、工程代价和任务适配讲顺。",
        paragraphs_list=paragraphs_list,
    )


def build_vector_db_auto_item(section_title: str, subsection_title: str | None, question: str) -> dict[str, object]:
    if contains_any(question, "IVF_FLAT", "HNSW"):
        quick = "IVF_FLAT 更像分桶后再精查，HNSW 更像在近邻图里一路跳过去。"
        paragraphs_list = [
            "IVF_FLAT 的思路是先把向量分到若干簇里，查询时只进部分簇再做精确比对；HNSW 则是预先建好多层近邻图，查询时沿图快速逼近目标。一个更像先分区再搜，一个更像顺着图找路。",
            "所以两者的适用场景也不一样。IVF_FLAT 更适合大规模但对构建成本敏感的场景，HNSW 往往在高召回和低延迟上表现很好，但图构建和内存占用也更重。",
            "这题我会重点讲检索路径差异，而不是只背优缺点。"
        ]
    elif contains_any(question, "标量过滤", "过滤下推", "后过滤"):
        quick = "过滤下推和后过滤的区别，本质上是在问过滤发生在 ANN 之前还是之后。"
        paragraphs_list = [
            "过滤下推的好处是能让 ANN 只在满足条件的候选里搜，效率通常更高；后过滤更简单，但如果先召回再删，可能删到最后剩不下几个有效结果。",
            "所以如果过滤条件很强、业务又要求结果严格满足条件，我更偏向过滤下推。后过滤更适合条件没那么强、或者底层索引不方便配合的时候。",
            "这题说到底是在考你有没有把‘相关’和‘合规’两件事同时想到。"
        ]
    elif contains_any(question, "PQ 量化", "量化"):
        quick = "PQ 量化的核心是拿更少的比特去近似原向量，换存储和速度。"
        paragraphs_list = [
            "它的好处很直接，向量库大到一定规模时，存储和内存压力会先爆。量化就是用更便宜的表示去顶住这个成本，所以在亿级向量场景尤其常见。",
            "代价当然也有，就是相似度计算不再那么精确，召回通常会有一些损失。所以是否值得上量化，关键看你的业务能接受多少精度回退。",
            "所以我会把这题讲成典型的空间换精度问题。"
        ]
    else:
        quick = "向量数据库题我一般先看它问的是索引、过滤、更新，还是成本。"
        paragraphs_list = [
            "很多向量库题表面上是产品选型，底层其实都绕不开三个问题：怎么更快找到近邻、怎么在业务过滤条件下还保持召回、怎么在数据持续变化时不把索引拖垮。",
            "所以我回答时通常会先讲核心结构，再讲更新和维护成本。因为线上系统最怕的不是离线 demo 慢一点，而是更新一多、过滤一强，整套检索开始不稳定。",
            "这组题我一般会把它答成工程选型题，而不是算法定义题。"
        ]
    return compose_auto_item(
        section_title=section_title,
        subsection_title=subsection_title,
        question=question,
        quick_answer=quick,
        intent="面试官通常在看你有没有把向量检索当成一个真实索引系统，而不是只记住几个产品名字。",
        paragraphs_list=paragraphs_list,
    )


def build_prompt_auto_item(section_title: str, subsection_title: str | None, question: str) -> dict[str, object]:
    if contains_any(question, "Chain-of-Thought", "CoT"):
        quick = "CoT 最有价值的地方，不是让模型话变多，而是把复杂任务拆成中间步骤。"
        paragraphs_list = [
            "简单题目往往一步就够，但一到多约束、多跳推理、长流程任务，中间步骤显式化通常能让模型少跳步。CoT 的意义就在这里。",
            "不过我也不会把 CoT 讲成万能钥匙。它会增加 token 成本，有时还会把模型本来不会的东西更流畅地说错。所以我会把它讲成提升复杂任务可解性的办法，不是无脑默认配置。",
            "这题最稳的答法就是别只说‘因为让模型一步一步想’，还要补一句代价是什么。"
        ]
    elif contains_any(question, "Zero-shot CoT", "Few-shot CoT", "Self-Consistency"):
        quick = "这三者的差别，本质上是你给不给示例，以及要不要让模型多采样再投票。"
        paragraphs_list = [
            "Zero-shot CoT 更轻，适合模型本身已经很强时直接拉一下推理链；Few-shot CoT 则是在你希望模型学某种解题模式时更稳；Self-Consistency 是再往前一步，不只看一条推理，而是多采样几条再投票。",
            "所以选哪种，不是看谁更高级，而是看任务难度、成本预算和稳定性要求。样例很贵时，不一定值得上 Few-shot；结果波动很大时，自一致性反而可能更值。",
            "我一般会把这题讲成成本和稳定性的平衡。"
        ]
    elif contains_any(question, "系统提示词", "用户提示词", "高质量系统提示词"):
        quick = "System Prompt 更像行为边界和长期规则，User Prompt 更像当前任务输入。"
        paragraphs_list = [
            "我通常把 system prompt 看成高优先级的长期合同，负责角色、边界、输出风格和安全规则；user prompt 则更像本轮任务本身。两者如果职责不清，后面很容易互相打架。",
            "高质量 system prompt 最重要的不是写得长，而是边界清楚、优先级清楚、负面约束清楚。Miniclaw 里对不可信 web 内容和 runtime metadata 的说明，其实就很像在做这种长期规则。",
            "所以这题别答成‘system 更重要，user 也重要’这种空话，直接说各自负责什么会更稳。"
        ]
    elif contains_any(question, "工具而不是胡乱调用", "Few-shot 示例的选取策略", "Prompt 的有效性"):
        quick = "Prompt 工程最容易被低估的地方，是它其实在定义任务协议，不只是在润色语言。"
        paragraphs_list = [
            "在 Agent 场景里，prompt 不只是让回答更顺，而是在告诉模型什么时候该动、什么时候该停、失败后该怎么处理。所以我会把工具选择、few-shot 选例、版本评估这些都放在一个体系里看。",
            "Few-shot 选例我更看重覆盖典型错误模式，而不只是随机抽几条最像的；多轮对话里 system prompt 的确会被稀释，所以需要周期性重申关键规则，或者把核心状态外置，不全靠 prompt 维持。",
            "这题我最喜欢补的一句话是：prompt 不是咒语，它更像接口协议。把这句话讲出来，很多追问就好接了。"
        ]
    else:
        quick = "Prompt 题我一般先讲它想控制哪件事：推理、风格、工具选择，还是安全边界。"
        paragraphs_list = [
            "好的 prompt 不只是措辞好看，而是任务目标、输入边界、输出格式和失败约束都说清楚了。只要这几层职责分得清，prompt 往往就不会乱。",
            "我回答这类题时会尽量少讲玄学，多讲评估和误差类型。因为 prompt 到底有没有变好，最后还是要回到真实样本和错误分析。",
            "所以这组题最稳的方式还是：先明确目标，再讲写法，最后讲怎么验。"
        ]
    return compose_auto_item(
        section_title=section_title,
        subsection_title=subsection_title,
        question=question,
        quick_answer=quick,
        intent="面试官通常在看你会不会把 prompt 当成任务协议和系统边界的一部分，而不是只会写几句漂亮话。",
        paragraphs_list=paragraphs_list,
    )


def build_tuning_auto_item(section_title: str, subsection_title: str | None, question: str) -> dict[str, object]:
    if contains_any(question, "A 和 B", "初始化"):
        quick = "LoRA 里常见做法是让一个矩阵先近似零影响，确保训练一开始别把原模型砸坏。"
        paragraphs_list = [
            "这题我不会只背初始化名字，我会先讲目的。LoRA 一开始最好让增量更新接近零，这样模型刚开始训练时，等价于还在原模型附近，不容易一上来就把行为带偏。",
            "所以常见做法会让一侧初始化成接近零的形式，另一侧按常规小随机值来。核心点不是记住谁零谁随机，而是理解为什么训练初期要尽量温和。",
            "这种题我一般会顺手补一句：参数化方式服务的是稳定训练，不是为了显得花哨。"
        ]
    elif contains_any(question, "QLoRA", "NF4"):
        quick = "QLoRA 的关键，不是 LoRA 本身，而是把底座模型量化后还尽量保住微调效果。"
        paragraphs_list = [
            "QLoRA 的思路很实用：底层大权重量化，训练时主要学 LoRA 增量，这样显存压力会小很多。NF4 则是为了更贴近权重分布的量化格式，让低比特表示下的误差别太离谱。",
            "所以我回答这题时会把重点放在‘为什么它能省显存还能基本可用’，而不是只背全称。",
            "真正的 trade-off 也要提，就是量化让训练门槛下降了，但稳定性和效果上限还是会受一些影响。"
        ]
    elif contains_any(question, "Rank", "target_modules", "batch_size", "seq_len", "OOM", "Merge", "灾难遗忘"):
        quick = "LoRA 这组工程题，本质上都在问你怎么在效果、显存和稳定性之间做平衡。"
        paragraphs_list = [
            "Rank 越大，表示能力通常越强，但参数和算力也会上去；target_modules 选得太少，模型学不到关键变化，选太多又会让训练成本抬高。batch 和 seq_len 则直接决定显存压力，所以 OOM 时常见做法就是减小微批、开梯度累积、混合精度，必要时再做更重的并行。",
            "Merge 的前提我也会顺手提一下：如果你确认这套 LoRA 权重就是要常驻推理，而且和底模版本匹配，merge 可以省掉运行时额外开销。灾难遗忘的解法则更偏数据和训练策略，比如混入通用数据、降低学习率、分阶段训练。",
            "所以这组题别拆得太碎，抓住‘资源预算和能力预算一起调’这条主线，回答会很顺。"
        ]
    elif contains_any(question, "DPO 的损失函数"):
        quick = "DPO 这题重点不是把公式背下来，而是知道它在直接比较 chosen 和 rejected。"
        paragraphs_list = [
            "我一般会先说直觉：DPO 想让模型在同一个 prompt 下，更偏向被偏好的答案，远离被拒绝的答案，所以它优化的是两者相对概率差，而不是单独把某条答案抬很高。",
            "公式里的核心成分无非几件事：当前策略、参考策略、chosen/rejected 的对数概率差，以及一个控制尺度的系数。你如果把这几个角色讲清楚，公式自然就不难了。",
            "所以这题最稳的节奏是先讲比较逻辑，再写公式，而不是先把符号砸出来。"
        ]
    elif contains_any(question, "PPO 在 RLHF 中的完整流程", "Reward Model"):
        quick = "PPO 版 RLHF 最重的地方，就是你要同时维护策略、奖励信号和训练稳定性。"
        paragraphs_list = [
            "我会把 PPO 在 RLHF 里的流程讲成四步：先收偏好数据训练 reward model，再让当前策略生成样本，用 reward model 打分，然后用 PPO 约束策略别一下子跑太远。整个过程其实很像在一边学奖励、一边学策略，还要一边防崩。",
            "Reward model 本质上是在学‘哪种回答更符合人类偏好’，所以它通常吃的还是成对偏好数据。真正麻烦的地方，不是公式，而是 reward model 一旦偏了，后面的策略也会跟着偏。",
            "所以我回答这题时，通常会强调为什么 PPO 工程成本大，也就顺手解释了为什么后来很多人更偏 DPO、GRPO 这种更轻的方案。"
        ]
    elif contains_any(question, "DAPO"):
        quick = "我会把 DAPO 讲成在 GRPO 这类思路上继续做训练稳定性和效率改良。"
        paragraphs_list = [
            "具体实现细节不同论文会不一样，但这类方法共同想解决的，通常都是方差、效率和稳定性问题。也就是说，方向不是推翻 GRPO，而是让组内相对比较这套训练更好用。",
            "所以面试里我不会装作自己把每篇论文细节都背熟了，我会先讲它为什么要出现，再讲它大致改哪几件事。这样更真实，也更不容易被追细节时崩掉。",
            "如果面试官继续追，我会把话题拉回具体训练目标和稳定性收益，而不是死背论文缩写。"
        ]
    else:
        quick = "微调与对齐题我一般先分清它是在问参数高效微调、偏好优化，还是 RL 训练链。"
        paragraphs_list = [
            "这组题如果不先分层，很容易越答越乱。LoRA/QLoRA 更多是在问怎么便宜地学；DPO/PPO/GRPO 则在问怎么把偏好信号转成训练目标。",
            "我回答时通常会抓两个点：一个是优化对象到底是谁，另一个是代价在哪。只要这两件事说清楚，大部分追问都能接住。",
            "所以这组题最怕的不是不会背定义，而是把不同训练范式混成一锅。"
        ]
    return compose_auto_item(
        section_title=section_title,
        subsection_title=subsection_title,
        question=question,
        quick_answer=quick,
        intent="面试官通常在看你能不能把训练目标、资源成本和稳定性风险放到一起讲。",
        paragraphs_list=paragraphs_list,
    )


def build_protocol_auto_item(section_title: str, subsection_title: str | None, question: str) -> dict[str, object]:
    if contains_any(question, "MCP", "Function Calling", "A2A", "SSE", "stdio", "Skills"):
        quick = "这组协议题最重要的不是背全称，而是把层级分清：动作接口、工具接入、Agent 协作。"
        paragraphs_list = [
            "Function Calling 更像模型和单个动作接口之间的契约；MCP 更像统一的工具接入协议，让外部能力接起来更标准；A2A 则是 Agent 和 Agent 之间怎么交接任务、传状态、回结果。只要这三层分清，很多题自然就不乱了。",
            "至于通信方式，stdio 更偏本地进程集成，链路短、实现简单；SSE 更适合远端长连接流式传输，但在双向交互、网络抖动和连接管理上会有局限。特定推理模型不支持 MCP，很多时候也不是‘不会’，而是它没有被训练成稳定遵守这套协议或者运行环境根本接不上。",
            "所以我会把这组题答成协议分层题，而不是名词解释题。这样更像工程视角。"
        ]
    else:
        quick = "协议题我一般先看它问的是连接方式、能力边界，还是格式统一。"
        paragraphs_list = [
            "这类问题的共同点都很现实：怎么把外部能力安全、稳定、统一地接到模型前面来。只要协议边界没讲清，后面工具越多越乱。",
            "所以我通常会先讲为什么要标准化，再讲代价，比如实现复杂度、兼容性和格式治理。因为协议本身不是目的，它是为了让生态别变成一堆手写胶水。",
            "这组题最稳的答法还是分层。别把工具、协议和 Agent 协作全搅在一起。"
        ]
    return compose_auto_item(
        section_title=section_title,
        subsection_title=subsection_title,
        question=question,
        quick_answer=quick,
        intent="面试官通常在看你能不能把工具调用、工具接入协议和多 Agent 协作协议分层理解。",
        paragraphs_list=paragraphs_list,
    )


def build_multi_agent_auto_item(section_title: str, subsection_title: str | None, question: str) -> dict[str, object]:
    if contains_any(question, "Router", "固定规则分发", "共享状态", "状态不一致", "冲突", "智能选择"):
        quick = "多 Agent 真正难的，从来不是多几个 agent，而是协调成本开始爆出来。"
        paragraphs_list = [
            "LLM Router 的好处是灵活，能根据任务语义动态分流；规则路由更稳、更可控，但覆盖面有限。到底选哪个，我一般看任务是否稳定、错误代价高不高，以及你能不能接受路由偶尔犯傻。",
            "多 Agent 共享状态时，我最担心的不是存哪里，而是谁对这份状态有写权限、冲突时谁说了算。没有清楚的 owner 和合并规则，系统很快就会出现状态不一致和互相覆盖。",
            "所以这组题我会一直围着一句话讲：多 Agent 的收益来自分工，代价来自协调。只要把这句话展开，很多问题就能自然接住。"
        ]
    else:
        quick = "多 Agent 的优势通常来自专业分工和并行，但复杂度也会同步上来。"
        paragraphs_list = [
            "单 Agent 的好处是简单、容易 debug；多 Agent 则更适合职责差异很大、并行收益明显或者上下文彼此污染严重的场景。它不是默认更高级，而是只有收益超过协调成本时才值得拆。",
            "任务分配、执行监控和结果聚合我一般会拆开讲，因为它们分别对应路由、运行控制和最终裁决。只要这三层中有一层没立住，多 Agent 系统就会很难管。",
            "所以我不太会在面试里把多 Agent 吹成银弹。我更愿意讲它在哪些条件下值得用，在哪些条件下反而是给自己找麻烦。"
        ]
    return compose_auto_item(
        section_title=section_title,
        subsection_title=subsection_title,
        question=question,
        quick_answer=quick,
        intent="面试官通常在看你会不会同时看到多 Agent 的分工收益和协调税。",
        paragraphs_list=paragraphs_list,
    )


def build_engineering_auto_item(section_title: str, subsection_title: str | None, question: str) -> dict[str, object]:
    if contains_any(question, "vLLM", "PagedAttention"):
        quick = "vLLM 真正厉害的地方，不只是算得快，而是把 KV Cache 用得更省。"
        paragraphs_list = [
            "PagedAttention 可以理解成把 KV cache 从‘必须是一大块连续显存’改成了‘分页面管理’。这样不同请求的缓存更容易复用和拼接，显存碎片问题会小很多。",
            "vLLM 的收益也不只来自这一点，它还会和连续批处理一起发挥作用，让请求进出更灵活，不用老等一整批凑齐。对线上服务来说，这比单纯离线 benchmark 漂亮更重要。",
            "所以这题我会把重点放在显存管理和服务吞吐，而不是只背一个新名字。"
        ]
    elif contains_any(question, "Continuous Batching", "静态批处理"):
        quick = "连续批处理和静态批处理的差别，本质上是请求能不能随时插队进来。"
        paragraphs_list = [
            "静态批处理通常要等一批请求凑齐再一起跑，逻辑简单，但延迟和资源利用率不一定好。连续批处理则允许请求在不同时间进入同一轮推理调度里，所以线上吞吐通常更漂亮。",
            "它的实现会更复杂，因为要处理请求长度不同、结束时间不同、KV cache 动态管理这些问题。也正因为这样，它更适合真正的服务场景，而不只是离线测速度。",
            "这题我一般会把它讲成调度策略差异，而不是只说谁快。"
        ]
    elif contains_any(question, "INT8", "INT4", "量化推理", "Speculative Decoding"):
        quick = "量化和投机采样都在做一件事：拿一点效果风险，去换明显的推理收益。"
        paragraphs_list = [
            "量化推理最直接的收益是省显存、省带宽、通常也更快，但精度损失要看模型和任务。推理任务越容错、模型越大，量化通常越划算；特别吃细微分数差的场景，就要更谨慎。",
            "Speculative Decoding 的思路也很工程化，让一个更小的草稿模型先跑几步，大模型再批量验证。这样如果草稿模型猜得准，整体速度就能上来。",
            "所以这两类技术我都会讲成典型的‘效果和性能做交换’，而不会说成没有代价的加速。"
        ]
    elif contains_any(question, "响应延迟高", "弹性伸缩", "监控指标", "Trace", "预热", "GPU OOM"):
        quick = "这组系统工程题我一般都先抓瓶颈，再讲观测和降级。"
        paragraphs_list = [
            "串行工具多、延迟高时，我会优先找有没有能并发的步骤、能不能做缓存、能不能更早流式返回一部分结果。弹性伸缩则更看排队长度、GPU 利用率、请求时延这些指标，不是简单看 CPU 高不高。",
            "监控和 Trace 我通常会一起讲，因为没有链路观测，你根本不知道时间和错误花在哪。预热的意义也一样，是为了别把第一批请求都浪费在模型加载和 kernel 初始化上。GPU OOM 则要分训练和推理看，能减 batch、减 seq、做分片、量化或卸载的路线都不一样。",
            "所以这类题我最喜欢补一句：没有观测，就没有优化。工程题讲这句话基本不会错。"
        ]
    elif contains_any(question, "GIL", "多线程", "asyncio", "事件循环", "列表和元组", "装饰器", "Lock", "RLock", "Semaphore", "C++", "GET", "POST", "WebSocket", "SSE"):
        quick = "Python 基础和网络协议这组题，我一般不背定义，直接讲运行机制和适用场景。"
        paragraphs_list = [
            "GIL 的重点不是‘Python 没多线程’，而是同一进程里同一时刻只有一个线程在执行 Python 字节码，所以 I/O 密集任务可以多线程，CPU 密集通常不划算。asyncio 则是事件循环驱动的协作式并发，更适合大量 I/O 等待。",
            "列表和元组一个更灵活、一个更稳定；装饰器本质上是函数包一层；Lock 和 RLock 的区别在于同一线程能不能重入。C++ 源码到可执行文件则按预处理、编译、汇编、链接一路走。HTTP 的 GET/POST、WebSocket/SSE 这些题，我也会直接按语义、连接方式和是否双向通信去讲。",
            "这类题别怕讲得朴素。只要机制和场景对应得上，面试官反而更容易觉得你是真的会用。"
        ]
    else:
        quick = "工程题我一般先判断瓶颈在算力、显存、调度，还是观测。"
        paragraphs_list = [
            "性能优化最怕一上来就上方案，不先定位瓶颈。因为推理慢、吞吐差、OOM、多工具串行，这些问题表面都像‘系统慢’，但解法完全不是一套。",
            "所以我会先讲观测，再讲优化，再讲降级。没有这三层，工程题很容易答成一堆散点技巧。",
            "这组题最稳的方式还是把它答成系统运行题，而不是概念题。"
        ]
    return compose_auto_item(
        section_title=section_title,
        subsection_title=subsection_title,
        question=question,
        quick_answer=quick,
        intent="面试官通常在看你有没有真实的服务意识，知道性能问题、稳定性问题和观测问题是同一条链。",
        paragraphs_list=paragraphs_list,
    )


def build_eval_auto_item(section_title: str, subsection_title: str | None, question: str) -> dict[str, object]:
    if contains_any(question, "Faithfulness", "Answer Relevance", "Context Precision", "BLEU", "ROUGE", "LLM-as-a-Judge", "Embedding 模型"):
        quick = "评测题最怕只盯一个总分，真正靠谱的是先把它拆层。"
        paragraphs_list = [
            "Faithfulness 更关心回答有没有被证据支撑，Answer Relevance 更关心回答是否真的在答用户的问题，Context Precision 则在看你召回进来的上下文是不是大部分都真有用。你一拆层，很多指标就都好理解了。",
            "BLEU、ROUGE 这类传统指标的问题也在这里，它们更像表面重叠度，不太懂事实对不对、证据有没有对齐。LLM-as-a-Judge 的好处是灵活，坏处是它本身也会带偏见，所以最好和人工抽检、规则指标一起用。",
            "Embedding 模型评估我也会放到同一套思路里，不是只看一个平均分，而是看它在你的检索任务类型上到底好不好用。"
        ]
    elif contains_any(question, "Agent 为什么比评估基础 LLM 更难", "过程指标", "幻觉水平", "benchmark"):
        quick = "Agent 比基础 LLM 更难评，是因为你不只要看结果，还得看它中间怎么走到这个结果。"
        paragraphs_list = [
            "基础 LLM 很多时候还能把问题抽成输入输出质量；Agent 一上工具、上状态、上长链路，中间步骤本身就会决定结果，所以过程指标也必须看，比如工具成功率、重试次数、循环率、证据覆盖度、状态恢复率。",
            "幻觉评估也是同理，不能只问最后一句像不像对的，而要看证据是不是缺、引用有没有对上、模型是不是把不确定内容讲成确定事实。项目里如果引用 LongBench、RAGTruth、LongMemEval，我也会把它们分别对应到长上下文、grounding 和 memory 连续性上。",
            "所以这题我通常会讲成‘结果指标 + 过程指标 + 标注口径’三件事缺一不可。"
        ]
    else:
        quick = "评测体系题我一般先问自己：我到底在评哪一层。"
        paragraphs_list = [
            "很多评测题一乱，根源都是没有先分层。检索、重排、生成、工具调用、长期记忆，本来就不是同一个问题，硬拿一个总分想覆盖一切，最后往往什么也解释不了。",
            "所以我回答这组题时，会先说对象，再说指标，再说标注来源。这样结构一立住，后面就不容易跑偏。",
            "这类题最稳的态度其实很简单：没有口径清楚的指标，就不要太早相信漂亮数字。"
        ]
    return compose_auto_item(
        section_title=section_title,
        subsection_title=subsection_title,
        question=question,
        quick_answer=quick,
        intent="面试官通常在看你会不会把评测拆成对象、指标和标注口径三层，而不是只会背 benchmark 名字。",
        paragraphs_list=paragraphs_list,
    )


def build_system_design_auto_item(section_title: str, subsection_title: str | None, question: str) -> dict[str, object]:
    if contains_any(question, "生产级的 AI Agent 系统架构"):
        quick = "我会先把系统拆成入口、编排、能力层、状态层和观测层，再顺着数据流讲。"
        paragraphs_list = [
            "用户请求进来先过网关做鉴权、限流和路由，再进入一个 orchestrator 创建 session 和状态上下文。接着 planner 判断这次是直接回答、RAG、工具链还是多阶段任务，真正的执行层再去调模型、工具、检索和记忆。",
            "执行过程里的 observation、tool result、错误信息和中间状态，我都会进 event log 或 state store，方便恢复和审计。最后由 response composer 组织回复，并把该留的东西写回短期或长期记忆，同时把 Trace 和指标送到监控层。",
            "我回答这题时一定会补故障路径，因为生产级系统不是 happy path 架构图画得漂亮就够了，超时、重试、降级和审计同样是主路径的一部分。"
        ]
    elif contains_any(question, "规划-执行-反思", "闭环如何实现"):
        quick = "闭环不是三个词排在一起，而是三种状态要能真的来回驱动。"
        paragraphs_list = [
            "规划阶段负责把大任务拆成子问题，执行阶段负责拿 observation，反思阶段负责判断信息够不够、方向偏没偏。如果反思只是一句总结，没有反过来改下一步动作，那它其实不算闭环。",
            "代码层面我更偏显式状态驱动。DeepSearch 的 <code>State</code>、<code>latest_summary</code>、<code>reflection_iteration</code> 就很像这种思路，反思不是写在空中，而是要写回状态里，驱动下一轮搜索。",
            "所以这题我会强调一句：闭环的本质不是多一个 prompt，而是中间状态真的改变了后续执行。"
        ]
    elif contains_any(question, "记忆如何分级管理", "缓存策略"):
        quick = "我会把多轮对话里的状态至少拆成工作记忆、长期事实和缓存三层。"
        paragraphs_list = [
            "工作记忆服务当前任务推进，放最近轮对话、当前待办、最近工具结果；长期事实放稳定偏好、长期约束和会反复用到的信息；缓存则只做性能优化，别和记忆混用。",
            "读取时也不要全量回灌，我会按当前任务类型动态拉需要的层。写入则更要设门槛，尤其别把一次性 observation 直接升格成长期事实。",
            "这题我会顺手拿 Miniclaw 的 <code>Session</code>、<code>HISTORY.md</code>、<code>MEMORY.md</code> 做类比，因为这套分层特别好讲。"
        ]
    elif contains_any(question, "向量数据库选型", "电商场景"):
        quick = "选型我不会先比产品名气，我先看托管方式、过滤能力、更新压力和预算。"
        paragraphs_list = [
            "电商场景一般会同时有高过滤需求、高更新频率和稳定性要求，所以我会特别看标量过滤做得怎么样、增量更新顺不顺、以及和现有服务栈的集成成本。",
            "如果团队偏自建、控制力强，Milvus、Qdrant 这类通常更容易深度定制；如果团队更看重托管和省运维，Pinecone 这类会更轻松。真正重要的不是谁‘最好’，而是谁和你的组织条件更匹配。",
            "所以这题我会把它答成一个组织约束下的工程选型题，而不是技术名词 PK。"
        ]
    elif contains_any(question, "Function Calling 的可靠性"):
        quick = "Function Calling 的可靠性，本质上靠的是 schema、观测和止损机制一起配。"
        paragraphs_list = [
            "我会先把工具 schema 和 description 写清楚，再给结果回传结构化错误，让模型知道这次是参数错、权限错还是超时。否则它只会在一个模糊错误里瞎重试。",
            "如果模型一直调用同一个错误工具，我不会只改 prompt，还会加行为监控和循环检测，必要时直接熔断这个工具或降级成人工确认。",
            "这题最稳的答法不是说‘我会让模型更聪明’，而是说‘我会让系统更不容易失控’。"
        ]
    elif contains_any(question, "动态持续更新方案", "增量文档", "旧文档过期"):
        quick = "企业知识库更新最怕的不是来新文档，而是旧文档没退场。"
        paragraphs_list = [
            "我一般会拆成采集、解析、去重、增量索引和过期治理几层。新文档进来先做版本识别和内容指纹，确认是新文档、修订版还是重复文档，再决定增量 embedding 还是覆盖旧版本。",
            "旧文档过期我不会简单删，而是会做版本标记和有效期治理，让检索时优先命中新版，必要时还能回溯旧版。否则企业场景里最容易出现的，就是旧规章和新规章一起被召回。",
            "所以这题我会把‘新增’和‘退场’一起讲。只会新增，不会过期管理，系统迟早变脏。"
        ]
    elif contains_any(question, "NL2SQL", "SQL 安全防护"):
        quick = "NL2SQL 最怕的不是 SQL 写错，而是模型写对了也不该让它执行。"
        paragraphs_list = [
            "安全上我会先做白名单和权限隔离，限制模型只能访问允许的库表和字段，再对生成 SQL 做 AST 级别检查，拦掉危险操作和越权访问。千万别让模型直接拿用户原话拼 SQL 执行。",
            "执行前我还会加 explain、行数限制、敏感字段脱敏和审计日志。也就是说，不只是防注入，还要防过权、防误查和防数据泄露。",
            "所以这题我会讲成一套沙箱和审批体系，而不是只说‘我会做 prompt 防 SQL 注入’。"
        ]
    elif contains_any(question, "基于代码构建知识库", "语义切分"):
        quick = "代码知识库最重要的是按语义边界切，不要把函数和类硬按 token 砍碎。"
        paragraphs_list = [
            "和普通文本不一样，代码的语义边界更依赖函数、类、调用关系、文件模块和注释上下文。所以我会优先按 AST 或符号级边界切，再补调用图、导入关系和文件路径这些结构信息。",
            "检索时我也不会只靠纯文本相似度，还会把符号名、调用链和文件邻域一起考虑。因为代码问答很多时候问的不是一句注释，而是一段逻辑在哪个模块里实现。",
            "这题我会答成一个‘文本检索 + 代码结构检索’混合系统，而不是把代码当普通文档塞进 RAG。"
        ]
    elif contains_any(question, "软件截图", "图片框和视频框"):
        quick = "UI 截图型 RAG 任务，第一步不是检索，而是先把界面元素抽成可检索对象。"
        paragraphs_list = [
            "我会先做视觉解析，把组件位置、类型、文本标签、层级关系和局部截图抽出来，再把这些结构化元素送去检索或说明生成。输入不是一整张图直接问，输出也不该只是自由文本，而应该能指回具体组件。",
            "图片框和视频框这类相似组件，单靠外观可能不够，我会把图标、上下文文案、交互 affordance 和周边布局一起看。必要时还会保留组件置信度，不强行判断。",
            "这题的核心是先把视觉对象化，再做知识对齐。否则你其实还没进到 RAG，就先卡在感知层了。"
        ]
    elif contains_any(question, "跨模块错误追踪", "根因"):
        quick = "跨模块错误追踪的关键，是把代码、日志、Trace 和变更记录串成一条可检索链。"
        paragraphs_list = [
            "我会把知识库拆成几层：代码语义索引、运行日志索引、分布式 Trace、发布与配置变更记录。线上出 bug 时，Agent 先根据报错和 Trace 定位受影响模块，再去拉相关代码和最近变更，最后给出候选根因。",
            "这里特别重要的一点是证据优先级。日志和 Trace 证明‘哪里坏了’，代码和变更记录解释‘为什么会坏’，两者要合起来看，别只靠一个 source 猜。",
            "所以这题我会讲成‘可检索的故障链’，而不是普通 FAQ RAG。线上排障真正难的是跨 source 对齐。"
        ]
    else:
        quick = "系统设计题我一般都先搭一个最小可运行骨架，再讲扩展、容错和观测。"
        paragraphs_list = [
            "只要系统设计题一上来就堆组件名，通常都会越讲越乱。我更习惯先把主数据流立住：请求怎么进、状态怎么走、工具怎么调、结果怎么出。",
            "主链路讲完，再补旁路：缓存、监控、权限、降级、版本治理。这些看起来像补充项，其实往往才是生产系统会不会翻车的关键。",
            "所以这类题我最怕的不是没讲全，而是没有主线。先有主线，再谈细节。"
        ]
    return compose_auto_item(
        section_title=section_title,
        subsection_title=subsection_title,
        question=question,
        quick_answer=quick,
        intent="面试官通常在看你能不能把一套系统从数据流、状态流、故障流三个角度同时讲清楚。",
        paragraphs_list=paragraphs_list,
    )


def build_coding_auto_item(section_title: str, subsection_title: str | None, question: str) -> dict[str, object]:
    if contains_any(question, "无重复字符的最长子串"):
        quick = "这题我会直接上滑动窗口，时间 <code>O(n)</code>。"
        paragraphs_list = [
            "左指针负责收缩，右指针一路往右扫，用哈希表记每个字符最近出现的位置。碰到重复字符时，把左指针跳到重复字符上次位置的后一位，但记得不能回退。",
            "这样每个字符最多被左右指针各处理一次，所以时间复杂度是 <code>O(n)</code>，空间复杂度看字符集大小。面试里最容易错的点，就是左指针更新时忘了和当前值取最大。",
            "我写这题时会先报思路和复杂度，再补一个像 <code>abba</code> 这种边界例子。"
        ]
    elif contains_any(question, "合并 K 个升序链表"):
        quick = "最稳的写法是小顶堆，复杂度 <code>O(N log k)</code>。"
        paragraphs_list = [
            "把每条链表的头节点先丢进小顶堆，每次弹最小节点接到结果链表后面，再把它的下一个节点放回堆里。这样一直做，直到堆空。",
            "总共有 <code>N</code> 个节点，每次堆操作是 <code>log k</code>，所以总复杂度是 <code>O(N log k)</code>。如果面试官想听另一种解，我也会提分治合并。",
            "这题写代码时主要看两个点：空链表处理和堆里比较器怎么写。"
        ]
    elif contains_any(question, "岛屿的最大面积", "最大连通域面积"):
        quick = "这类题我一般直接 DFS 或 BFS，把访问过的位置原地标记。"
        paragraphs_list = [
            "核心很简单，扫到一个陆地就启动一次 DFS/BFS，把和它连通的格子全吃掉，同时累计面积。每完成一次搜索，就更新一次最大值。",
            "时间复杂度一般是 <code>O(mn)</code>，因为每个格子最多进出一次。并查集也能做，但如果只是求最大连通块面积，DFS/BFS 往往写得更快、更稳。",
            "面试里这类题最容易丢的是边界判断和访问标记。先把这两件事写稳，正确率就差不多了。"
        ]
    elif contains_any(question, "两数之和", "合并两个有序数组", "异或"):
        quick = "这几道基础题我会直接报最省事的标准解，再补为什么它已经够优。"
        paragraphs_list = [
            "两数之和就是哈希表，一边扫一边查补数；合并两个有序数组通常从尾部往前填，避免覆盖未处理元素；成对数字里找单独那个数，异或一遍就行，因为成对元素会互相抵掉。",
            "这组题面试官通常不是要看你发明新算法，而是看你会不会很快命中标准解，然后把时间复杂度、空间复杂度和边界讲清楚。",
            "所以我会把回答节奏压得很快，不会把这种题讲得很玄。"
        ]
    elif contains_any(question, "反转链表"):
        quick = "最常规的三指针解法就够了，时间 <code>O(n)</code>，空间 <code>O(1)</code>。"
        paragraphs_list = [
            "我会用 <code>prev</code>、<code>cur</code>、<code>next</code> 三个指针一路翻，把当前节点的 <code>next</code> 指回前一个节点，再整体往前推进。",
            "这题的关键不是思路难，而是指针顺序不能写错，尤其别先断了链又拿不到下一个节点。",
            "如果面试官继续追，我会顺手补递归写法，但主答一般还是迭代版。"
        ]
    elif contains_any(question, "二叉树的层序遍历"):
        quick = "层序遍历就是队列题。"
        paragraphs_list = [
            "我会把根节点先进队，然后每一轮先记当前层的节点数，再把这一层节点依次弹出，同时把左右孩子压进去。这样就能按层收集结果。",
            "时间复杂度 <code>O(n)</code>，空间复杂度看树的最大宽度。面试里最常见的加问，是怎么按层分组或者怎么从右往左输出，这两个都还是在队列框架里改。",
            "所以这题我一般会答得很直接，不会拐弯。"
        ]
    elif contains_any(question, "最长公共子序列"):
        quick = "这题是经典 DP，状态就是两个前缀的最优值。"
        paragraphs_list = [
            "设 <code>dp[i][j]</code> 表示第一个字符串前 <code>i</code> 个字符和第二个字符串前 <code>j</code> 个字符的最长公共子序列长度。字符相同就从左上角加一，不同就取上方和左方的最大值。",
            "时间复杂度是 <code>O(mn)</code>，空间如果要优化可以滚动数组。面试里通常还会问和最长公共子串的区别，这个要记得区分，子串要求连续，子序列不用。",
            "这题最怕的是状态定义没讲清，代码就会很容易写乱。"
        ]
    elif contains_any(question, "接雨水"):
        quick = "单调栈能做，双指针也能做，我面试里更偏单调栈版本来配这道题。"
        paragraphs_list = [
            "单调栈的想法是维护一个递减高度栈，一旦当前柱子比栈顶高，就说明可能形成凹槽，可以把中间低点弹出来，算一次积水面积。",
            "关键细节在于宽度是当前下标和新栈顶之间的距离减一，高度是左右边界较小值减去中间低点高度。只要这两个量算准，代码就稳了。",
            "这题我也会顺手提双指针，因为那是另一条很经典的思路。"
        ]
    elif contains_any(question, "多头注意力机制", "LoRA 前向传播", "DPO 损失函数", "BM25 打分函数"):
        quick = "手撕模型组件这类题，我会先把数学结构写对，再决定用 NumPy 还是 PyTorch。"
        paragraphs_list = [
            "多头注意力要按 <code>QKV -> split heads -> scaled dot-product -> concat -> linear</code> 这条线写；LoRA 前向传播就是把原线性层输出和低秩增量 <code>ABx</code> 叠起来；DPO loss 则围绕 chosen 和 rejected 的对数概率差展开；BM25 打分函数要把词频、逆文档频率和长度归一化都带上。",
            "这类题面试官通常不只看你记不记得公式，还看你会不会把张量 shape、广播、数值稳定和边界条件一起顾到。比如注意力里的 mask、softmax 维度，BM25 里的平均文档长度和未命中词处理。",
            "所以我不会一上来就写满一页代码，我会先说模块结构和关键 shape，这样更像真的在写可运行实现。"
        ]
    else:
        quick = "手撕代码题我一般都先报思路、复杂度和最容易错的边界。"
        paragraphs_list = [
            "算法题现场最怕的，不是不会，而是想到了思路却没把状态定义、指针含义或者边界样例讲出来。只要这三件事先说清，代码通常就不会太乱。",
            "所以我写之前会先说核心数据结构是什么，是哈希、堆、队列、栈还是 DP 表；接着说时间空间复杂度；最后补两个坑点。这样面试官很容易跟上你的节奏。",
            "这类题我一向不追求花哨，稳定、清楚、能一次写对，通常比炫技巧更重要。"
        ]
    return compose_auto_item(
        section_title=section_title,
        subsection_title=subsection_title,
        question=question,
        quick_answer=quick,
        intent="面试官通常在看你会不会把思路、复杂度和边界条件一起讲出来，而不是只会背题解名字。",
        paragraphs_list=paragraphs_list,
    )


def build_generic_auto_item(section_title: str, subsection_title: str | None, question: str) -> dict[str, object]:
    theme = infer_theme(section_title)
    if theme == "RAG 理论":
        return build_rag_auto_item(section_title, subsection_title, question)
    if theme == "Agent 理论":
        return build_agent_auto_item(section_title, subsection_title, question)
    if theme == "Memory 理论":
        return build_memory_auto_item(section_title, subsection_title, question)
    if theme == "LLM 原理":
        return build_llm_auto_item(section_title, subsection_title, question)
    if theme == "向量数据库":
        return build_vector_db_auto_item(section_title, subsection_title, question)
    if theme == "Prompt 工程":
        return build_prompt_auto_item(section_title, subsection_title, question)
    if theme == "RLHF / 微调":
        return build_tuning_auto_item(section_title, subsection_title, question)
    if theme == "MCP / 协议":
        return build_protocol_auto_item(section_title, subsection_title, question)
    if theme == "多 Agent":
        return build_multi_agent_auto_item(section_title, subsection_title, question)
    if theme == "工程实践":
        return build_engineering_auto_item(section_title, subsection_title, question)
    if theme == "评测体系":
        return build_eval_auto_item(section_title, subsection_title, question)
    if theme == "系统设计":
        return build_system_design_auto_item(section_title, subsection_title, question)
    if theme == "手撕代码":
        return build_coding_auto_item(section_title, subsection_title, question)
    quick = "这题我会先把概念翻成人话，再讲适用场景和 trade-off，不会一上来背定义。"
    paragraphs_list = [
        f"像“{question}”这种题，我一般不会先背书面定义，而是先抓住它解决的核心问题。因为面试里真正区分人的，往往不是你记住多少术语，而是你能不能解释为什么要这样设计。",
        "我通常会按三层来讲：先说直觉，再说关键机制，最后说工程上的代价和边界。这样既不会显得太空，也不容易一上来就把自己讲进死胡同。",
        "如果面试官继续追，我会主动把它落回真实系统。因为无论是模型、协议、性能还是评测，最后都不是为了答一道理论题，而是为了让系统更稳地跑起来。"
    ]
    return compose_auto_item(
        section_title=section_title,
        subsection_title=subsection_title,
        question=question,
        quick_answer=quick,
        intent="面试官一般在看你会不会把概念、机制和工程取舍连成一条线。",
        paragraphs_list=paragraphs_list,
    )


def build_complete_faq(question_bank: list[dict[str, object]]) -> list[dict[str, object]]:
    curated_items = build_faq() + build_theory_faq_batch_two()
    curated_lookup = {
        normalize_question_text(item["question"]): item for item in curated_items
    }
    faq_items: list[dict[str, object]] = []
    for section in question_bank:
        for subsection in section["subsections"]:
            for question in subsection["questions"]:
                normalized = normalize_question_text(question)
                if normalized in curated_lookup:
                    faq_items.append(curated_lookup[normalized])
                else:
                    faq_items.append(
                        build_generic_auto_item(
                            section["title"],
                            subsection.get("title"),
                            question,
                        )
                    )
    return faq_items


def render_question_bank_html(
    question_bank: list[dict[str, object]],
    answered_questions: set[str],
) -> str:
    total_questions = count_question_bank_items(question_bank)
    answered_count = 0
    for section in question_bank:
        for subsection in section["subsections"]:
            for question in subsection["questions"]:
                if normalize_question_text(question) in answered_questions:
                    answered_count += 1

    if answered_count == total_questions:
        intro_html = (
            "<p>下面这块是完整题库索引，直接从 <code>AI面试问题.md</code> 解析出来。"
            "现在不只是题目都在，所有题目也都已经在下方 FAQ 里配了口语稿，所以这一块更像你的章节导航。</p>"
        )
        status_html = (
            f"<p>当前题库总数是 <strong>{total_questions}</strong> 题，页面里已经全部覆盖。"
            "你可以先在这里定位章节，再去 FAQ 区逐题练口述。</p>"
        )
    else:
        intro_html = (
            "<p>下面这块是完整题库索引，直接从 <code>AI面试问题.md</code> 解析出来，保证所有题目都在页面里。"
            "上面的 FAQ 区是已经写好口语答案的题；这里则是全量题库，方便你查漏补缺。</p>"
        )
        status_html = (
            f"<p>当前题库总数是 <strong>{total_questions}</strong> 题；其中这张页面已经给了现成口语稿的有 "
            f"<strong>{answered_count}</strong> 题。其余题目先全部收录，后续你可以继续按批次补答案。</p>"
        )

    parts = [intro_html, status_html, '<div class="faq-list">']

    for section_index, section in enumerate(question_bank, start=1):
        section_total = sum(len(sub["questions"]) for sub in section["subsections"])
        section_answered = sum(
            1
            for sub in section["subsections"]
            for question in sub["questions"]
            if normalize_question_text(question) in answered_questions
        )
        subsection_html: list[str] = []
        for subsection in section["subsections"]:
            if subsection["title"]:
                subsection_html.append(f"<h3>{html.escape(subsection['title'])}</h3>")
            if subsection["questions"]:
                subsection_html.append('<ol style="margin:0 0 18px 18px; padding-left:18px;">')
                for question in subsection["questions"]:
                    normalized = normalize_question_text(question)
                    if normalized in answered_questions:
                        badge_html = '<a class="faq-pill" href="#faq">FAQ 已覆盖</a>'
                    else:
                        badge_html = '<span class="faq-pill">仅收录题目</span>'
                    subsection_html.append(
                        "<li style=\"margin:0 0 10px 0;\">"
                        f"<span>{html.escape(question)}</span> "
                        f"{badge_html}"
                        "</li>"
                    )
                subsection_html.append("</ol>")
            if subsection["bullets"]:
                subsection_html.append('<ul style="margin:0 0 18px 18px; padding-left:18px;">')
                for bullet in subsection["bullets"]:
                    subsection_html.append(
                        f'<li style="margin:0 0 8px 0;">{html.escape(bullet)}</li>'
                    )
                subsection_html.append("</ul>")

        parts.append(
            f"""
            <details class="faq-item" {'open' if section_index <= 2 else ''}>
              <summary>
                <span class="faq-index">S{section_index}</span>
                <span class="faq-summary-copy">
                  <span class="faq-question">{html.escape(section["title"])}</span>
                  <span class="faq-summary-meta">
                    <span class="faq-pill">{section_total} 题</span>
                    <span class="faq-pill">已写 {section_answered} 题</span>
                  </span>
                </span>
              </summary>
              <div class="faq-body">
                {"".join(subsection_html)}
              </div>
            </details>
            """
        )

    parts.append("</div>")
    return "".join(parts)


def build_glossary() -> list[dict[str, object]]:
    return [
        {
            "term": "AgentLoop",
            "aliases": ["agent loop", "ReAct loop"],
            "category": "miniclaw",
            "category_label": "Miniclaw",
            "brief": "Miniclaw 的核心运行时循环，负责 LLM 与工具之间的闭环。",
            "definition": "它从消息总线接收输入，组装上下文，调用模型，执行 tool calls，再把结果持续回灌给模型直到拿到最终输出。",
            "project_meaning": "面试里可以把它讲成一个轻量级 agent kernel，而不是普通聊天函数。",
            "related": ["ContextBuilder", "ToolRegistry", "Session"],
        },
        {
            "term": "ContextBuilder",
            "aliases": ["build_messages", "prompt builder"],
            "category": "miniclaw",
            "category_label": "Miniclaw",
            "brief": "负责把系统提示、memory、skills 和当前消息拼成模型输入。",
            "definition": "它把 bootstrap files、长期记忆、skills、runtime metadata 和当前消息拼成一次 LLM 调用需要的 messages。",
            "project_meaning": "Miniclaw 里它直接决定模型‘看见什么’，所以和模型本身一样关键。",
            "related": ["AgentLoop", "MemoryStore", "Runtime Context"],
        },
        {
            "term": "MemoryStore",
            "aliases": ["MEMORY.md", "HISTORY.md"],
            "category": "miniclaw",
            "category_label": "Miniclaw",
            "brief": "Miniclaw 的双层持久记忆存储。",
            "definition": "它把长期事实写到 MEMORY.md，把可 grep 的时间化历史写到 HISTORY.md，而不是上来就用向量数据库。",
            "project_meaning": "这是 Miniclaw 最有辨识度的工程取舍之一：简单、便宜、可审计。",
            "related": ["MemoryConsolidator", "Session"],
        },
        {
            "term": "MemoryConsolidator",
            "aliases": ["token consolidation", "save_memory"],
            "category": "miniclaw",
            "category_label": "Miniclaw",
            "brief": "根据 token 预算把旧消息归档进长期记忆的组件。",
            "definition": "它会在上下文预算逼近上限时，按安全边界选取旧消息 chunk，调用 save_memory 工具把它们沉淀为长期记忆和历史摘要。",
            "project_meaning": "它解决的是长对话上下文膨胀，而不是简单裁掉旧消息。",
            "related": ["MemoryStore", "Session", "Token budgeting"],
        },
        {
            "term": "Session",
            "aliases": ["session history", "append-only history"],
            "category": "miniclaw",
            "category_label": "Miniclaw",
            "brief": "当前会话的原始交互轨迹。",
            "definition": "Session 保存用户、助手、工具三类消息的追加式历史，用于当前轮推理和审计，不等于长期记忆。",
            "project_meaning": "Miniclaw 很强调 Session 和 Memory 的分离，这是它状态设计的重点。",
            "related": ["MemoryStore", "ContextBuilder"],
        },
        {
            "term": "Fixed-count reflection",
            "aliases": ["max_reflections", "reflection loop"],
            "category": "deepsearch",
            "category_label": "DeepSearch",
            "brief": "按固定次数执行的反思补搜机制。",
            "definition": "DeepSearchAgent 当前不是根据‘信息已足够’自动停，而是用配置里的 max_reflections 固定循环若干轮。",
            "project_meaning": "它是 Reflection 已经落地、但停止策略还比较朴素的明确信号。",
            "related": ["ReflectionNode", "State", "Adequacy scorer"],
        },
        {
            "term": "JSON schema contract",
            "aliases": ["schema", "structured output"],
            "category": "deepsearch",
            "category_label": "DeepSearch",
            "brief": "用结构化输入输出约束 LLM 行为的契约。",
            "definition": "DeepSearchAgent 每个阶段都明确写了输入输出 schema，让节点能围绕固定字段做解析，而不是靠自然语言碰运气。",
            "project_meaning": "这就是它不用重型框架，也能把流程串稳的关键之一。",
            "related": ["ReflectionNode", "ReportStructureNode"],
        },
        {
            "term": "State",
            "aliases": ["Search -> Research -> Paragraph -> State"],
            "category": "deepsearch",
            "category_label": "DeepSearch",
            "brief": "DeepSearchAgent 的研究过程状态树。",
            "definition": "它用嵌套 dataclass 记录搜索历史、段落最新状态、反思轮次、最终报告和时间戳。",
            "project_meaning": "这个结构让进度展示、JSON 落盘和后续 resume 都有了基础。",
            "related": ["Reflection", "Checkpoint"],
        },
        {
            "term": "Grounding",
            "aliases": ["evidence grounding", "有依据"],
            "category": "reliability",
            "category_label": "可信度",
            "brief": "答案是否真正建立在证据上。",
            "definition": "Grounding 关注生成内容能不能回到检索到的原始材料中找到依据，而不是模型自己补出来。",
            "project_meaning": "DeepSearchAgent 现在的薄弱点之一，就是 citation 和 source trace 还不够强。",
            "related": ["Citation", "Hallucination"],
        },
        {
            "term": "Hallucination",
            "aliases": ["幻觉"],
            "category": "reliability",
            "category_label": "可信度",
            "brief": "模型流畅地说错话，而且还像真的一样。",
            "definition": "它通常发生在证据不足、上下文被污染、工具结果不可靠，或者状态持久化把错误越存越多的时候。",
            "project_meaning": "Miniclaw 的很多设计其实都在防上下文和状态层面的幻觉积累。",
            "related": ["Grounding", "Runtime Context"],
        },
        {
            "term": "BM25",
            "aliases": ["keyword retrieval"],
            "category": "retrieval",
            "category_label": "检索",
            "brief": "基于关键词匹配的经典检索方法。",
            "definition": "它更擅长处理字面匹配强、专有词多的 query，比如代码符号、报表字段、接口名。",
            "project_meaning": "和 Miniclaw 的 grep-on-demand 思路很接近，强调可控的精确找回。",
            "related": ["Vector retrieval", "Rerank"],
        },
        {
            "term": "GRPO",
            "aliases": ["Group Relative Policy Optimization"],
            "category": "rl",
            "category_label": "RL 对齐",
            "brief": "一种用组内相对优势做策略更新的 RL 方法。",
            "definition": "它通过比较同一状态下多个候选结果的相对好坏来更新策略，从而减少对独立 critic 模型的依赖。",
            "project_meaning": "我后续增强版里已经把它落成了轻量搜索策略训练链：候选 query 采样、reward 打分、组内相对更新、权重持久化。",
            "related": ["PPO", "Reward hacking"],
        },
    ]


def build_sections() -> list[dict[str, object]]:
    opening_html = paragraphs(
        "这份页面现在做成了两层结构：上面先把 Miniclaw 和 DeepSearchAgent 的代码证据摊开，下面再把整份题库都补成可直接练的口语稿。这样你既能先抓主线，也不会漏掉长尾题。",
        "我刻意把回答写成口语稿，而不是标准答案模板。原因很简单，面试里真正拉开差距的，从来不是你会不会背大词，而是你能不能把一个真实问题讲成‘我当时遇到了什么、我怎么改的、为什么这么改、哪里还没做完’。",
        "这里还有一个我觉得很重要的设计原则：我会把‘上游原始实现’和‘我后续补的增强版’明确分开讲。比如 Miniclaw 上游不是标准向量 RAG 框架，但我后面补了 retrieval 和 episodic memory；DeepSearch 原始 demo 只有 workflow 和 reflection，我后面又把 reward 和 GRPO-style trainer 接上了。这样讲边界最稳。",
    )

    boundary_html = dedent(
        """
        <p>这份页面最核心的不是“帮你说得更厉害”，而是帮你把边界说准。Miniclaw 这边，上游源码实锤的是 <code>AgentLoop</code>、<code>ContextBuilder</code>、<code>MemoryStore</code>、<code>MemoryConsolidator</code> 这条 runtime / memory 主线；我后续增强版再往上补了 <code>retrieve_workspace_context()</code>、<code>build_layered_memory_context()</code> 和 <code>EPISODES.jsonl</code> 这条轻量 RAG / layered memory 链。所以面试时要讲成“在原 runtime 上做增强”，而不是假装上游一开始就有重型向量检索。</p>
        <p>DeepSearchAgent 这边也一样。原始 demo 最强的是 workflow 和 Reflection，这部分一定要先讲清；我后面则沿着 <code>State</code> 和搜索节点补了 <code>SearchPolicyModel</code>、<code>SearchRewardModel</code>、<code>GRPOSearchTrainer</code> 和 <code>optimize_search_policy()</code>。正确打法不是把原版和增强版混成一句话，而是明确说“原版负责工作流，我负责把训练链接上”。</p>
        """
    ).strip()

    miniclaw_html = dedent(
        """
        <p>Miniclaw 现在最值得拿来面试讲的，不只是它原来的 runtime 主线，还包括我后面补进去的 selective retrieval 和 layered memory。<code>AgentLoop</code> 负责主循环，<code>ContextBuilder</code> 负责喂模型，<code>Session</code> 负责短期轨迹，而 <code>retrieve_workspace_context()</code>、<code>build_layered_memory_context()</code>、<code>MemoryStore</code> 和 <code>MemoryConsolidator</code> 一起把检索和记忆补全了。</p>
        <p>如果你只记一句话，我建议记这句：<em>Miniclaw 不是靠重型向量库取胜，而是靠信息边界清楚、状态卫生做得细，再加上一条够轻但够实用的 query-aware retrieval / memory 回灌链。</em> 这句话背后有很多代码证据，比如 <code>_RUNTIME_CONTEXT_TAG</code>、<code>rag_top_k</code>、<code>rag_max_chars</code>、<code>EPISODES.jsonl</code>、<code>save_memory</code> 工具协议，以及连续失败 3 次之后 raw archive 的兜底逻辑。</p>
        <p>这也是为什么我后面所有和 Miniclaw 相关的面试回答，都会优先从上下文工程、lightweight retrieval、layered memory 和 session 污染控制这些点切入，而不是一上来硬说自己做了一个特别重的 RAG 系统。</p>
        """
    ).strip()

    deepsearch_html = dedent(
        """
        <p>DeepSearchAgent-Demo 很适合拿来练“把一个研究型 agent 讲清楚”。它没有 LangGraph 之类的大框架包裹，主线几乎就摊在 <code>DeepSearchAgent.research()</code> 里：先规划段落，再分段搜索，再多轮反思，再最终整合。</p>
        <p>它最强的点一开始就是 Reflection 真的是代码事实，不是 PPT 概念。你能在 <code>_reflection_loop()</code>、<code>ReflectionNode</code>、<code>ReflectionSummaryNode</code> 和 <code>State</code> 里看到一轮轮补搜、写回、累计反思次数的闭环。然后我后面又补了一层搜索策略训练链：<code>SearchPolicyModel</code> 负责候选 query 打分，<code>SearchRewardModel</code> 负责四维 reward，<code>GRPOSearchTrainer</code> 负责组内相对更新，<code>optimize_search_policy()</code> 把采样和训练串起来。</p>
        <p>这套增强版最值得讲的地方，是它没有脱离原来的 workflow，而是直接挂在 <code>research()</code>、<code>_select_search_candidate()</code>、<code>_score_selected_candidate()</code> 和 <code>search_decisions</code> 上。局限我也会照讲：现在还是轻量线性策略，不是全参 RL；Reflection 还是 fixed-count，没有 adequacy scorer；最终报告评测器也还不够完整。</p>
        <p>所以我后面给这部分问题写答案时，策略就很明确了：流程问题讲代码，训练问题讲我加的实现，评测问题讲当前口径和局限，不把三者混在一起。</p>
        """
    ).strip()

    theory_html = paragraphs(
        "理论题这次也全部补进去了，但写法还是尽量跟前面的两个项目互相映照。这样你练的时候，不会出现项目题很口语、理论题突然切回教材腔的割裂感。",
        "如果你后面还要继续打磨，我建议先反复练和项目最相关的四大块：RAG、Agent、Memory、RLHF。因为这些题最容易被顺着项目继续深挖。",
    )

    return [
        {
            "id": "how-to-use",
            "eyebrow": "Usage",
            "title_html": "这份页面怎么用最有效",
            "lead_html": "建议不要从头顺读，而是先看证据地图，再按面试官最常追的路径去练。",
            "body_html": opening_html,
            "note_html": "推荐练法：先把开场 4 题讲顺，再挑 Miniclaw 和 DeepSearch 各 3 题高频题反复练，最后再补理论快答。",
        },
        {
            "id": "claim-boundary",
            "eyebrow": "Boundary",
            "title_html": "先把哪些能讲满、哪些必须诚实讲清楚",
            "lead_html": "这一步非常关键，因为你后面所有回答的可信度，基本都建立在这里。",
            "body_html": boundary_html,
            "note_html": "一句话版本：Miniclaw 强在 runtime 上补轻量 retrieval / layered memory；DeepSearch 强在 workflow 上补 GRPO-style search policy。",
        },
        {
            "id": "miniclaw-evidence",
            "layout": "source_pair",
            "eyebrow": "Miniclaw Evidence",
            "title_html": "Miniclaw 证据地图：runtime、retrieval、layered memory 三件事",
            "lead_html": "这部分尽量只抓最硬的证据点：query-aware 检索、分层记忆注入、真实接线点和长期记忆协议。",
            "body_html": miniclaw_html,
            "note_html": "高频口头锚点：<code>AgentLoop._build_selective_context()</code>、<code>retrieve_workspace_context()</code>、<code>build_layered_memory_context()</code>、<code>append_episode_summary()</code>、<code>save_memory</code>。",
            "source_cards": [
                make_card(
                    "turn 级 selective retrieval 入口",
                    MINICLAW_UPSTREAM,
                    "miniclaw/agent/loop.py",
                    186,
                    201,
                    file_label="miniclaw/agent/loop.py",
                    line_notes=[
                        "当前轮先算 query-aware memory context。",
                        "episodic memory 和 long-term memory 一起回捞。",
                        "工作区检索单独走 retrieval.py。",
                        "这里把 rag_top_k、rag_include_globs、rag_max_chars 真正接进运行时。",
                    ],
                ),
                make_card(
                    "system prompt 接收 retrieval / layered memory",
                    MINICLAW_UPSTREAM,
                    "miniclaw/agent/context.py",
                    27,
                    65,
                    file_label="miniclaw/agent/context.py",
                ),
                make_card(
                    "workspace chunk 检索与压缩",
                    MINICLAW_UPSTREAM,
                    "miniclaw/agent/retrieval.py",
                    122,
                    220,
                    file_label="miniclaw/agent/retrieval.py",
                ),
                make_card(
                    "episodic memory + layered memory context",
                    MINICLAW_UPSTREAM,
                    "miniclaw/agent/memory.py",
                    171,
                    275,
                    file_label="miniclaw/agent/memory.py",
                ),
                make_card(
                    "memory consolidate 后写 HISTORY / MEMORY / EPISODES",
                    MINICLAW_UPSTREAM,
                    "miniclaw/agent/memory.py",
                    343,
                    379,
                    file_label="miniclaw/agent/memory.py",
                ),
            ],
        },
        {
            "id": "deepsearch-evidence",
            "layout": "source_pair",
            "eyebrow": "DeepSearch Evidence",
            "title_html": "DeepSearchAgent 证据地图：workflow、reflection、GRPO-style training",
            "lead_html": "这部分除了流程复述，还要重点练我后面补进去的搜索策略训练链，因为这是现在最能拉开差距的一块。",
            "body_html": deepsearch_html,
            "note_html": "高频口头锚点：<code>research()</code>、<code>_select_search_candidate()</code>、<code>SearchRewardModel</code>、<code>GRPOSearchTrainer</code>、<code>collect_policy_training_data()</code>。",
            "source_cards": [
                make_card(
                    "候选 query 采样与 policy 选择",
                    DEEPSEARCH_REPO,
                    "src/agent.py",
                    90,
                    190,
                    file_label="DeepSearchAgent-Demo/src/agent.py",
                ),
                make_card(
                    "reward 打分与决策轨迹落状态",
                    DEEPSEARCH_REPO,
                    "src/agent.py",
                    192,
                    247,
                    file_label="DeepSearchAgent-Demo/src/agent.py",
                ),
                make_card(
                    "四维 reward model",
                    DEEPSEARCH_REPO,
                    "src/training/reward_model.py",
                    20,
                    91,
                    file_label="DeepSearchAgent-Demo/src/training/reward_model.py",
                ),
                make_card(
                    "GRPO-style trainer",
                    DEEPSEARCH_REPO,
                    "src/training/grpo_trainer.py",
                    18,
                    114,
                    file_label="DeepSearchAgent-Demo/src/training/grpo_trainer.py",
                ),
                make_card(
                    "训练数据采集与一键优化入口",
                    DEEPSEARCH_REPO,
                    "src/agent.py",
                    542,
                    721,
                    file_label="DeepSearchAgent-Demo/src/agent.py",
                ),
            ],
        },
        {
            "id": "theory-bridge",
            "eyebrow": "Bridge",
            "title_html": "怎么把理论题和项目题连起来讲",
            "lead_html": "最稳的办法不是背定义，而是把理论落回你前面刚讲过的两个项目。",
            "body_html": theory_html,
            "note_html": "比如讲 ReAct，就拿 Miniclaw 的 <code>_run_agent_loop()</code>；讲 Plan-and-Execute，就拿 DeepSearch 的 <code>ReportStructureNode</code> 先规划后执行。",
        },
    ]


def build_summary_cards(total_questions: int, answered_count: int) -> list[dict[str, object]]:
    return [
        {
            "title": "覆盖范围",
            "body_html": f"完整收录并写完 <code>{total_questions}</code> 道题的口语稿。题目顺序和 <code>AI面试问题.md</code> 对齐，练起来不会前后跳。"
        },
        {
            "title": "回答原则",
            "body_html": "所有项目题都尽量落到 <code>类名 / 函数名 / 参数 / bug / 取舍</code>；凡是代码里没有的实现，会明确标成“思路”而不是“事实”。"
        },
        {
            "title": "使用建议",
            "body_html": f"现在 <code>{answered_count}</code> 道题都已经能直接练口述。最省时间的练法还是先抓项目高频题，再回头扫理论和手撕代码。"
        },
    ]


def build_spec() -> dict[str, object]:
    question_bank = parse_question_bank()
    faq = build_complete_faq(question_bank)
    total_questions = count_question_bank_items(question_bank)
    answered_questions = {normalize_question_text(item["question"]) for item in faq}
    answered_bank_count = sum(
        1
        for section in question_bank
        for subsection in section["subsections"]
        for question in subsection["questions"]
        if normalize_question_text(question) in answered_questions
    )
    question_bank_html = render_question_bank_html(question_bank, answered_questions)
    sections = build_sections()
    sections.insert(
        1,
        {
            "id": "question-bank",
            "eyebrow": "Question Bank",
            "title_html": "完整题库索引",
            "lead_html": "这一块把 <code>AI面试问题.md</code> 里的所有题目都完整放上来了。现在每一道题在下方 FAQ 里也都能找到对应口语稿。",
            "body_html": question_bank_html,
            "note_html": "使用建议：先在这一块定位章节，再去 FAQ 区逐题练口述；如果你只剩碎片时间，优先练开场、Miniclaw 和 DeepSearchAgent 三块。",
        },
    )
    return {
        "title": "AI Agent 面试问答 · 全量题库版",
        "page_title": "AI Agent Interview Q&A Codex",
        "asset_prefix": "./assets/fonts",
        "toc_note": f"题库原文在 {question_bank_source_path()}。这份页面现在按原题库顺序补齐了全部问答，同时保留了 Miniclaw 和 DeepSearchAgent 的代码证据地图。",
        "sidebar_title": "目录与练习路径",
        "footer": "Generated from the local interview question bank plus code-backed notes from Miniclaw and DeepSearchAgent-Demo.",
        "hero": {
            "kicker": "Interview Prep",
            "title_html": "AI Agent 面试问答页<br/>全量题库版",
            "summary_html": "这份页面专门给“弥佳桐”这个面试设定准备。现在整份题库都已经补成了口语稿，但回答重心仍然放在最容易被深挖的两条项目主线：Miniclaw 讲 runtime / retrieval / layered memory，DeepSearchAgent 讲 workflow / reflection / search policy，同时把上游原版和我后续增强版的边界讲清楚。",
            "pills": [
                "口语化回答",
                "代码证据优先",
                "先讲事实，再讲思路",
            ],
            "actions": [
                {"label": "跳到 FAQ", "href": "#faq", "variant": "primary"},
                {"label": "看 Miniclaw 证据", "href": "#miniclaw-evidence", "variant": "secondary"},
                {"label": "看 DeepSearch 证据", "href": "#deepsearch-evidence", "variant": "secondary"},
            ],
            "stats": [
                {"label": "完整题库", "value": f"{total_questions} 题已收录"},
                {"label": "题库已覆盖", "value": f"{answered_bank_count} 题已写"},
                {"label": "主项目", "value": "Miniclaw + DeepSearchAgent"},
                {"label": "回答风格", "value": "说人话 + 诚实边界"},
            ],
        },
        "summary_cards": build_summary_cards(total_questions, answered_bank_count),
        "sections": sections,
        "faq": faq,
        "glossary": build_glossary(),
        "sidebar_links": [
            {"href": "#question-bank", "label": "完整题库"},
            {"href": "#claim-boundary", "label": "边界提醒"},
            {"href": "#faq", "label": "FAQ"},
            {"href": "#glossary", "label": "Glossary"},
            {"href": "#top", "label": "顶部"},
        ],
    }


def main() -> None:
    ensure_miniclaw_upstream()
    shell = load_shell_module()
    spec = build_spec()
    html_doc = shell.build_html(spec)
    OUTPUT.write_text(html_doc, encoding="utf-8")
    print(OUTPUT)


if __name__ == "__main__":
    main()
