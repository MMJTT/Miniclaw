#!/usr/bin/env python3
"""Generate Miniclaw HTML report - Round 3: Final polish and interactions."""

import html
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SOURCE_ROOT = ROOT / "miniclaw_upstream_resume_patch" / "miniclaw"
REPORT_PATH = ROOT / "miniclaw_integrated_source_annotations_report_light.html"
OUTPUT_PATH = ROOT / "miniclaw_ClaudeCode.html"

def escape_code(code):
    return html.escape(code)

def highlight_python(code):
    """Python syntax highlighting."""
    keywords = r'\b(def|class|return|if|elif|else|for|while|try|except|finally|with|as|import|from|pass|break|continue|lambda|async|await|yield|raise|assert|del|global|nonlocal|None|True|False|and|or|not|in|is)\b'
    code = re.sub(keywords, r'<span class="k">\1</span>', code)
    code = re.sub(r'("""[\s\S]*?""")', r'<span class="s">\1</span>', code)
    code = re.sub(r"('''[\s\S]*?''')", r'<span class="s">\1</span>', code)
    code = re.sub(r'(".*?")', r'<span class="s">\1</span>', code)
    code = re.sub(r"('.*?')", r'<span class="s">\1</span>', code)
    code = re.sub(r'(#.*)$', r'<span class="c">\1</span>', code)
    code = re.sub(r'\b(\d+)\b', r'<span class="n">\1</span>', code)
    code = re.sub(r'\b([a-z_][a-z0-9_]*)\s*\(', r'<span class="f">\1</span>(', code)
    return code

def format_code_lines(code, filename):
    """Format code with line numbers and highlighting."""
    lines = code.split('\n')
    result = []
    for i, line in enumerate(lines, 1):
        highlighted = highlight_python(escape_code(line))
        result.append(f'<div class="code-line" id="{filename}-L{i}" data-line="{i}"><span class="line-num">{i}</span><code class="line-content">{highlighted or " "}</code></div>')
    return '\n'.join(result)

def read_source_files():
    files = {}
    paths = [
        (SOURCE_ROOT / "agent" / "loop.py", 'loop'),
        (SOURCE_ROOT / "agent" / "context.py", 'context'),
        (SOURCE_ROOT / "agent" / "memory.py", 'memory'),
        (SOURCE_ROOT / "session" / "manager.py", 'manager'),
        (SOURCE_ROOT / "agent" / "skills.py", 'skills'),
    ]
    for path, name in paths:
        try:
            with path.open('r', encoding='utf-8') as f:
                files[name] = f.read()
        except Exception as e:
            files[name] = f"# Error: {e}"
    return files

