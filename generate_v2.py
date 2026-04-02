#!/usr/bin/env python3
"""Generate Miniclaw HTML report - Round 1: Fix code display issues."""

import html
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SOURCE_ROOT = ROOT / "miniclaw_upstream_resume_patch" / "miniclaw"
REPORT_PATH = ROOT / "miniclaw_integrated_source_annotations_report_light.html"
OUTPUT_PATH = ROOT / "miniclaw_ClaudeCode.html"

def escape_code(code):
    """Escape HTML entities."""
    return html.escape(code)

def format_code_lines(code, filename):
    """Format code with line numbers."""
    lines = code.split('\n')
    result = []
    for i, line in enumerate(lines, 1):
        escaped = escape_code(line)
        result.append(f'<div class="code-line" id="{filename}-L{i}"><span class="line-num">{i}</span><code class="line-content">{escaped or " "}</code></div>')
    return '\n'.join(result)

def read_source_files():
    """Read all source files."""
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
            files[name] = f"# Error loading {path}: {e}"
    return files

def generate_html():
    """Generate complete HTML."""
    sources = read_source_files()

    # Generate source panel content for each file
    source_sections = []
    for name, content in sources.items():
        formatted = format_code_lines(content, name)
        source_sections.append(f'''
        <div class="source-tab-content" id="source-{name}" style="display:none;">
          <div class="source-header">miniclaw/agent/{name}.py ({len(content.split(chr(10)))} lines)</div>
          <div class="source-code">{formatted}</div>
        </div>''')

    source_tabs = ''.join(f'<button class="source-tab" onclick="showSource(\'{name}\')">{name}.py</button>' for name in sources.keys())
    source_contents = ''.join(source_sections)

    # Read original content
    with REPORT_PATH.open('r', encoding='utf-8') as f:
        original = f.read()

    # Extract main content
    import re
    main_match = re.search(r'<main class="main">(.*?)</main>', original, re.DOTALL)
    main_content = main_match.group(1).strip() if main_match else ""

    html_template = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Miniclaw ClaudeCode 版技术报告</title>
  <style>
