#!/usr/bin/env python3
"""Generate Miniclaw HTML report - Final with GitHub Light theme and enhanced syntax highlighting."""

import html
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SOURCE_ROOT = ROOT / "miniclaw_upstream_resume_patch" / "miniclaw"
REPORT_PATH = ROOT / "miniclaw_integrated_source_annotations_report_light.html"
OUTPUT_PATH = ROOT / "miniclaw_ClaudeCode.html"

def escape_code(code):
    return html.escape(code)

def calculate_indent(line):
    """Calculate indent level based on leading spaces."""
    stripped = line.lstrip(' ')
    if not stripped or not line.startswith(' '):
        return 0
    spaces = len(line) - len(stripped)
    # Assuming 4 spaces per indent level
    return min(spaces // 4, 8)  # Max 8 levels

def highlight_python_enhanced(code):
    """Enhanced Python syntax highlighting with GitHub Light theme colors."""
    # Keywords
    keywords = r'\b(def|class|return|if|elif|else|for|while|try|except|finally|with|as|import|from|pass|break|continue|lambda|async|await|yield|raise|assert|del|global|nonlocal|and|or|not|in|is)\b'
    code = re.sub(keywords, r'<span class="k">\1</span>', code)

    # Constants (True, False, None)
    code = re.sub(r'\b(True|False|None)\b', r'<span class="kc">\1</span>', code)

    # Self and cls
    code = re.sub(r'\b(self|cls)\b', r'<span class="self">\1</span>', code)

    # Decorators
    code = re.sub(r'(@[a-zA-Z_][a-zA-Z0-9_]*)', r'<span class="dec">\1</span>', code)

    # Class names (capitalized words that appear after 'class' or as type hints)
    code = re.sub(r'\b([A-Z][a-zA-Z0-9_]*(?:Error|Exception|Manager|Builder|Registry|Tool|Provider|Loop|Session|Message|Tool|Config))\b', r'<span class="cl">\1</span>', code)

    # Built-in functions
    builtins = r'\b(print|len|range|enumerate|zip|map|filter|sorted|reversed|sum|min|max|abs|round|pow|divmod|isinstance|issubclass|hasattr|getattr|setattr|delattr|type|id|repr|str|int|float|bool|list|dict|tuple|set|frozenset|open|input|exit|quit|help|dir|vars|locals|globals|eval|exec|compile|__import__)\b'
    code = re.sub(builtins, r'<span class="b">\1</span>', code)

    # Type hints (common types)
    types = r'\b(str|int|float|bool|list|dict|tuple|set|frozenset|bytes|bytearray|memoryview|object|type|NoneType|Any|Optional|Union|List|Dict|Tuple|Set|Callable|Iterator|Iterable|Generator|Coroutine|Awaitable|AsyncIterator|AsyncIterable|Path|datetime|timedelta)\b'
    code = re.sub(types, r'<span class="t">\1</span>', code)

    # Exception names
    code = re.sub(r'\b(BaseException|Exception|ArithmeticError|AssertionError|AttributeError|BlockingIOError|BrokenPipeError|BufferError|BytesWarning|ChildProcessError|ConnectionAbortedError|ConnectionError|ConnectionRefusedError|ConnectionResetError|DeprecationWarning|EOFError|EnvironmentError|FileExistsError|FileNotFoundError|FloatingPointError|FutureWarning|GeneratorExit|IOError|ImportError|ImportWarning|IndentationError|IndexError|InterruptedError|IsADirectoryError|KeyError|KeyboardInterrupt|LookupError|MemoryError|ModuleNotFoundError|NameError|NotADirectoryError|NotImplemented|NotImplementedError|OSError|OverflowError|PendingDeprecationWarning|PermissionError|ProcessLookupError|RecursionError|ReferenceError|ResourceWarning|RuntimeError|RuntimeWarning|StopAsyncIteration|StopIteration|SyntaxError|SyntaxWarning|SystemError|SystemExit|TabError|TimeoutError|TypeError|UnboundLocalError|UnicodeDecodeError|UnicodeEncodeError|UnicodeError|UnicodeTranslationError|UnicodeWarning|UserWarning|ValueError|Warning|ZeroDivisionError)\b', r'<span class="exc">\1</span>', code)

    # Strings (must come after other patterns)
    code = re.sub(r'("""[\s\S]*?""")', r'<span class="s">\1</span>', code)
    code = re.sub(r"('''[\s\S]*?''')", r'<span class="s">\1</span>', code)
    code = re.sub(r'(".*?")', r'<span class="s">\1</span>', code)
    code = re.sub(r"('.*?')", r'<span class="s">\1</span>', code)

    # f-strings
    code = re.sub(r'([fF]".*?")', r'<span class="s">\1</span>', code)
    code = re.sub(r"([fF]'.*?')", r'<span class="s">\1</span>', code)

    # Comments (must come after strings)
    code = re.sub(r'(#.*)$', r'<span class="c">\1</span>', code)

    # Numbers
    code = re.sub(r'\b(\d+\.?\d*)\b', r'<span class="n">\1</span>', code)

    # Function calls (word followed by opening parenthesis)
    code = re.sub(r'\b([a-z_][a-z0-9_]*)\s*\(', r'<span class="f">\1</span>(', code)

    # Method calls (dot followed by word and parenthesis)
    code = re.sub(r'\.([a-z_][a-z0-9_]*)\s*\(', r'.<span class="m">\1</span>(', code)

    # Operators
    operators = r'([+\-*/%=<>!&|^~]+)'
    code = re.sub(operators, r'<span class="o">\1</span>', code)

    return code

def format_code_lines(code, filename):
    """Format code with line numbers, syntax highlighting, and indent markers."""
    lines = code.split('\n')
    result = []
    for i, line in enumerate(lines, 1):
        highlighted = highlight_python_enhanced(escape_code(line))
        indent_level = calculate_indent(line)
        indent_attr = f' data-indent="{indent_level}"' if indent_level > 0 else ''
        result.append(f'<div class="code-line" id="{filename}-L{i}" data-line="{i}"><span class="line-num">{i}</span><code class="line-content"{indent_attr}>{highlighted or " "}</code></div>')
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

    # Read original content
    with REPORT_PATH.open('r', encoding='utf-8') as f:
        original = f.read()

    main_match = re.search(r'<main class="main">(.*?)</main>', original, re.DOTALL)
    main_content = main_match.group(1).strip() if main_match else ""

    html_template = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Miniclaw ClaudeCode 版技术报告 - GitHub Light</title>
  <style>
:root {{
  --bg: #f6f8fc;
  --panel: #ffffff;
  --text: #172033;
  --muted: #5f6b85;
  --line: #dbe3f0;
  --accent: #2f6fed;
  --code-bg: #ffffff;
  --code-line: #e1e4e8;
  --code-text: #24292e;
  --code-num: #6a737d;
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

.layout {{
  display: grid;
  grid-template-columns: 260px 1fr 520px;
  gap: 20px;
  align-items: start;
}}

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

/* Source Panel */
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
  background: linear-gradient(180deg, #f6f8fa, #ffffff);
  border-bottom: 1px solid var(--code-line);
  padding: 12px 16px;
}}

.source-tabs {{
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}}

.source-tab {{
  background: #e1e4e8;
  border: none;
  color: #24292e;
  padding: 6px 12px;
  border-radius: 8px;
  font-size: 12px;
  cursor: pointer;
  font-family: "JetBrains Mono", monospace;
  transition: all 0.2s;
}}

.source-tab:hover {{ background: #d1d5da; }}
.source-tab.active {{ background: var(--accent); color: white; }}

.source-toolbar {{
  background: #f6f8fa;
  padding: 10px 16px;
  border-bottom: 1px solid var(--code-line);
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}}

.source-info {{
  font-size: 11px;
  color: #6a737d;
  font-family: "JetBrains Mono", monospace;
}}

.source-actions {{
  display: flex;
  gap: 8px;
  align-items: center;
}}

.source-btn {{
  background: #e1e4e8;
  border: none;
  color: #24292e;
  padding: 4px 10px;
  border-radius: 6px;
  font-size: 11px;
  cursor: pointer;
  transition: background 0.2s;
}}

.source-btn:hover {{ background: #d1d5da; }}

.source-search {{
  background: #ffffff;
  border: 1px solid #d1d5da;
  color: #24292e;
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

.code-line:hover {{ background: #f6f8fa; }}
.code-line.highlight {{ background: rgba(255, 223, 128, 0.4); }}
.code-line.hidden {{ display: none; }}

.line-num {{
  width: 50px;
  text-align: right;
  padding-right: 12px;
  color: var(--code-num);
  background: #f6f8fa;
  border-right: 1px solid var(--code-line);
  user-select: none;
  flex-shrink: 0;
  font-size: 11px;
}}

.line-content {{
  flex: 1;
  padding-left: 12px;
  color: var(--code-text);
  white-space: pre;
  font-family: inherit;
}}

/* Indent Guides - Only show on indented lines */
.line-content[data-indent="1"] {{ background-image: linear-gradient(to right, #e1e4e8 1px, transparent 1px); background-size: 24px 100%; background-repeat: no-repeat; background-position: 12px 0; }}
.line-content[data-indent="2"] {{ background-image: linear-gradient(to right, #e1e4e8 1px, transparent 1px), linear-gradient(to right, #e1e4e8 1px, transparent 1px); background-size: 24px 100%; background-repeat: no-repeat; background-position: 12px 0, 36px 0; }}
.line-content[data-indent="3"] {{ background-image: linear-gradient(to right, #e1e4e8 1px, transparent 1px), linear-gradient(to right, #e1e4e8 1px, transparent 1px), linear-gradient(to right, #e1e4e8 1px, transparent 1px); background-size: 24px 100%; background-repeat: no-repeat; background-position: 12px 0, 36px 0, 60px 0; }}
.line-content[data-indent="4"] {{ background-image: linear-gradient(to right, #e1e4e8 1px, transparent 1px), linear-gradient(to right, #e1e4e8 1px, transparent 1px), linear-gradient(to right, #e1e4e8 1px, transparent 1px), linear-gradient(to right, #e1e4e8 1px, transparent 1px); background-size: 24px 100%; background-repeat: no-repeat; background-position: 12px 0, 36px 0, 60px 0, 84px 0; }}
.line-content[data-indent="5"] {{ background-image: linear-gradient(to right, #e1e4e8 1px, transparent 1px), linear-gradient(to right, #e1e4e8 1px, transparent 1px), linear-gradient(to right, #e1e4e8 1px, transparent 1px), linear-gradient(to right, #e1e4e8 1px, transparent 1px), linear-gradient(to right, #e1e4e8 1px, transparent 1px); background-size: 24px 100%; background-repeat: no-repeat; background-position: 12px 0, 36px 0, 60px 0, 84px 0, 108px 0; }}
.line-content[data-indent="6"] {{ background-image: linear-gradient(to right, #e1e4e8 1px, transparent 1px), linear-gradient(to right, #e1e4e8 1px, transparent 1px), linear-gradient(to right, #e1e4e8 1px, transparent 1px), linear-gradient(to right, #e1e4e8 1px, transparent 1px), linear-gradient(to right, #e1e4e8 1px, transparent 1px), linear-gradient(to right, #e1e4e8 1px, transparent 1px); background-size: 24px 100%; background-repeat: no-repeat; background-position: 12px 0, 36px 0, 60px 0, 84px 0, 108px 0, 132px 0; }}
.line-content[data-indent="7"] {{ background-image: linear-gradient(to right, #e1e4e8 1px, transparent 1px), linear-gradient(to right, #e1e4e8 1px, transparent 1px), linear-gradient(to right, #e1e4e8 1px, transparent 1px), linear-gradient(to right, #e1e4e8 1px, transparent 1px), linear-gradient(to right, #e1e4e8 1px, transparent 1px), linear-gradient(to right, #e1e4e8 1px, transparent 1px), linear-gradient(to right, #e1e4e8 1px, transparent 1px); background-size: 24px 100%; background-repeat: no-repeat; background-position: 12px 0, 36px 0, 60px 0, 84px 0, 108px 0, 132px 0, 156px 0; }}
.line-content[data-indent="8"] {{ background-image: linear-gradient(to right, #e1e4e8 1px, transparent 1px), linear-gradient(to right, #e1e4e8 1px, transparent 1px), linear-gradient(to right, #e1e4e8 1px, transparent 1px), linear-gradient(to right, #e1e4e8 1px, transparent 1px), linear-gradient(to right, #e1e4e8 1px, transparent 1px), linear-gradient(to right, #e1e4e8 1px, transparent 1px), linear-gradient(to right, #e1e4e8 1px, transparent 1px), linear-gradient(to right, #e1e4e8 1px, transparent 1px); background-size: 24px 100%; background-repeat: no-repeat; background-position: 12px 0, 36px 0, 60px 0, 84px 0, 108px 0, 132px 0, 156px 0, 180px 0; }}

/* GitHub Light Theme Syntax - Enhanced */
.line-content .k {{ color: #d73a49; font-weight: bold; }} /* keywords - red */
.line-content .kc {{ color: #005cc5; }} /* constants (True, False, None) - blue */
.line-content .s {{ color: #032f62; }} /* strings - dark blue */
.line-content .c {{ color: #6a737d; font-style: italic; }} /* comments - gray */
.line-content .n {{ color: #005cc5; }} /* numbers - blue */
.line-content .f {{ color: #6f42c1; }} /* functions - purple */
.line-content .m {{ color: #c24e00; }} /* methods - orange */
.line-content .cl {{ color: #22863a; }} /* class names - green */
.line-content .dec {{ color: #6f42c1; }} /* decorators - purple */
.line-content .o {{ color: #d73a49; }} /* operators - red */
.line-content .b {{ color: #005cc5; font-weight: bold; }} /* builtins - blue */
.line-content .t {{ color: #22863a; }} /* types - green */
.line-content .self {{ color: #d73a49; font-style: italic; }} /* self/cls - red italic */
.line-content .exc {{ color: #d73a49; }} /* exceptions - red */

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
      <p>源码精读 + 面试 FAQ + 术语 Glossary + 完整源码对照（GitHub Light 主题）</p>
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
        <a class="toc-item l2" href="#3-looppy-文件级精读">loop.py</a>
        <a class="toc-item l2" href="#4-contextpy-文件级精读">context.py</a>
        <a class="toc-item l2" href="#5-memorypy长期记忆不是魔法而是另一次受控工具调用">memory.py</a>
        <a class="toc-item l2" href="#6-sessionmanagerpy会话层和记忆层为什么必须分开">session/manager.py</a>
        <a class="toc-item l2" href="#7-skillspyskill-机制为什么是目录-按需加载而不是全量-prompt-注入">skills.py</a>
      </nav>

      <main class="main">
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
  "Prompt injection": "攻击者试图让 LLM 忽略系统提示的安全威胁。"
}};

// Populate glossary
const glossaryBody = document.getElementById('glossaryBody');
for (const [term, def] of Object.entries(glossaryData)) {{
  const item = document.createElement('div');
  item.className = 'glossary-item';
  item.innerHTML = `<div class="glossary-term">${{term}}</div><div class="glossary-def">${{def}}</div>`;
  item.onclick = () => alert(`「${{term}}」\n\n${{def}}`);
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
    alert(`「${{selectedText}}」的解释：\n\n${{glossaryData[selectedText]}}`);
  }} else {{
    const key = Object.keys(glossaryData).find(k => k.toLowerCase() === selectedText.toLowerCase());
    if (key) {{
      alert(`「${{key}}」的解释：\n\n${{glossaryData[key]}}`);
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

    print(f"✅ Generated GitHub Light themed HTML: {OUTPUT_PATH}")
    print(f"   File size: {len(html_template) / 1024:.1f} KB")
    print(f"   Features:")
    print(f"     - Indent guides only on indented lines")
    print(f"     - Enhanced syntax highlighting (15 token types)")
    print(f"     - GitHub Light color scheme")

if __name__ == '__main__':
    generate_html()