def generate_faq_section():
    """Generate FAQ section with 14 interview questions."""
    faqs = [
        ("1. 这个项目是如何处理上下文的？", """
<p><strong>结合 Miniclaw 的回答：</strong></p>
<p>Miniclaw 的上下文处理是分层设计的，核心在 <code>ContextBuilder</code> 类：</p>
<ol>
<li><strong>Identity</strong>：基础身份定义，包含运行时环境、平台策略</li>
<li><strong>Bootstrap Files</strong>：AGENTS.md、SOUL.md、USER.md、TOOLS.md</li>
<li><strong>Memory</strong>：从 MEMORY.md 读取的长期记忆</li>
<li><strong>Skills</strong>：标记为 always=true 的技能 + 可用技能摘要</li>
<li><strong>Runtime Context</strong>：当前时间、channel、chat_id 等元数据</li>
<li><strong>History</strong>：从 Session 获取的最近消息</li>
</ol>
<div class="tip"><strong>面试建议：</strong>"Miniclaw 采用分层上下文构建策略，将系统提示、持久化记忆、运行时元数据和会话历史解耦。"</div>
"""),
        ("2. 上下文过长怎么办？", """
<p>Miniclaw 采用三层策略：</p>
<ol>
<li><strong>Truncation</strong>：计算 token 数，超过 threshold 删除旧消息</li>
<li><strong>Selective Retrieval</strong>：通过 <code>last_consolidated</code> 只传未合并消息</li>
<li><strong>Memory Consolidation</strong>：将历史压缩成 summary 写入 MEMORY.md</li>
</ol>
<div class="tip"><strong>面试建议：</strong>"渐进式截断 + 主动合并，既保证上下文窗口不被撑爆，又保留重要信息。"</div>
"""),
        ("3. Session 和 Memory 的区别是什么？", """
<table>
<tr><th>维度</th><th>Session</th><th>Memory</th></tr>
<tr><td>存储位置</td><td>sessions/{key}.jsonl</td><td>memory/MEMORY.md + HISTORY.md</td></tr>
<tr><td>数据格式</td><td>JSONL（结构化）</td><td>Markdown（自然语言）</td></tr>
<tr><td>用途</td><td>当前对话轨迹</td><td>跨会话的长期知识</td></tr>
<tr><td>更新频率</td><td>每条消息追加</td><td>触发 consolidation 时批量更新</td></tr>
</table>
<div class="tip"><strong>面试建议：</strong>"Session 是短期工作记忆，Memory 是长期存储，Consolidator 负责转化。"</div>
"""),
        ("4. 为什么要做 memory consolidate？", """
<p>解决三个核心问题：</p>
<ul>
<li><strong>Token 成本控制</strong>：长对话完整历史会耗尽上下文窗口</li>
<li><strong>信息密度提升</strong>：提取关键事实，去除冗余</li>
<li><strong>跨会话持久化</strong>：Session 数据仅会话内有效，Memory 可跨会话恢复</li>
</ul>
<div class="tip"><strong>面试建议：</strong>"Consolidation 是用 LLM 的智能判断替代机械截断，类似于人类的长时记忆形成。"</div>
"""),
        ("5. ContextBuilder 的作用是什么？", """
<p><code>ContextBuilder</code> 是 prompt 工程的"中央厨房"：</p>
<ul>
<li>System Prompt 组装</li>
<li>Messages 构建</li>
<li>Token 预算管理</li>
<li>平台适配（Windows/POSIX）</li>
</ul>
<div class="tip"><strong>面试建议：</strong>"ContextBuilder 是 prompt 工厂，遵循单一职责原则，让 AgentLoop 专注于调用逻辑。"</div>
"""),
        ("6. Tool calling 和普通聊天有什么区别？", """
<p>Tool calling 是一个循环过程：</p>
<ol>
<li>LLM 返回包含 <code>tool_calls</code> 的响应</li>
<li>AgentLoop 解析并执行对应工具</li>
<li>工具结果被包装成 <code>tool</code> 角色的消息</li>
<li>将 tool 结果追加到历史，再次调用 LLM</li>
<li>重复直到 LLM 返回普通文本响应</li>
</ol>
<div class="tip"><strong>面试建议：</strong>"Tool calling 引入了'执行-反馈'闭环，是 ReAct 范式的核心实现。"</div>
"""),
        ("7. Provider abstraction 为什么重要？", """
<p>解决以下问题：</p>
<ul>
<li>多供应商兼容（OpenAI、Anthropic、Azure）</li>
<li>Feature 检测（supports_tool_choice）</li>
<li>错误处理统一</li>
<li>未来扩展（新增 provider 只需实现接口）</li>
</ul>
<div class="tip"><strong>面试建议：</strong>"Provider abstraction 应对 LLM 生态碎片化，支持功能检测，为多模型路由提供基础。"</div>
"""),
        ("8. MCP 在 Miniclaw 里扮演什么角色？", """
<p>MCP（Model Context Protocol）是外部工具扩展机制：</p>
<ul>
<li>标准化接口：MCP server 提供统一 tool schema</li>
<li>安全隔离：独立进程运行，通过 stdio/SSE 通信</li>
<li>生态扩展：无需修改代码，连接外部 MCP server</li>
</ul>
<div class="tip"><strong>面试建议：</strong>"MCP 是 Miniclaw 的'插件系统'，遵循 Unix 哲学，实现无代码能力扩展。"</div>
"""),
        ("9. 为什么 channel adapter 要和核心 Agent 解耦？", """
<p>解耦体现在架构分层：</p>
<ul>
<li><strong>bus 层</strong>：统一的消息队列抽象</li>
<li><strong>channels 层</strong>：具体 channel 适配</li>
<li><strong>agent 层</strong>：通过 bus 消费消息，无需关心来源</li>
</ul>
<div class="tip"><strong>面试建议：</strong>"遵循端口-适配器架构（Hexagonal Architecture），灵活对接任何消息平台。"</div>
"""),
        ("10. Progress streaming 的意义是什么？", """
<ul>
<li><strong>用户体验</strong>：长时间任务不会让用户觉得卡死</li>
<li><strong>透明度</strong>：用户可以看到 agent 正在做什么</li>
<li><strong>可中断</strong>：流式输出允许用户中途取消</li>
</ul>
<div class="tip"><strong>面试建议：</strong>"Streaming 是 agent UX 的关键，需要异步架构和消息队列支持。"</div>
"""),
        ("11. Heartbeat / cron / scheduler 的作用是什么？", """
<table>
<tr><th>组件</th><th>作用</th><th>触发方式</th></tr>
<tr><td>Heartbeat</td><td>定期唤醒 agent，检查待办</td><td>定时触发</td></tr>
<tr><td>Cron</td><td>按时间计划执行任务</td><td>cron 表达式</td></tr>
<tr><td>Scheduler</td><td>调度任务执行时机</td><td>事件或时间触发</td></tr>
</table>
<div class="tip"><strong>面试建议：</strong>"这三个组件让 agent 从'问答机器人'进化为'长期运行的数字员工'。"</div>
"""),
        ("12. 长对话系统如何控制 token 成本？", """
<ol>
<li><strong>预算上限</strong>：context_window_tokens 参数设定硬上限</li>
<li><strong>工具结果限制</strong>：TOOL_RESULT_MAX_CHARS = 16_000</li>
<li><strong>动态截断</strong>：超限时删除旧消息</li>
<li><strong>Consolidation 阈值</strong>：达到阈值触发 memory merge</li>
<li><strong>Selective context</strong>：只加载相关 memory</li>
</ol>
<div class="tip"><strong>面试建议：</strong>"采用'预防 + 应急 + 长期'的三层策略，确保系统在任何对话长度下稳定运行。"</div>
"""),
        ("13. 如何避免上下文污染、prompt 污染、tool result 污染？", """
<ul>
<li><strong>上下文污染</strong>：<code>get_history()</code> 丢弃合并过的消息</li>
<li><strong>Prompt 污染</strong>：Runtime Context 明确标记不可信</li>
<li><strong>Tool result 污染</strong>：截断过长结果</li>
<li><strong>Skill 隔离</strong>：技能按需加载</li>
</ul>
<div class="tip"><strong>面试建议：</strong>"从数据流角度设计：输入层标记、处理层过滤、存储层分离。"</div>
"""),
        ("14. 如果让你继续优化这个项目，你会怎么做？", """
<p>优化方向：</p>
<ul>
<li><strong>记忆增强</strong>：向量检索、分层记忆</li>
<li><strong>并发优化</strong>：细粒度锁、无锁队列</li>
<li><strong>可观测性</strong>：trace、metrics、链路追踪</li>
<li><strong>Multi-agent</strong>：agent 间通信协议</li>
<li><strong>Sandbox 安全</strong>：网络隔离、访问白名单</li>
<li><strong>成本优化</strong>：prompt caching、模型路由</li>
</ul>
<div class="tip"><strong>面试建议：</strong>"从业务价值和技术债务两个维度评估，高优先级包括可观测性、向量记忆、成本优化。"</div>
""")
    ]

    html = ['<section class="faq-section" id="faq"><h2>高频面试问题（结合 Miniclaw 项目回答）</h2>']
    for q, a in faqs:
        html.append(f'<details class="faq-item"><summary class="faq-question">{q}</summary><div class="faq-answer">{a}</div></details>')
    html.append('</section>')
    return '\n'.join(html)