:root {{
  --bg: #f6f8fc;
  --panel: #ffffff;
  --text: #172033;
  --muted: #5f6b85;
  --line: #dbe3f0;
  --accent: #2f6fed;
  --accent-2: #6d5efc;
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

/* Header */
.hero {{
  background: linear-gradient(135deg, #fff, #f8faff);
  border: 1px solid var(--line);
  border-radius: 24px;
  padding: 32px;
  margin-bottom: 24px;
  box-shadow: var(--shadow);
}}

.hero h1 {{
  margin: 0 0 12px;
  font-size: 32px;
}}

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
  grid-template-columns: 260px 1fr 480px;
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

.toc-item:hover {{
  background: #f3f7ff;
  color: var(--text);
}}

.toc-item.l1 {{ font-weight: 600; color: var(--text); margin-top: 8px; }}
.toc-item.l2 {{ padding-left: 20px; font-size: 12px; }}

/* Main Content */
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

/* Source Panel - FIXED */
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
  padding: 16px;
}}

.source-tabs {{
  display: flex;
  gap: 8px;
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
}}

.source-tab:hover {{ background: #45475a; }}
.source-tab.active {{ background: var(--accent); color: white; }}

.source-panel-body {{
  flex: 1;
  overflow: auto;
}}

.source-header {{
  background: #252636;
  padding: 8px 16px;
  font-size: 11px;
  color: #6c7086;
  font-family: "JetBrains Mono", monospace;
  border-bottom: 1px solid var(--code-line);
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
}}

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
  .sidebar, .source-panel, .glossary-toggle, .glossary-drawer {{ display: none; }}
  .layout {{ grid-template-columns: 1fr; }}
  main.main {{ border: none; box-shadow: none; }}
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
    <!-- Hero -->
    <section class="hero">
      <h1>Miniclaw ClaudeCode 版技术报告</h1>
      <p>源码精读 + 面试 FAQ + 术语 Glossary + 完整源码对照（三轮迭代优化版）</p>
      <div class="stats">
        <div class="stat-card">
          <div class="stat-label">核心文件</div>
          <div class="stat-value">5 个 Python 模块</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">面试问题</div>
          <div class="stat-value">14 道高频题</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">术语词条</div>
          <div class="stat-value">26 个概念</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">源码总行数</div>
          <div class="stat-value">~1300 行</div>
        </div>
      </div>
    </section>

    <div class="layout">
      <!-- Sidebar -->
      <nav class="sidebar">
        <h2>目录</h2>
        <a class="toc-item l1" href="#overview">项目概览</a>
        <a class="toc-item l1" href="#faq">面试高频问题</a>
        <a class="toc-item l2" href="#faq-context">上下文处理</a>
        <a class="toc-item l2" href="#faq-memory">Session vs Memory</a>
        <a class="toc-item l2" href="#faq-arch">架构设计</a>
        <a class="toc-item l1" href="#source">源码精读</a>
        <a class="toc-item l2" href="#loop">loop.py</a>
        <a class="toc-item l2" href="#context">context.py</a>
        <a class="toc-item l2" href="#memory">memory.py</a>
        <a class="toc-item l2" href="#session">session/manager.py</a>
        <a class="toc-item l2" href="#skills">skills.py</a>
      </nav>

      <!-- Main Content -->
      <main class="main">
        {main_content}
      </main>

      <!-- Source Panel (FIXED) -->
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

  <!-- Glossary Drawer -->
  <button class="glossary-toggle" onclick="toggleGlossary()">📚</button>
  <div class="glossary-drawer" id="glossaryDrawer">
    <div class="glossary-header">
      <h3>术语表</h3>
      <button onclick="toggleGlossary()">✕</button>
    </div>
    <div class="glossary-body" id="glossaryBody"></div>
  </div>

  <!-- Selection Toolbar -->
  <div class="sel-toolbar" id="selToolbar">
    <button class="sel-btn" onclick="explainTerm()">💡 解释</button>
    <button class="sel-btn" onclick="searchTerm()">🔍 搜索</button>
  </div>

  <script>
// Source tab switching
function showSource(name) {{
  document.querySelectorAll('.source-tab-content').forEach(el => el.style.display = 'none');
  document.querySelectorAll('.source-tab').forEach(el => el.classList.remove('active'));
  document.getElementById('source-' + name).style.display = 'block';
  event.target.classList.add('active');
}}

// Show first source by default
showSource('loop');

// Glossary data
const glossary = {{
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
  "Prompt injection": "攻击者试图让 LLM 忽略系统提示的安全威胁。"
}};

// Populate glossary
const glossaryBody = document.getElementById('glossaryBody');
for (const [term, def] of Object.entries(glossary)) {{
  const item = document.createElement('div');
  item.className = 'glossary-item';
  item.innerHTML = `<div class="glossary-term">${{term}}</div><div class="glossary-def">${{def}}</div>`;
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
    toolbar.style.left = rect.left + 'px';
    toolbar.style.top = (rect.top - 40) + 'px';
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
  if (glossary[selectedText]) {{
    alert(`「${{selectedText}}」的解释：\\n\\n${{glossary[selectedText]}}`);
  }} else {{
    alert(`「${{selectedText}}」未在术语表中找到，建议尝试搜索功能。`);
  }}
}}

function searchTerm() {{
  window.open(`https://www.google.com/search?q=${{encodeURIComponent(selectedText)}}`, '_blank');
}}
  </script>
</body>
</html>'''

    with OUTPUT_PATH.open('w', encoding='utf-8') as f:
        f.write(html_template)

    print(f"✅ Round 1 Complete: {OUTPUT_PATH}")
    print(f"   File size: {len(html_template) / 1024:.1f} KB")

if __name__ == '__main__':
    generate_html()