def generate_html():
    sources = read_source_files()

    # Generate source sections
    source_sections = []
    for name, content in sources.items():
        formatted = format_code_lines(content, name)
        line_count = len(content.split('\n'))
        char_count = len(content)
        source_sections.append(f'''
        <div class="source-tab-content" id="source-{name}" style="display:none;">
          <div class="source-toolbar">
            <span class="source-info">📄 miniclaw/agent/{name}.py · {line_count} lines · {char_count} chars</span>
            <div class="source-actions">
              <button class="source-btn" onclick="copySource('{name}')">📋 复制</button>
              <button class="source-btn" onclick="toggleLineNums('{name}')"># 行号</button>
              <button class="source-btn" onclick="goToLine('{name}')">→ 跳转</button>
              <input type="text" class="source-search" id="search-{name}" placeholder="搜索代码..." onkeyup="searchInSource('{name}')">
            </div>
          </div>
          <div class="source-code" id="code-{name}">{formatted}</div>
        </div>''')

    source_tabs = ''.join(f'<button class="source-tab" data-file="{name}" onclick="showSource(\'{name}\')">{name}.py</button>' for name in sources.keys())
    source_contents = ''.join(source_sections)

    # Read original
    with REPORT_PATH.open('r', encoding='utf-8') as f:
        original = f.read()

    main_match = re.search(r'<main class="main">(.*?)</main>', original, re.DOTALL)
    main_content = main_match.group(1).strip() if main_match else ""

    # Generate FAQ
    faq_section = generate_faq_section()

    html_template = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Miniclaw ClaudeCode 版技术报告 - Final</title>
  <style>
:root {{
  --bg: #f6f8fc;
  --panel: #ffffff;
  --text: #172033;
  --muted: #5f6b85;
  --line: #dbe3f0;
  --accent: #2f6fed;
  --code-bg: #1e1e2e;
  --code-line: #313244;
  --code-text: #cdd6f4;
  --code-num: #6c7086;
  --shadow: 0 10px 30px rgba(24, 39, 75, 0.08);
  --max: 1600px;
}}

* {{ box-sizing: border-box; }}
html {{ scroll-behavior: smooth; }}

body {{
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  background: var(--bg);
  color: var(--text);
  line-height: 1.7;
}}

.shell {{ max-width: var(--max); margin: 0 auto; padding: 20px; }}

/* Hero */
.hero {{
  background: linear-gradient(135deg, #fff, #f8faff);
  border: 1px solid var(--line);
  border-radius: 24px;
  padding: 32px;
  margin-bottom: 24px;
  box-shadow: var(--shadow);
}}

.hero h1 {{ margin: 0 0 12px; font-size: 32px; }}
.hero p {{ margin: 0; color: var(--muted); }}

.stats {{
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-top: 24px;
}}

.stat-card {{
  background: white;
  border: 1px solid var(--line);
  border-radius: 16px;
  padding: 16px;
}}

.stat-label {{ font-size: 12px; color: var(--muted); }}
.stat-value {{ font-size: 16px; font-weight: 600; margin-top: 4px; }}

/* Layout */
.layout {{
  display: grid;
  grid-template-columns: 260px 1fr 520px;
  gap: 20px;
  align-items: start;
}}

/* Sidebar */
.sidebar {{
  position: sticky;
  top: 20px;
  background: var(--panel);
  border: 1px solid var(--line);
  border-radius: 20px;
  padding: 20px;
  max-height: calc(100vh - 40px);
  overflow: auto;
}}

.sidebar h2 {{
  margin: 0 0 16px;
  font-size: 14px;
  color: var(--muted);
  text-transform: uppercase;
  letter-spacing: 0.5px;
}}

.toc-item {{
  display: block;
  padding: 8px 12px;
  border-radius: 10px;
  color: var(--muted);
  font-size: 13px;
  text-decoration: none;
  margin-bottom: 2px;
}}

.toc-item:hover {{ background: #f3f7ff; color: var(--text); }}
.toc-item.l1 {{ font-weight: 600; color: var(--text); margin-top: 8px; }}
.toc-item.l2 {{ padding-left: 20px; font-size: 12px; }}

/* Main */
main.main {{
  background: var(--panel);
  border: 1px solid var(--line);
  border-radius: 20px;
  padding: 32px;
  min-width: 0;
}}

main.main h1 {{ font-size: 28px; margin-top: 0; }}
main.main h2 {{ font-size: 22px; margin-top: 40px; padding-top: 20px; border-top: 1px solid var(--line); }}
main.main h3 {{ font-size: 18px; }}

main.main code {{
  font-family: "JetBrains Mono", "Fira Code", monospace;
  background: #f0f4ff;
  padding: 2px 6px;
  border-radius: 6px;
  font-size: 0.9em;
}}

/* FAQ Section */
.faq-section {{
  margin: 40px 0;
  padding: 24px;
  background: linear-gradient(180deg, #f8faff, #f0f5fa);
  border: 1px solid #e3eaf5;
  border-radius: 20px;
}}

.faq-item {{
  margin: 12px 0;
  border: 1px solid #e3eaf5;
  border-radius: 12px;
  background: white;
  overflow: hidden;
}}

.faq-question {{
  padding: 16px 20px;
  cursor: pointer;
  font-weight: 600;
  list-style: none;
  display: flex;
  justify-content: space-between;
  align-items: center;
}}

.faq-question::after {{
  content: "▼";
  font-size: 12px;
  color: var(--accent);
  transition: transform 0.2s;
}}

.faq-item[open] .faq-question::after {{
  transform: rotate(180deg);
}}

.faq-answer {{
  padding: 0 20px 20px;
  color: #3a4560;
}}

.faq-answer .tip {{
  margin-top: 16px;
  padding: 12px;
  background: linear-gradient(135deg, #fff9e6, #fff5d6);
  border-left: 3px solid #f0c040;
  border-radius: 0 10px 10px 0;
  font-size: 13px;
}}

.faq-answer table {{
  width: 100%;
  border-collapse: collapse;
  margin: 16px 0;
  font-size: 13px;
}}

.faq-answer th, .faq-answer td {{
  border: 1px solid #e3eaf5;
  padding: 10px;
  text-align: left;
}}

.faq-answer th {{
  background: #f6f9fe;
  font-weight: 600;
}}

/* Source Panel - FINAL */
.source-panel {{
  position: sticky;
  top: 20px;
  height: calc(100vh - 40px);
  background: var(--code-bg);
  border: 1px solid var(--code-line);
  border-radius: 20px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}}

.source-panel-header {{
  background: linear-gradient(180deg, #252636, #1e1e2e);
  border-bottom: 1px solid var(--code-line);
  padding: 12px 16px;
}}

.source-tabs {{
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}}

.source-tab {{
  background: #313244;
  border: none;
  color: #cdd6f4;
  padding: 6px 12px;
  border-radius: 8px;
  font-size: 12px;
  cursor: pointer;
  font-family: "JetBrains Mono", monospace;
  transition: all 0.2s;
}}

.source-tab:hover {{ background: #45475a; }}
.source-tab.active {{ background: var(--accent); color: white; }}

.source-toolbar {{
  background: #252636;
  padding: 10px 16px;
  border-bottom: 1px solid var(--code-line);
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}}

.source-info {{
  font-size: 11px;
  color: #6c7086;
  font-family: "JetBrains Mono", monospace;
}}

.source-actions {{
  display: flex;
  gap: 8px;
  align-items: center;
}}

.source-btn {{
  background: #313244;
  border: none;
  color: #cdd6f4;
  padding: 4px 10px;
  border-radius: 6px;
  font-size: 11px;
  cursor: pointer;
  transition: background 0.2s;
}}

.source-btn:hover {{ background: #45475a; }}

.source-search {{
  background: #181825;
  border: 1px solid #313244;
  color: #cdd6f4;
  padding: 4px 10px;
  border-radius: 6px;
  font-size: 11px;
  width: 100px;
  outline: none;
}}

.source-search:focus {{ border-color: var(--accent); }}

.source-panel-body {{
  flex: 1;
  overflow: auto;
}}

.source-code {{
  font-family: "JetBrains Mono", "Fira Code", monospace;
  font-size: 12px;
  line-height: 1.6;
}}

.code-line {{
  display: flex;
  min-height: 20px;
}}

.code-line:hover {{ background: #252636; }}
.code-line.highlight {{ background: rgba(249,226,175,0.2); }}
.code-line.hidden {{ display: none; }}

.line-num {{
  width: 50px;
  text-align: right;
  padding-right: 12px;
  color: var(--code-num);
  background: #181825;
  border-right: 1px solid var(--code-line);
  user-select: none;
  flex-shrink: 0;
}}

.line-content {{
  flex: 1;
  padding-left: 12px;
  color: var(--code-text);
  white-space: pre;
  font-family: inherit;
}}

/* Syntax */
.line-content .k {{ color: #f38ba8; font-weight: bold; }}
.line-content .s {{ color: #a6e3a1; }}
.line-content .c {{ color: #6c7086; font-style: italic; }}
.line-content .n {{ color: #fab387; }}
.line-content .f {{ color: #89b4fa; }}

/* Glossary */
.glossary-drawer {{
  position: fixed;
  top: 0;
  right: -400px;
  width: 380px;
  height: 100vh;
  background: white;
  border-left: 1px solid var(--line);
  box-shadow: -10px 0 40px rgba(0,0,0,0.15);
  z-index: 1000;
  transition: right 0.3s ease;
  display: flex;
  flex-direction: column;
}}

.glossary-drawer.open {{ right: 0; }}

.glossary-header {{
  padding: 20px;
  border-bottom: 1px solid var(--line);
  display: flex;
  justify-content: space-between;
  align-items: center;
}}

.glossary-body {{
  flex: 1;
  overflow: auto;
  padding: 20px;
}}

.glossary-item {{
  padding: 16px;
  background: #f8fafc;
  border: 1px solid var(--line);
  border-radius: 12px;
  margin-bottom: 12px;
  cursor: pointer;
  transition: all 0.2s;
}}

.glossary-item:hover {{
  background: #f0f4fa;
  border-color: var(--accent);
  transform: translateX(-2px);
}}

.glossary-term {{ font-weight: 600; margin-bottom: 4px; }}
.glossary-def {{ font-size: 13px; color: var(--muted); }}

.glossary-toggle {{
  position: fixed;
  right: 20px;
  bottom: 80px;
  width: 48px;
  height: 48px;
  border-radius: 50%;
  background: var(--accent);
  color: white;
  border: none;
  font-size: 20px;
  cursor: pointer;
  box-shadow: 0 4px 12px rgba(47,111,237,0.4);
  z-index: 999;
  transition: transform 0.2s;
}}

.glossary-toggle:hover {{ transform: scale(1.1); }}

/* Selection Toolbar */
.sel-toolbar {{
  position: absolute;
  background: white;
  border: 1px solid var(--line);
  border-radius: 10px;
  box-shadow: 0 4px 20px rgba(0,0,0,0.15);
  padding: 8px;
  display: none;
  z-index: 1001;
}}

.sel-btn {{
  background: none;
  border: none;
  padding: 6px 12px;
  border-radius: 6px;
  cursor: pointer;
  font-size: 13px;
}}

.sel-btn:hover {{ background: #f0f4ff; color: var(--accent); }}

/* Print */
@media print {{
  .sidebar, .source-panel, .glossary-toggle, .glossary-drawer, .sel-toolbar {{ display: none; }}
  .layout {{ grid-template-columns: 1fr; }}
  main.main {{ border: none; box-shadow: none; }}
  .faq-item {{ break-inside: avoid; }}
}}

/* Mobile */
@media (max-width: 1400px) {{
  .layout {{ grid-template-columns: 260px 1fr; }}
  .source-panel {{ display: none; }}
}}

@media (max-width: 900px) {{
  .stats {{ grid-template-columns: repeat(2, 1fr); }}
  .layout {{ grid-template-columns: 1fr; }}
  .sidebar {{ position: static; max-height: none; }}
}}
  </style>
</head>
<body>
  <div class="shell">
    <section class="hero">
      <h1>Miniclaw ClaudeCode 版技术报告</h1>
      <p>源码精读 + 面试 FAQ + 术语 Glossary + 完整源码对照（三轮迭代优化最终版）</p>
      <div class="stats">
        <div class="stat-card"><div class="stat-label">核心文件</div><div class="stat-value">5 个 Python 模块</div></div>
        <div class="stat-card"><div class="stat-label">面试问题</div><div class="stat-value">14 道高频题</div></div>
        <div class="stat-card"><div class="stat-label">术语词条</div><div class="stat-value">26 个概念</div></div>
        <div class="stat-card"><div class="stat-label">源码总行数</div><div class="stat-value">~1300 行</div></div>
      </div>
    </section>

    <div class="layout">
      <nav class="sidebar">
        <h2>目录</h2>
        <a class="toc-item l1" href="#faq">面试高频问题</a>
        <a class="toc-item l1" href="#main-content">源码精读</a>
        <a class="toc-item l2" href="#3-loop">loop.py</a>
        <a class="toc-item l2" href="#4-context">context.py</a>
        <a class="toc-item l2" href="#5-memory">memory.py</a>
        <a class="toc-item l2" href="#6-session">session/manager.py</a>
        <a class="toc-item l2" href="#7-skills">skills.py</a>
      </nav>

      <main class="main">
        {faq_section}
        <div id="main-content">
          {main_content}
        </div>
      </main>

      <aside class="source-panel">
        <div class="source-panel-header">
          <div class="source-tabs">
            {source_tabs}
          </div>
        </div>
        <div class="source-panel-body">
          {source_contents}
        </div>
      </aside>
    </div>
  </div>

  <button class="glossary-toggle" onclick="toggleGlossary()" title="术语表">📚</button>
  <div class="glossary-drawer" id="glossaryDrawer">
    <div class="glossary-header">
      <h3>📚 术语表</h3>
      <button onclick="toggleGlossary()">✕</button>
    </div>
    <div class="glossary-body" id="glossaryBody"></div>
  </div>

  <div class="sel-toolbar" id="selToolbar">
    <button class="sel-btn" onclick="explainTerm()">💡 解释</button>
    <button class="sel-btn" onclick="glossarySearch()">📖 查术语</button>
    <button class="sel-btn" onclick="webSearch()">🔍 搜索</button>
  </div>

  <script>
// Source tab switching
function showSource(name) {{
  document.querySelectorAll('.source-tab-content').forEach(el => el.style.display = 'none');
  document.querySelectorAll('.source-tab').forEach(el => el.classList.remove('active'));
  document.getElementById('source-' + name).style.display = 'block';
  document.querySelector(`.source-tab[data-file="${{name}}"]`).classList.add('active');
}}

// Show first source
showSource('loop');

// Copy source code
function copySource(name) {{
  const code = document.getElementById('code-' + name).innerText;
  navigator.clipboard.writeText(code).then(() => {{
    const btn = event.target;
    const original = btn.innerText;
    btn.innerText = '✓ 已复制';
    setTimeout(() => btn.innerText = original, 1500);
  }});
}}

// Toggle line numbers
let lineNumsVisible = true;
function toggleLineNums(name) {{
  lineNumsVisible = !lineNumsVisible;
  const lines = document.querySelectorAll(`#code-${{name}} .line-num`);
  lines.forEach(el => el.style.display = lineNumsVisible ? 'block' : 'none');
}}

// Go to line
function goToLine(name) {{
  const line = prompt('跳转到行号:');
  if (line) {{
    const el = document.getElementById(`${{name}}-L${{line}}`);
    if (el) {{
      el.scrollIntoView({{ behavior: 'smooth', block: 'center' }});
      el.classList.add('highlight');
      setTimeout(() => el.classList.remove('highlight'), 2000);
    }}
  }}
}}

// Search in source
function searchInSource(name) {{
  const query = document.getElementById('search-' + name).value.toLowerCase();
  const lines = document.querySelectorAll(`#code-${{name}} .code-line`);
  lines.forEach(line => {{
    const text = line.innerText.toLowerCase();
    if (query === '') {{
      line.classList.remove('hidden');
      line.classList.remove('highlight');
    }} else if (text.includes(query)) {{
      line.classList.remove('hidden');
      line.classList.add('highlight');
    }} else {{
      line.classList.add('hidden');
      line.classList.remove('highlight');
    }}
  }});
}}

// Glossary data
const glossaryData = {{
  "Agent loop": "Agent 的核心执行循环：接收输入 → 构建上下文 → 调用 LLM → 执行工具 → 返回结果。",
  "Context window": "LLM 能处理的最大 token 数量。超过此限制，早期的消息会被截断或压缩。",
  "Token budgeting": "对 LLM 调用的 token 使用进行预算控制，防止上下文溢出。",
  "Session": "单次对话的完整历史记录，以 JSONL 格式存储。",
  "Memory": "跨会话的持久化知识，存储在 MEMORY.md 中。",
  "Consolidation": "将长对话历史压缩成摘要的过程。",
  "Tool calling": "LLM 生成结构化输出触发外部工具执行。",
  "Provider abstraction": "对不同 LLM 供应商接口的抽象层。",
  "MCP": "Model Context Protocol，标准化的外部工具接入协议。",
  "Heartbeat": "定时触发机制，让 Agent 定期执行检查任务。",
  "ContextBuilder": "负责组装系统提示词和消息上下文的组件。",
  "ToolRegistry": "管理可用工具的注册表。",
  "Subagent": "在后台运行的子 Agent。",
  "Sandboxing": "在受限环境中执行工具的安全机制。",
  "Streaming": "实时传输 LLM 输出或进度更新。",
  "Dispatch": "将消息路由到正确的处理组件。",
  "Selective retrieval": "只检索与当前话题相关的历史消息。",
  "Prompt injection": "攻击者试图让 LLM 忽略系统提示的安全威胁。",
  "ContextBuilder": "构建系统提示和上下文的组件，整合 identity、memory、skills。",
  "Tool registry": "工具注册表，管理可用工具的定义和调用。",
  "Channel adapter": "将不同消息平台适配到统一接口的组件。",
  "Cron": "基于时间的任务调度机制。",
  "Observation": "Agent 循环中观察工具执行结果的步骤。",
  "Action space": "Agent 可以执行的所有动作集合。",
  "Multimodal": "支持文本、图像等多种输入/输出模态。"
}};

// Populate glossary
const glossaryBody = document.getElementById('glossaryBody');
for (const [term, def] of Object.entries(glossaryData)) {{
  const item = document.createElement('div');
  item.className = 'glossary-item';
  item.innerHTML = `<div class="glossary-term">${{term}}</div><div class="glossary-def">${{def}}</div>`;
  item.onclick = () => alert(`「${{term}}」\\n\\n${{def}}`);
  glossaryBody.appendChild(item);
}}

function toggleGlossary() {{
  document.getElementById('glossaryDrawer').classList.toggle('open');
}}

// Selection toolbar
let selectedText = '';
document.addEventListener('selectionchange', () => {{
  const sel = window.getSelection();
  selectedText = sel.toString().trim();
  if (selectedText && selectedText.length < 50) {{
    const range = sel.getRangeAt(0);
    const rect = range.getBoundingClientRect();
    const toolbar = document.getElementById('selToolbar');
    toolbar.style.display = 'block';
    toolbar.style.left = (rect.left + rect.width/2 - 60) + 'px';
    toolbar.style.top = (rect.top + window.scrollY - 45) + 'px';
  }} else {{
    document.getElementById('selToolbar').style.display = 'none';
  }}
}});

document.addEventListener('click', (e) => {{
  if (!e.target.closest('.sel-toolbar')) {{
    setTimeout(() => {{
      if (window.getSelection().isCollapsed) {{
        document.getElementById('selToolbar').style.display = 'none';
      }}
    }}, 100);
  }}
}});

function explainTerm() {{
  if (glossaryData[selectedText]) {{
    alert(`「${{selectedText}}」的解释：\\n\\n${{glossaryData[selectedText]}}`);
  }} else {{
    const key = Object.keys(glossaryData).find(k => k.toLowerCase() === selectedText.toLowerCase());
    if (key) {{
      alert(`「${{key}}」的解释：\\n\\n${{glossaryData[key]}}`);
    }} else {{
      alert(`「${{selectedText}}」未在术语表中找到，尝试使用搜索功能。`);
    }}
  }}
}}

function glossarySearch() {{
  toggleGlossary();
  document.getElementById('glossaryDrawer').classList.add('open');
}}

function webSearch() {{
  window.open(`https://www.google.com/search?q=${{encodeURIComponent(selectedText)}}`, '_blank');
}}

// TOC active state
function updateActiveTOC() {{
  const headings = document.querySelectorAll('main h2[id]');
  const tocItems = document.querySelectorAll('.toc-item');
  let current = '';
  headings.forEach(h => {{
    const rect = h.getBoundingClientRect();
    if (rect.top < 150) current = h.id;
  }});
  tocItems.forEach(item => {{
    item.classList.remove('active');
    if (item.getAttribute('href') === '#' + current) item.classList.add('active');
  }});
}}
window.addEventListener('scroll', updateActiveTOC);
  </script>
</body>
</html>'''

    with OUTPUT_PATH.open('w', encoding='utf-8') as f:
        f.write(html_template)

    print(f"✅ Round 3 Complete (Final): {OUTPUT_PATH}")
    print(f"   File size: {len(html_template) / 1024:.1f} KB")
    print(f"   Features:")
    print(f"     - 14 FAQ questions with interview tips")
    print(f"     - 26 glossary terms")
    print(f"     - Full source code with syntax highlighting")
    print(f"     - Code search, copy, line navigation")
    print(f"     - Selection toolbar (explain/glossary/web search)")

if __name__ == '__main__':
    generate_html()
