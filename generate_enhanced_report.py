#!/usr/bin/env python3
"""Generate enhanced Miniclaw HTML report with interview FAQ, glossary, and source code panel."""

import html as html_module
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SOURCE_ROOT = ROOT / "miniclaw_upstream_resume_patch" / "miniclaw"
LIGHT_REPORT_PATH = ROOT / "miniclaw_integrated_source_annotations_report_light.html"
OUTPUT_PATH = ROOT / "miniclaw_integrated_source_annotations_interview_glossary.html"

def escape_code(code):
    """Escape HTML entities in code."""
    return html_module.escape(code)

def format_source_code(code, filename):
    """Format source code with line numbers for display."""
    lines = code.split('\n')
    result = []
    for i, line in enumerate(lines, 1):
        escaped = escape_code(line)
        result.append(f'    <div class="line" id="{filename}-L{i}" data-line="{i}"><span class="line-num">{i}</span><span class="line-content">{escaped or " "}</span></div>')
    return '\n'.join(result)

def main():
    # Read original HTML to extract main content
    with LIGHT_REPORT_PATH.open('r', encoding='utf-8') as f:
        original = f.read()

    # Extract content between <main class="main"> and </main>
    main_match = re.search(r'<main class="main">(.*)</main>', original, re.DOTALL)
    main_content = main_match.group(1).strip() if main_match else ""

    # Read source files
    src_files = {}
    file_paths = [
        (SOURCE_ROOT / "agent" / "loop.py", 'loop.py'),
        (SOURCE_ROOT / "agent" / "context.py", 'context.py'),
        (SOURCE_ROOT / "agent" / "memory.py", 'memory.py'),
        (SOURCE_ROOT / "session" / "manager.py", 'manager.py'),
        (SOURCE_ROOT / "agent" / "skills.py", 'skills.py'),
    ]

    for path, name in file_paths:
        try:
            with path.open('r', encoding='utf-8') as f:
                src_files[name] = f.read()
        except Exception as e:
            src_files[name] = f"# Could not load {path}: {e}"

    # Format source code
    source_data = {
        name: format_source_code(content, name.replace('.py', ''))
        for name, content in src_files.items()
    }

    # Generate HTML
    html_parts = []

    # Part 1: Head with styles
    html_parts.append('''<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Miniclaw 源码逐段批注整合报告（面试增强版）</title>
  <style>
:root {
  --bg: #f6f8fc;
  --bg-soft: #eef3fb;
  --panel: rgba(255, 255, 255, 0.92);
  --panel-2: #ffffff;
  --text: #172033;
  --muted: #5f6b85;
  --line: #dbe3f0;
  --line-strong: #c7d3e6;
  --accent: #2f6fed;
  --accent-2: #6d5efc;
  --accent-soft: #eef4ff;
  --code-bg: #f7f9fc;
  --code-border: #d9e3f2;
  --code-inline: #eef4ff;
  --shadow: 0 10px 30px rgba(24, 39, 75, 0.08);
  --shadow-soft: 0 4px 16px rgba(24, 39, 75, 0.06);
  --max: 1600px;
  --radius: 22px;
  --glossary-bg: #fffbf0;
  --faq-bg: #f8faff;
}
* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0;
  font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  color: var(--text);
  background:
    radial-gradient(1000px 420px at 0% 0%, rgba(47,111,237,.10), transparent 50%),
    radial-gradient(900px 360px at 100% 0%, rgba(109,94,252,.08), transparent 45%),
    linear-gradient(180deg, #f8faff 0%, #f4f7fc 100%);
  line-height: 1.78;
}
a { color: var(--accent); text-decoration: none; }
a:hover { text-decoration: underline; }
.shell { max-width: var(--max); margin: 0 auto; padding: 30px; }

.hero {
  position: relative;
  overflow: hidden;
  padding: 38px 40px;
  border: 1px solid rgba(219, 227, 240, .95);
  border-radius: 30px;
  background:
    linear-gradient(135deg, rgba(255,255,255,.98), rgba(248,251,255,.92)),
    linear-gradient(180deg, #fff, #f8fbff);
  box-shadow: var(--shadow);
}
.hero::after{
  content:"";
  position:absolute;
  inset:auto -120px -140px auto;
  width:320px;
  height:320px;
  background: radial-gradient(circle, rgba(47,111,237,.11), transparent 68%);
  pointer-events:none;
}
.hero h1 {
  margin: 0 0 12px;
  font-size: clamp(30px, 4vw, 46px);
  line-height: 1.12;
  letter-spacing: -0.02em;
}
.hero p {
  margin: 0;
  color: var(--muted);
  max-width: 960px;
  font-size: 16px;
}
.pillbar { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 18px; }
.pill {
  border: 1px solid #d8e4fb;
  background: #f4f8ff;
  color: #3159b8;
  padding: 8px 12px;
  border-radius: 999px;
  font-size: 13px;
  font-weight: 600;
}
.stats {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 14px;
  margin-top: 22px;
}
.stat-card {
  padding: 16px 18px;
  border-radius: 18px;
  background: rgba(255,255,255,.82);
  border: 1px solid var(--line);
  box-shadow: var(--shadow-soft);
}
.stat-label { color: var(--muted); font-size: 13px; margin-bottom: 4px; }
.stat-value { font-size: 15px; font-weight: 700; color: var(--text); }

.layout {
  display: grid;
  grid-template-columns: 260px minmax(0, 1fr) 360px;
  gap: 20px;
  margin-top: 26px;
  align-items: start;
}
.sidebar {
  position: sticky;
  top: 18px;
  padding: 20px;
  border-radius: var(--radius);
  background: rgba(255,255,255,.90);
  border: 1px solid var(--line);
  box-shadow: var(--shadow-soft);
  max-height: calc(100vh - 36px);
  overflow: auto;
  backdrop-filter: blur(8px);
}
.sidebar h2 {
  margin: 0 0 14px;
  font-size: 15px;
  letter-spacing: .01em;
}
.toc-item {
  display: block;
  padding: 8px 10px;
  border-radius: 12px;
  color: var(--muted);
  font-size: 13px;
  transition: background .18s ease, color .18s ease, transform .18s ease;
}
.toc-item:hover {
  background: #f3f7ff;
  color: var(--text);
  text-decoration: none;
  transform: translateX(1px);
}
.toc-item.active {
  background: #edf4ff;
  color: #194fb8;
  font-weight: 700;
}
.toc-item.l1 { font-weight: 600; color: var(--text); margin-top: 8px; }
.toc-item.l2 { padding-left: 14px; font-size: 12px; }

main.main {
  min-width: 0;
  padding: 34px 38px;
  border-radius: 26px;
  background: var(--panel-2);
  border: 1px solid var(--line);
  box-shadow: var(--shadow);
}
main.main h1:first-child { display: none; }
main.main h1, main.main h2, main.main h3, main.main h4 {
  line-height: 1.24;
  scroll-margin-top: 24px;
  letter-spacing: -0.015em;
}
main.main h1 { font-size: 32px; margin: 28px 0 14px; }
main.main h2 {
  font-size: 24px;
  margin: 38px 0 16px;
  padding-top: 10px;
  border-top: 1px solid #e8eef8;
}
main.main h3 { font-size: 19px; margin: 28px 0 12px; }
main.main h4 { font-size: 16px; margin: 18px 0 10px; }
main.main p, main.main li { color: #24304a; }
main.main strong { color: #15203a; }
main.main blockquote {
  margin: 18px 0;
  padding: 16px 18px;
  border-left: 4px solid var(--accent-2);
  background: #f7f4ff;
  color: #30224d;
  border-radius: 0 14px 14px 0;
}
main.main hr {
  border: none;
  height: 1px;
  background: #e7edf8;
  margin: 30px 0;
}
main.main ul, main.main ol { padding-left: 24px; }
main.main li + li { margin-top: 6px; }
main.main code {
  font-family: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  background: var(--code-inline);
  color: #284a96;
  border: 1px solid #dbe7ff;
  padding: .16em .44em;
  border-radius: 8px;
  font-size: .9em;
  word-break: break-word;
}

/* Code block with JetBrains Mono */
.code-block {
  position: relative;
  margin: 18px 0 24px;
  background: #1e1e2e;
  border: 1px solid #313244;
  border-radius: 16px;
  overflow: hidden;
  box-shadow: 0 8px 32px rgba(0,0,0,0.25);
}
.code-block::before {
  content:"";
  display:block;
  height: 44px;
  background: linear-gradient(180deg, #313244, #252636);
  border-bottom: 1px solid #414558;
}
.code-lang {
  position: absolute;
  top: 10px;
  left: 14px;
  font-size: 12px;
  color: #cdd6f4;
  background: #45475a;
  border: 1px solid #585b70;
  padding: 4px 10px;
  border-radius: 8px;
  font-weight: 600;
}
.copy-btn {
  position: absolute;
  top: 9px;
  right: 12px;
  border: 1px solid #585b70;
  background: #45475a;
  color: #cdd6f4;
  border-radius: 8px;
  padding: 6px 12px;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.15s ease;
}
.copy-btn:hover { background: #585b70; }
.copy-btn.copied {
  color: #a6e3a1;
  border-color: #a6e3a1;
  background: rgba(166,227,161,0.15);
}
.code-block pre {
  margin: 0;
  overflow: auto;
  padding: 18px 20px 20px;
  background: transparent;
}
.code-block code {
  font-family: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  background: transparent;
  border: none;
  color: #cdd6f4;
  padding: 0;
  border-radius: 0;
  display: block;
  font-size: 13px;
  line-height: 1.7;
  min-width: max-content;
  tab-size: 2;
}
.code-block pre::-webkit-scrollbar,
.sidebar::-webkit-scrollbar,
.source-panel::-webkit-scrollbar { height: 10px; width: 10px; }
.code-block pre::-webkit-scrollbar-thumb,
.sidebar::-webkit-scrollbar-thumb,
.source-panel::-webkit-scrollbar-thumb {
  background: #585b70;
  border-radius: 999px;
  border: 2px solid transparent;
  background-clip: padding-box;
}
.code-block pre::-webkit-scrollbar-track,
.sidebar::-webkit-scrollbar-track,
.source-panel::-webkit-scrollbar-track { background: transparent; }

/* Syntax highlighting for dark code blocks */
.code-block .kw { color: #f38ba8; } /* keywords */
.code-block .str { color: #a6e3a1; } /* strings */
.code-block .num { color: #fab387; } /* numbers */
.code-block .cmt { color: #6c7086; font-style: italic; } /* comments */
.code-block .fn { color: #89b4fa; } /* functions */
.code-block .cls { color: #f9e2af; } /* classes */
.code-block .var { color: #cdd6f4; } /* variables */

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
th, td {
  border-bottom: 1px solid #e6edf8;
  padding: 12px 14px;
  text-align: left;
  vertical-align: top;
}
tr:last-child td { border-bottom: none; }
th {
  background: #f6f9fe;
  color: #243659;
  font-weight: 700;
}
tbody tr:nth-child(even) { background: #fbfcff; }

.footer {
  color: var(--muted);
  font-size: 13px;
  margin: 24px 4px 0;
  text-align: center;
}
.top-link {
  position: fixed;
  right: 22px;
  bottom: 22px;
  border-radius: 999px;
  padding: 10px 14px;
  background: rgba(255,255,255,.94);
  border: 1px solid #d8e3f4;
  color: #23457e;
  box-shadow: var(--shadow-soft);
  z-index: 100;
}
.top-link:hover { text-decoration: none; background: #f7faff; }

/* ===== Source Code Panel ===== */
.source-panel {
  position: sticky;
  top: 18px;
  height: calc(100vh - 36px);
  display: flex;
  flex-direction: column;
  background: #1e1e2e;
  border: 1px solid #313244;
  border-radius: var(--radius);
  box-shadow: var(--shadow-soft);
  overflow: hidden;
}
.source-panel-header {
  padding: 14px 18px;
  background: linear-gradient(180deg, #313244, #252636);
  border-bottom: 1px solid #414558;
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.source-panel-header h3 {
  margin: 0;
  font-size: 13px;
  color: #cdd6f4;
}
.source-panel-header .file-select {
  padding: 6px 12px;
  border: 1px solid #585b70;
  border-radius: 8px;
  font-size: 12px;
  background: #45475a;
  color: #cdd6f4;
  cursor: pointer;
  outline: none;
  max-width: 180px;
}
.source-panel-header .file-select:focus {
  border-color: #89b4fa;
}
.source-panel-body {
  flex: 1;
  overflow: auto;
  background: #1e1e2e;
}
.source-code {
  padding: 14px 16px;
  font-family: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 11.5px;
  line-height: 1.65;
  color: #cdd6f4;
}
.source-code .line {
  display: flex;
}
.source-code .line-num {
  width: 36px;
  text-align: right;
  padding-right: 12px;
  color: #6c7086;
  user-select: none;
  flex-shrink: 0;
}
.source-code .line-content {
  flex: 1;
  white-space: pre;
}
.source-code .line.highlight {
  background: rgba(249,226,175,0.15);
}
.source-code .line.highlight .line-num {
  color: #f9e2af;
  font-weight: 600;
}
.source-panel-empty {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: #6c7086;
  text-align: center;
  padding: 40px;
}
.sync-hint {
  padding: 8px 12px;
  background: #313244;
  border-bottom: 1px solid #414558;
  font-size: 11px;
  color: #89b4fa;
  text-align: center;
}

/* ===== FAQ Accordion ===== */
.faq-section {
  margin: 40px 0;
  padding: 28px;
  background: linear-gradient(180deg, var(--faq-bg), #f0f5fa);
  border: 1px solid #e3eaf5;
  border-radius: 24px;
}
.faq-section h2 {
  margin-top: 0;
  border-top: none;
  padding-top: 0;
}
.faq-item {
  margin: 12px 0;
  border: 1px solid #e3eaf5;
  border-radius: 16px;
  background: #ffffff;
  overflow: hidden;
  transition: box-shadow 0.2s ease;
}
.faq-item:hover {
  box-shadow: 0 4px 12px rgba(47,111,237,0.08);
}
.faq-question {
  width: 100%;
  padding: 16px 20px;
  text-align: left;
  background: linear-gradient(180deg, #ffffff, #f8fafc);
  border: none;
  cursor: pointer;
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 14px;
  font-weight: 600;
  color: #1a2a4a;
  transition: background 0.2s ease;
}
.faq-question:hover {
  background: linear-gradient(180deg, #f8fafc, #f0f4f8);
}
.faq-question::after {
  content: "+";
  font-size: 18px;
  color: var(--accent);
  transition: transform 0.3s ease;
  font-weight: 400;
}
.faq-item.open .faq-question::after {
  transform: rotate(45deg);
}
.faq-answer {
  max-height: 0;
  overflow: hidden;
  transition: max-height 0.35s ease, padding 0.35s ease;
}
.faq-item.open .faq-answer {
  max-height: 4000px;
}
.faq-content {
  padding: 0 20px 20px;
  color: #3a4560;
}
.faq-content p {
  margin: 10px 0;
}
.faq-content .interview-tip {
  margin-top: 14px;
  padding: 12px 14px;
  background: linear-gradient(135deg, #fff9e6, #fff5d6);
  border-left: 3px solid #f0c040;
  border-radius: 0 10px 10px 0;
  font-size: 13px;
}
.faq-content .interview-tip strong {
  color: #8a6d1f;
}

/* ===== Glossary ===== */
.glossary-term {
  border-bottom: 2px dotted var(--accent);
  cursor: help;
  position: relative;
  color: #1e3a6f;
  font-weight: 500;
  transition: background 0.15s ease;
}
.glossary-term:hover {
  background: var(--accent-soft);
}
.glossary-drawer {
  position: fixed;
  top: 0;
  right: -420px;
  width: 400px;
  height: 100vh;
  background: var(--panel-2);
  border-left: 1px solid var(--line);
  box-shadow: -10px 0 40px rgba(0,0,0,0.12);
  z-index: 1000;
  transition: right 0.35s cubic-bezier(0.4, 0, 0.2, 1);
  display: flex;
  flex-direction: column;
}
.glossary-drawer.open { right: 0; }
.glossary-drawer-header {
  padding: 24px;
  border-bottom: 1px solid var(--line);
  background: linear-gradient(180deg, #fafcff, #f5f8fc);
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.glossary-drawer-header h3 {
  margin: 0;
  font-size: 18px;
  color: var(--text);
}
.glossary-close {
  width: 36px;
  height: 36px;
  border: 1px solid var(--line);
  background: #fff;
  border-radius: 10px;
  cursor: pointer;
  font-size: 20px;
  color: var(--muted);
  transition: all 0.2s ease;
}
.glossary-close:hover {
  background: #f5f8fe;
  color: var(--text);
}
.glossary-drawer-body {
  flex: 1;
  overflow-y: auto;
  padding: 20px 24px;
}
.glossary-search {
  width: 100%;
  padding: 12px 16px;
  border: 1px solid var(--line);
  border-radius: 12px;
  font-size: 14px;
  margin-bottom: 20px;
  outline: none;
}
.glossary-search:focus {
  border-color: var(--accent);
  box-shadow: 0 0 0 3px rgba(47,111,237,0.1);
}
.glossary-item {
  padding: 16px;
  margin-bottom: 12px;
  background: #f8fafc;
  border: 1px solid #e8edf4;
  border-radius: 14px;
  cursor: pointer;
  transition: all 0.2s ease;
}
.glossary-item:hover {
  background: #f0f4fa;
  border-color: var(--accent);
  transform: translateX(-2px);
}
.glossary-item-term {
  font-weight: 600;
  color: var(--text);
  font-size: 15px;
  margin-bottom: 6px;
}
.glossary-item-def {
  font-size: 13px;
  color: var(--muted);
  line-height: 1.6;
}
.glossary-toggle-btn {
  position: fixed;
  right: 22px;
  top: 50%;
  transform: translateY(-50%);
  width: 48px;
  height: 48px;
  border-radius: 50%;
  background: linear-gradient(135deg, var(--accent), var(--accent-2));
  color: white;
  border: none;
  cursor: pointer;
  box-shadow: 0 4px 16px rgba(47,111,237,0.35);
  z-index: 999;
  font-size: 20px;
  transition: all 0.3s ease;
}
.glossary-toggle-btn:hover {
  transform: translateY(-50%) scale(1.08);
  box-shadow: 0 6px 24px rgba(47,111,237,0.45);
}

/* ===== Selection Toolbar ===== */
.selection-toolbar {
  position: absolute;
  background: var(--panel-2);
  border: 1px solid var(--line);
  border-radius: 12px;
  box-shadow: 0 8px 32px rgba(0,0,0,0.15);
  padding: 6px;
  display: none;
  z-index: 1001;
  animation: toolbar-pop 0.2s ease;
}
@keyframes toolbar-pop {
  0% { opacity: 0; transform: translateY(8px) scale(0.95); }
  100% { opacity: 1; transform: translateY(0) scale(1); }
}
.toolbar-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 14px;
  border: none;
  background: transparent;
  color: var(--text);
  font-size: 13px;
  cursor: pointer;
  border-radius: 8px;
  transition: all 0.15s ease;
  white-space: nowrap;
}
.toolbar-btn:hover {
  background: var(--accent-soft);
  color: var(--accent);
}

/* ===== Print Styles ===== */
@media print {
  .sidebar, .source-panel, .glossary-toggle-btn, .selection-toolbar, .top-link, .glossary-drawer {
    display: none !important;
  }
  .layout { grid-template-columns: 1fr; }
  main.main { box-shadow: none; border: none; }
  body { background: white; font-size: 12pt; line-height: 1.6; }
  .hero { box-shadow: none; border: 1px solid #ddd; page-break-after: avoid; }
  .faq-item { page-break-inside: avoid; border: 1px solid #ddd; }
  .faq-answer { max-height: none !important; overflow: visible !important; }
  .code-block { page-break-inside: avoid; border: 1px solid #ddd; box-shadow: none; }
  .faq-question::after { display: none; }
  h1, h2, h3 { page-break-after: avoid; }
  a { color: #000; text-decoration: none; }
}

@media (max-width: 1300px) {
  .layout { grid-template-columns: 240px minmax(0, 1fr); }
  .source-panel { display: none; }
  .glossary-drawer { width: 100%; right: -110%; }
  .glossary-drawer.open { right: 0; }
}
@media (max-width: 900px) {
  .stats { grid-template-columns: repeat(2, 1fr); }
  .layout { grid-template-columns: 1fr; }
  .sidebar { position: relative; top: 0; max-height: none; }
}
@media (max-width: 600px) {
  .shell { padding: 16px; }
  .hero, main.main, .sidebar { padding: 20px; }
  .stats { grid-template-columns: 1fr; }
  main.main { padding: 22px 20px; }
  .hero { padding: 24px 22px; }
}
  </style>
</head>
''')

    OUTPUT_PATH.write_text(''.join(html_parts), encoding='utf-8')

    print("Part 1 (head) done")

    # Continue with body...
    with OUTPUT_PATH.open('a', encoding='utf-8') as f:
        f.write('''<body>
  <div class="shell" id="top">
    <section class="hero">
      <h1>Miniclaw 源码逐段批注整合报告（面试增强版）</h1>
      <p>本报告在 Light 版基础上新增：高频面试问题专区、术语解释系统（Glossary）、源码实时对照面板、选中文本工具条等功能。专为源码学习 + Agent 面试准备 + 技术术语辅助理解而设计。</p>
      <div class="pillbar">
        <span class="pill">面试 FAQ</span>
        <span class="pill">术语 Glossary</span>
        <span class="pill">源码对照</span>
        <span class="pill">选词工具</span>
        <span class="pill">打印友好</span>
      </div>
      <div class="stats">
        <div class="stat-card"><div class="stat-label">核心文件</div><div class="stat-value">5 个 Python 模块</div></div>
        <div class="stat-card"><div class="stat-label">面试问题</div><div class="stat-value">14 道高频题</div></div>
        <div class="stat-card"><div class="stat-label">术语词条</div><div class="stat-value">26 个概念</div></div>
        <div class="stat-card"><div class="stat-label">源码行数</div><div class="stat-value">~1300 行</div></div>
      </div>
    </section>

    <section class="layout">
      <nav class="sidebar">
        <h2>目录导航</h2>
        <a class="toc-item l1" href="#overview">项目概览</a>
        <a class="toc-item l1" href="#faq">面试高频问题</a>
        <a class="toc-item l2" href="#faq-context">上下文处理</a>
        <a class="toc-item l2" href="#faq-session">Session vs Memory</a>
        <a class="toc-item l2" href="#faq-arch">架构设计</a>
        <a class="toc-item l2" href="#faq-opt">优化与成本</a>
        <a class="toc-item l1" href="#main-content">源码精读</a>
        <a class="toc-item l2" href="#3-loop">loop.py</a>
        <a class="toc-item l2" href="#4-context">context.py</a>
        <a class="toc-item l2" href="#5-memory">memory.py</a>
        <a class="toc-item l2" href="#6-session">session/manager.py</a>
        <a class="toc-item l2" href="#7-skills">skills.py</a>
        <a class="toc-item l1" href="#glossary">术语表</a>
        <a class="toc-item l1" href="#use-guide">使用指南</a>
      </nav>

      <main class="main">
''')

    print("Part 2 (body start) done")

    # Part 3: FAQ Section
    faq_section = generate_faq_section()
    with OUTPUT_PATH.open('a', encoding='utf-8') as f:
        f.write(faq_section)
    print("Part 3 (FAQ) done")

    # Part 4: Original main content
    with OUTPUT_PATH.open('a', encoding='utf-8') as f:
        f.write(f'<div id="main-content">\n{main_content}\n</div>')
    print("Part 4 (main content) done")

    # Part 5: Close main, add source panel, glossary drawer, scripts
    with OUTPUT_PATH.open('a', encoding='utf-8') as f:
        f.write(generate_end_section(source_data))
    print("Part 5 (end section) done")

    print("\n✅ Enhanced HTML report generated successfully!")
    print(f"Output: {OUTPUT_PATH}")

def generate_faq_section():
    """Generate FAQ section with interview questions."""
    return '''
<!-- ===== FAQ Section ===== -->
<section class="faq-section" id="faq">
  <h2>高频面试问题专区（结合 Miniclaw 项目回答）</h2>
  <p style="color: var(--muted); margin-bottom: 20px;">以下问题基于 Miniclaw 源码设计，面向 Agent 应用开发岗位面试准备。</p>

  <!-- Q1 -->
  <div class="faq-item">
    <button class="faq-question">1. 这个项目是如何处理上下文的？</button>
    <div class="faq-answer">
      <div class="faq-content">
        <p><strong>结合 Miniclaw 的回答：</strong></p>
        <p>Miniclaw 的上下文处理是分层设计的，核心在 <code>ContextBuilder</code> 类（<code>context.py</code>）。它按以下顺序组装 prompt：</p>
        <ol>
          <li><strong>Identity</strong>：基础身份定义，包含运行时环境、平台策略（Windows/POSIX 区别）</li>
          <li><strong>Bootstrap Files</strong>：AGENTS.md、SOUL.md、USER.md、TOOLS.md 等工作空间配置文件</li>
          <li><strong>Memory</strong>：从 MEMORY.md 读取的长期记忆</li>
          <li><strong>Skills</strong>：标记为 always=true 的技能 + 所有可用技能的摘要列表</li>
          <li><strong>Runtime Context</strong>：当前时间、channel、chat_id 等元数据（标记为不可信）</li>
          <li><strong>History</strong>：从 Session 获取的最近消息（默认最多 500 条，但受 token 限制）</li>
        </ol>
        <p>关键设计：<code>build_messages()</code> 方法会先计算 system prompt + history 的 token 数，如果超过阈值（默认 80% 的上下文窗口），会触发截断或 memory consolidation。</p>
        <div class="interview-tip">
          <strong>面试表达建议：</strong>"Miniclaw 采用了分层上下文构建策略，将系统提示、持久化记忆、运行时元数据和会话历史解耦。这种设计允许灵活控制 token 使用，并为后续的 memory consolidation 提供了清晰的边界。"
        </div>
      </div>
    </div>
  </div>

  <!-- Q2 -->
  <div class="faq-item">
    <button class="faq-question">2. 上下文过长怎么办？</button>
    <div class="faq-answer">
      <div class="faq-content">
        <p><strong>结合 Miniclaw 的回答：</strong></p>
        <p>Miniclaw 采用三层策略处理超长上下文：</p>
        <ol>
          <li><strong>Truncation（截断）</strong>：<code>build_messages()</code> 中计算 token 数，如果超过 threshold，会从历史消息中删除旧消息，保留最近的用户消息起始点。</li>
          <li><strong>Selective Retrieval（选择性检索）</strong>：通过 session 的 <code>last_consolidated</code> 标记，只将未合并的消息传给 LLM。</li>
          <li><strong>Memory Consolidation（记忆合并）</strong>：当消息积累到一定量，<code>MemoryConsolidator</code> 会触发一次特殊的 LLM 调用，将历史压缩成 summary 写入 MEMORY.md。</li>
        </ol>
        <div class="interview-tip">
          <strong>面试表达建议：</strong>"Miniclaw 采用'渐进式截断 + 主动合并'的策略。先通过 token 预算控制即时截断，再通过 consolidation 将旧对话转化为长期记忆。这样既保证了上下文窗口不被撑爆，又保留了重要信息。"
        </div>
      </div>
    </div>
  </div>

  <!-- Q3 -->
  <div class="faq-item">
    <button class="faq-question">3. Session 和 Memory 的区别是什么？</button>
    <div class="faq-answer">
      <div class="faq-content">
        <p><strong>结合 Miniclaw 的回答：</strong></p>
        <table>
          <tr><th>维度</th><th>Session</th><th>Memory</th></tr>
          <tr><td>存储位置</td><td>sessions/{key}.jsonl</td><td>memory/MEMORY.md + HISTORY.md</td></tr>
          <tr><td>数据格式</td><td>JSONL（结构化，包含 tool_calls）</td><td>Markdown（自然语言）</td></tr>
          <tr><td>用途</td><td>当前对话的完整轨迹</td><td>跨会话的长期知识</td></tr>
          <tr><td>更新频率</td><td>每条消息追加</td><td>触发 consolidation 时批量更新</td></tr>
          <tr><td>查询方式</td><td>按时间切片</td><td>全文检索（grep）</td></tr>
        </table>
        <p>关键理解：Session 是"短期工作记忆"，Memory 是"长期存储"。<code>MemoryConsolidator</code> 负责把前者转化为后者。</p>
        <div class="interview-tip">
          <strong>面试表达建议：</strong>"Session 是短期、结构化、全量的对话历史，用于当前 LLM 调用；Memory 是长期、摘要化、跨会话的知识存储。两者的分离让系统既能处理即时交互，又能积累长期经验。"
        </div>
      </div>
    </div>
  </div>

  <!-- Q4 -->
  <div class="faq-item">
    <button class="faq-question">4. 为什么要做 memory consolidate？</button>
    <div class="faq-answer">
      <div class="faq-content">
        <p><strong>结合 Miniclaw 的回答：</strong></p>
        <p>Memory consolidation 解决三个核心问题：</p>
        <ol>
          <li><strong>Token 成本控制</strong>：长对话的完整历史会迅速耗尽上下文窗口，导致无法处理新消息。</li>
          <li><strong>信息密度提升</strong>：原始对话包含大量冗余（如反复确认、错误尝试），consolidation 提取关键事实。</li>
          <li><strong>跨会话持久化</strong>：Session 数据仅在会话内有效，Memory 写入文件后可在新会话中恢复。</li>
        </ol>
        <p>Miniclaw 的实现：使用强制性的 <code>save_memory</code> tool call，让 LLM 主动决定如何总结历史并更新 MEMORY.md。这比简单的文本截断更智能，因为 LLM 可以识别哪些信息值得保留。</p>
        <div class="interview-tip">
          <strong>面试表达建议：</strong>"Consolidation 是一种压缩策略，用 LLM 的智能判断替代机械截断。它类似于人类的长时记忆形成——不是记住每一句对话，而是提取关键事实和决策。"
        </div>
      </div>
    </div>
  </div>

  <!-- Q5 -->
  <div class="faq-item">
    <button class="faq-question">5. ContextBuilder 的作用是什么？</button>
    <div class="faq-answer">
      <div class="faq-content">
        <p><strong>结合 Miniclaw 的回答：</strong></p>
        <p><code>ContextBuilder</code> 是 prompt 工程的"中央厨房"，职责包括：</p>
        <ul>
          <li><strong>System Prompt 组装</strong>：整合身份、策略、bootstrap 文件、技能、记忆</li>
          <li><strong>Messages 构建</strong>：将用户输入、历史消息、多媒体内容组装成 API 格式</li>
          <li><strong>Token 预算管理</strong>：计算总 token 数，必要时截断历史</li>
          <li><strong>平台适配</strong>：根据 Windows/POSIX 注入不同的工具使用策略</li>
        </ul>
        <p>核心方法：<code>build_system_prompt()</code> 和 <code>build_messages()</code>，分别对应单次 LLM 调用的两个关键输入。</p>
        <div class="interview-tip">
          <strong>面试表达建议：</strong>"ContextBuilder 是 Miniclaw 的 prompt 工厂，负责将分散的静态配置（identity、skills）和动态数据（history、memory）组装成 LLM 可消费的格式。它的设计遵循单一职责原则，让 AgentLoop 专注于调用逻辑。"
        </div>
      </div>
    </div>
  </div>

  <!-- Q6 -->
  <div class="faq-item">
    <button class="faq-question">6. Tool calling 和普通聊天有什么区别？</button>
    <div class="faq-answer">
      <div class="faq-content">
        <p><strong>结合 Miniclaw 的回答：</strong></p>
        <p>Miniclaw 中，tool calling 是一个循环过程：</p>
        <ol>
          <li>LLM 返回包含 <code>tool_calls</code> 的响应</li>
          <li>AgentLoop 解析调用请求，执行对应工具</li>
          <li>工具结果被包装成 <code>tool</code> 角色的消息</li>
          <li>将 tool 结果追加到历史，再次调用 LLM</li>
          <li>重复直到 LLM 返回普通文本响应</li>
        </ol>
        <p>与普通聊天的区别：普通聊天一次请求-响应即结束；tool calling 可能经历多轮交互，且工具执行结果会反馈给 LLM，形成"思考-行动-观察"的循环。</p>
        <div class="interview-tip">
          <strong>面试表达建议：</strong>"Tool calling 引入了'执行-反馈'闭环。LLM 不再只是生成文本，而是通过结构化输出（tool_calls）触发外部动作，并根据执行结果调整后续生成。这是 ReAct 范式的核心实现。"
        </div>
      </div>
    </div>
  </div>

  <!-- Q7 -->
  <div class="faq-item">
    <button class="faq-question">7. Provider abstraction 为什么重要？</button>
    <div class="faq-answer">
      <div class="faq-content">
        <p><strong>结合 Miniclaw 的回答：</strong></p>
        <p>Miniclaw 的 <code>LLMProvider</code> 抽象层解决了以下问题：</p>
        <ul>
          <li><strong>多供应商兼容</strong>：OpenAI、Anthropic、Azure 等 API 格式不同</li>
          <li><strong>Feature 检测</strong>：<code>supports_tool_choice()</code> 等方法检测 provider 能力</li>
          <li><strong>错误处理统一</strong>：不同 provider 的错误格式被封装成统一异常</li>
          <li><strong>未来扩展</strong>：新增 provider 只需实现接口，不影响 AgentLoop</li>
        </ul>
        <p>源码体现：<code>miniclaw/providers/base.py</code> 定义接口，<code>openai_provider.py</code>、<code>anthropic_provider.py</code> 分别实现。</p>
        <div class="interview-tip">
          <strong>面试表达建议：</strong>"Provider abstraction 是应对 LLM 生态碎片化的关键。它让业务逻辑与具体供应商解耦，支持功能检测（如 tool_choice 支持），并为多模型路由、A/B 测试等高级功能提供基础。"
        </div>
      </div>
    </div>
  </div>

  <!-- Q8 -->
  <div class="faq-item">
    <button class="faq-question">8. MCP 在 Miniclaw 里扮演什么角色？</button>
    <div class="faq-answer">
      <div class="faq-content">
        <p><strong>结合 Miniclaw 的回答：</strong></p>
        <p>MCP（Model Context Protocol）是 Miniclaw 的外部工具扩展机制：</p>
        <ul>
          <li><strong>标准化接口</strong>：MCP server 提供统一的 tool schema，Miniclaw 可以动态发现并调用</li>
          <li><strong>安全隔离</strong>：MCP 工具在独立进程中运行，通过 stdio/SSE 通信</li>
          <li><strong>生态扩展</strong>：无需修改 Miniclaw 代码，连接外部 MCP server 即可获得新能力</li>
        </ul>
        <p>源码位置：<code>AgentLoop._mcp_servers</code> 存储配置，<code>_connect_mcp_servers()</code> 建立连接。</p>
        <div class="interview-tip">
          <strong>面试表达建议：</strong>"MCP 是 Miniclaw 的'插件系统'，实现了外部工具的标准化接入。它遵循 Unix 哲学——每个 MCP server 做一件事，通过协议与主程序通信。这种设计让 agent 能力可以无代码扩展。"
        </div>
      </div>
    </div>
  </div>

  <!-- Q9 -->
  <div class="faq-item">
    <button class="faq-question">9. 为什么 channel adapter 要和核心 Agent 解耦？</button>
    <div class="faq-answer">
      <div class="faq-content">
        <p><strong>结合 Miniclaw 的回答：</strong></p>
        <p>解耦体现在架构分层上：</p>
        <ul>
          <li><strong>bus 层</strong>：提供统一的消息队列抽象（<code>MessageBus</code>）</li>
          <li><strong>channels 层</strong>：实现具体 channel 的适配（Discord、Slack、CLI 等）</li>
          <li><strong>agent 层</strong>：通过 bus 消费消息，无需关心来源</li>
        </ul>
        <p>好处：新增 channel 只需添加 adapter，AgentLoop 完全无感知；核心逻辑不依赖具体通信协议；支持同一 agent 同时服务多个 channel。</p>
        <div class="interview-tip">
          <strong>面试表达建议：</strong>"这种解耦遵循了端口-适配器架构（Hexagonal Architecture）。Agent 核心定义了它需要的接口（port），channel adapter 是具体实现（adapter）。这让系统可以灵活对接任何消息平台。"
        </div>
      </div>
    </div>
  </div>

  <!-- Q10 -->
  <div class="faq-item">
    <button class="faq-question">10. Progress streaming 的意义是什么？</button>
    <div class="faq-answer">
      <div class="faq-content">
        <p><strong>结合 Miniclaw 的回答：</strong></p>
        <p>Progress streaming 指在 tool 执行过程中向用户发送进度通知：</p>
        <ul>
          <li><strong>用户体验</strong>：长时间运行的任务（如搜索、编译）不会让用户觉得卡死</li>
          <li><strong>透明度</strong>：用户可以看到 agent 正在做什么，建立信任</li>
          <li><strong>可中断</strong>：流式输出允许用户中途取消</li>
        </ul>
        <p>Miniclaw 中，<code>MessageBus</code> 支持发送 <code>OutboundMessage</code> 类型的 progress 更新。</p>
        <div class="interview-tip">
          <strong>面试表达建议：</strong>"Streaming 是 agent UX 的关键设计。LLM 推理和工具执行都可能耗时，实时反馈让用户感知系统状态。从技术角度，这需要异步架构和消息队列的支持。"
        </div>
      </div>
    </div>
  </div>

  <!-- Q11 -->
  <div class="faq-item">
    <button class="faq-question">11. Heartbeat / cron / scheduler 的作用是什么？</button>
    <div class="faq-answer">
      <div class="faq-content">
        <p><strong>结合 Miniclaw 的回答：</strong></p>
        <table>
          <tr><th>组件</th><th>作用</th><th>触发方式</th></tr>
          <tr><td>Heartbeat</td><td>定期唤醒 agent，检查待办事项</td><td>定时触发（如每 5 分钟）</td></tr>
          <tr><td>Cron</td><td>按时间计划执行任务</td><td>cron 表达式</td></tr>
          <tr><td>Scheduler</td><td>调度任务执行时机</td><td>事件或时间触发</td></tr>
        </table>
        <p>这些组件将 agent 从"被动响应用户"转变为"主动执行任务"，支持定时报告、定期同步等场景。</p>
        <div class="interview-tip">
          <strong>面试表达建议：</strong>"这三个组件让 agent 从'问答机器人'进化为'长期运行的数字员工'。Heartbeat 是脉搏，Cron 是日程表，Scheduler 是任务管家。它们共同支撑了 agent 的自主性。"
        </div>
      </div>
    </div>
  </div>

  <!-- Q12 -->
  <div class="faq-item">
    <button class="faq-question">12. 长对话系统如何控制 token 成本？</button>
    <div class="faq-answer">
      <div class="faq-content">
        <p><strong>结合 Miniclaw 的回答：</strong></p>
        <p>Miniclaw 采用多层 token 控制策略：</p>
        <ol>
          <li><strong>预算上限</strong>：<code>context_window_tokens</code> 参数设定硬上限（默认 65K）</li>
          <li><code>TOOL_RESULT_MAX_CHARS = 16_000</code> 限制单条工具结果长度</li>
          <li><strong>动态截断</strong>：<code>build_messages()</code> 计算 token 数，超限时删除旧消息</li>
          <li><strong>Consolidation 阈值</strong>：消息数或 token 数达到阈值触发 memory merge</li>
          <li><strong>Selective context</strong>：只加载与当前话题相关的 memory（通过 grep 过滤 HISTORY.md）</li>
        </ol>
        <div class="interview-tip">
          <strong>面试表达建议：</strong>"Token 控制是 agent 系统的核心工程问题。Miniclaw 采用'预防（预算设定）+ 应急（动态截断）+ 长期（consolidation）'的三层策略，确保系统在任何对话长度下都能稳定运行。"
        </div>
      </div>
    </div>
  </div>

  <!-- Q13 -->
  <div class="faq-item">
    <button class="faq-question">13. 如何避免上下文污染、prompt 污染、tool result 污染？</button>
    <div class="faq-answer">
      <div class="faq-content">
        <p><strong>结合 Miniclaw 的回答：</strong></p>
        <ul>
          <li><strong>上下文污染</strong>：<code>Session.get_history()</code> 丢弃合并过的消息，避免旧对话干扰新话题</li>
          <li><strong>Prompt 污染</strong>：Runtime Context 明确标记 <code>[Runtime Context — metadata only, not instructions]</code>，防止用户消息被当作指令</li>
          <li><strong>Tool result 污染</strong>：<code>_TOOL_RESULT_MAX_CHARS</code> 截断过长结果，避免单条工具输出占用过多上下文</li>
          <li><strong>Skill 隔离</strong>：技能按需加载，默认不注入全部 skill 内容，减少无关信息</li>
        </ul>
        <div class="interview-tip">
          <strong>面试表达建议：</strong>"污染控制需要从数据流角度设计：输入层（标记不可信元数据）、处理层（截断/过滤）、存储层（分离 session 和 memory）。Miniclaw 在每一层都有对应的防御机制。"
        </div>
      </div>
    </div>
  </div>

  <!-- Q14 -->
  <div class="faq-item">
    <button class="faq-question">14. 如果让你继续优化这个项目，你会怎么做？</button>
    <div class="faq-answer">
      <div class="faq-content">
        <p><strong>结合 Miniclaw 的回答（开放性）：</strong></p>
        <p>可以从以下方向思考：</p>
        <ul>
          <li><strong>记忆增强</strong>：引入向量检索，让 memory 支持语义搜索而不仅是 grep；分层记忆（工作记忆、短期记忆、长期记忆）</li>
          <li><strong>并发优化</strong>：当前 AgentLoop 对同一会话使用锁，可以考虑细粒度锁或无锁队列</li>
          <li><strong>可观测性</strong>：添加 trace、metrics、结构化日志，支持 LLM 调用链路追踪</li>
          <li><strong>Multi-agent</strong>：Subagent 目前是简单实现，可以引入 agent 间通信协议</li>
          <li><strong>Sandbox 安全</strong>：工具执行增加更多安全策略（如网络隔离、文件访问白名单）</li>
          <li><strong>成本优化</strong>：引入 prompt caching、模型路由（简单任务用便宜模型）</li>
        </ul>
        <div class="interview-tip">
          <strong>面试表达建议：</strong>"我会从业务价值和技术债务两个维度评估。高优先级的可能包括：可观测性（生产环境必需）、向量记忆（显著提升用户体验）、成本优化（商业落地关键）。同时保持架构简洁，避免过度设计。"
        </div>
      </div>
    </div>
  </div>
</section>
'''

def generate_end_section(source_data):
    """Generate the end section with source panel, glossary, and scripts."""

    # Source code panel HTML
    source_panel_html = '''
      </main>

      <!-- Right: Source Code Panel -->
      <aside class="source-panel" id="sourcePanel">
        <div class="source-panel-header">
          <h3>源码对照</h3>
          <select class="file-select" id="fileSelect" onchange="switchSourceFile()">
            <option value="">选择文件...</option>
            <option value="loop.py">miniclaw/agent/loop.py</option>
            <option value="context.py">miniclaw/agent/context.py</option>
            <option value="memory.py">miniclaw/agent/memory.py</option>
            <option value="manager.py">miniclaw/session/manager.py</option>
            <option value="skills.py">miniclaw/agent/skills.py</option>
          </select>
        </div>
        <div class="sync-hint" id="syncHint">💡 点击源码章节可同步显示对应代码</div>
        <div class="source-panel-body" id="sourcePanelBody">
          <div class="source-panel-empty">
            <p>👈 在左侧选择文件</p>
            <p>阅读源码精读章节时</p>
            <p>相关代码将自动显示</p>
          </div>
        </div>
      </aside>
    </section>

    <footer class="footer">
      <p>基于 MMJTT/Miniclaw 项目生成 | 面试增强版 | 本地离线可用</p>
    </footer>

    <a href="#top" class="top-link">↑ 回到顶部</a>
'''

    # Glossary drawer HTML
    glossary_html = '''
    <!-- Glossary Toggle Button -->
    <button class="glossary-toggle-btn" onclick="toggleGlossary()" title="术语表">📚</button>

    <!-- Glossary Drawer -->
    <div class="glossary-drawer" id="glossaryDrawer">
      <div class="glossary-drawer-header">
        <h3>📚 术语表</h3>
        <button class="glossary-close" onclick="toggleGlossary()">×</button>
      </div>
      <div class="glossary-drawer-body">
        <input type="text" class="glossary-search" id="glossarySearch" placeholder="搜索术语..." oninput="searchGlossary()">
        <div id="glossaryList">
          <!-- Glossary items will be populated by JS -->
        </div>
      </div>
    </div>
'''

    # Selection toolbar HTML
    toolbar_html = '''
    <!-- Selection Toolbar -->
    <div class="selection-toolbar" id="selectionToolbar">
      <button class="toolbar-btn" onclick="explainSelection()">💡 解释</button>
      <span class="toolbar-divider"></span>
      <button class="toolbar-btn" onclick="searchInGlossary()">📖 查术语</button>
      <span class="toolbar-divider"></span>
      <button class="toolbar-btn" onclick="webSearch()">🔍 搜索</button>
    </div>
'''

    # JavaScript
    js_code = '''
    <script>
// ===== Glossary Data =====
const glossary = {
  "Agent loop": "Agent 的核心执行循环：接收输入 → 构建上下文 → 调用 LLM → 执行工具 → 返回结果。重复直到获得最终响应。",
  "Context window": "LLM 能处理的最大 token 数量。超过此限制，早期的消息会被截断或压缩。Miniclaw 默认使用 65K。",
  "Token budgeting": "对 LLM 调用的 token 使用进行预算控制，包括输入、输出和预留空间，防止上下文溢出。",
  "Session": "单次对话的完整历史记录，包含用户和助手的所有消息。以 JSONL 格式存储在 sessions/ 目录。",
  "Memory": "跨会话的持久化知识，存储在 memory/MEMORY.md 中，在每次对话开始时加载到上下文。",
  "Consolidation": "将长对话历史压缩成摘要的过程，解决上下文窗口限制问题，同时保留关键信息。",
  "Tool calling": "LLM 生成结构化输出（工具调用）而非纯文本，Agent 执行对应工具并将结果反馈给 LLM。",
  "Tool registry": "管理可用工具的注册表，负责工具定义（schema）的收集和提供给 LLM。",
  "Provider abstraction": "对不同 LLM 供应商（OpenAI、Anthropic 等）的接口抽象，提供统一的调用方式。",
  "Channel adapter": "将不同消息平台（Discord、Slack、CLI 等）适配到统一的消息总线接口。",
  "MCP": "Model Context Protocol，标准化的外部工具接入协议，允许 Agent 动态发现和使用外部工具。",
  "Subagent": "在后台运行的子 Agent，用于执行耗时任务而不阻塞主对话流程。",
  "Heartbeat": "定时触发机制，让 Agent 定期"醒来"检查待办事项或执行计划任务。",
  "Cron": "基于时间的任务调度，按 cron 表达式定义的时间规则触发任务执行。",
  "Prompt injection": "攻击者试图通过输入让 LLM 忽略系统提示或执行恶意指令的安全威胁。",
  "Context pollution": "无关信息混入上下文，导致 LLM 注意力分散或产生错误理解。",
  "Selective retrieval": "只检索与当前话题相关的历史消息，而非加载完整对话历史。",
  "Summarization": "将长文本压缩成短摘要的过程，可以是提取式或生成式。",
  "Runtime context": "当前运行时的元数据（时间、channel 等），标记为不可信，防止被当作指令。",
  "Streaming": "实时传输 LLM 输出或进度更新，而非等待完整响应后再显示。",
  "Dispatch": "将消息路由到正确的处理组件，如根据 session_key 分发到对应会话。",
  "Multimodal": "支持多种输入/输出模态（文本、图像、音频等）的处理能力。",
  "Skill loader": "动态加载技能的机制，支持从工作目录或内置目录加载 SKILL.md 文件。",
  "Persistent memory": "持久化到磁盘的记忆，在程序重启后仍然保留。",
  "Sandboxing": "在受限环境中执行工具，隔离潜在的安全风险。",
  "Observation": "Agent 循环中，LLM 观察工具执行结果的步骤。",
  "Action space": "Agent 可以执行的所有动作的集合，通常对应可用工具列表。"
};

// ===== FAQ Accordion =====
document.querySelectorAll('.faq-question').forEach(btn => {
  btn.addEventListener('click', () => {
    const item = btn.parentElement;
    item.classList.toggle('open');
  });
});

// ===== Glossary Drawer =====
function toggleGlossary() {
  document.getElementById('glossaryDrawer').classList.toggle('open');
}

function populateGlossary() {
  const list = document.getElementById('glossaryList');
  list.innerHTML = '';
  for (const [term, def] of Object.entries(glossary)) {
    const item = document.createElement('div');
    item.className = 'glossary-item';
    item.innerHTML = `<div class="glossary-item-term">${term}</div><div class="glossary-item-def">${def}</div>`;
    item.onclick = () => showTermDetail(term, def);
    list.appendChild(item);
  }
}

function searchGlossary() {
  const query = document.getElementById('glossarySearch').value.toLowerCase();
  const items = document.querySelectorAll('.glossary-item');
  items.forEach(item => {
    const term = item.querySelector('.glossary-item-term').textContent.toLowerCase();
    const def = item.querySelector('.glossary-item-def').textContent.toLowerCase();
    item.style.display = (term.includes(query) || def.includes(query)) ? 'block' : 'none';
  });
}

function showTermDetail(term, def) {
  const list = document.getElementById('glossaryList');
  list.innerHTML = `
    <div class="glossary-term-detail">
      <h4>${term}</h4>
      <p>${def}</p>
    </div>
    <button class="toolbar-btn" style="margin-top: 16px; width: 100%;" onclick="populateGlossary()">← 返回术语列表</button>
  `;
}

// ===== Source Code Panel =====
const sourceFiles = ''' + str({k: v.replace("'", "\\'") for k, v in source_data.items()}) + ''';

function switchSourceFile() {
  const select = document.getElementById('fileSelect');
  const filename = select.value;
  const body = document.getElementById('sourcePanelBody');

  if (!filename) {
    body.innerHTML = `
      <div class="source-panel-empty">
        <p>👈 在左侧选择文件</p>
        <p>阅读源码精读章节时</p>
        <p>相关代码将自动显示</p>
      </div>`;
    return;
  }

  const code = sourceFiles[filename] || '<p>代码加载失败</p>';
  body.innerHTML = `<div class="source-code">${code}</div>`;
}

function highlightLine(filename, lineNum) {
  // Remove previous highlights
  document.querySelectorAll('.source-code .line.highlight').forEach(el => {
    el.classList.remove('highlight');
  });

  // Add highlight to target line
  const target = document.getElementById(`${filename}-L${lineNum}`);
  if (target) {
    target.classList.add('highlight');
    target.scrollIntoView({ behavior: 'smooth', block: 'center' });
  }
}

// ===== Selection Toolbar =====
let currentSelection = '';

function showToolbar(x, y) {
  const toolbar = document.getElementById('selectionToolbar');
  toolbar.style.display = 'block';
  toolbar.style.left = x + 'px';
  toolbar.style.top = (y - 50) + 'px';
}

function hideToolbar() {
  document.getElementById('selectionToolbar').style.display = 'none';
}

document.addEventListener('selectionchange', () => {
  const selection = window.getSelection();
  currentSelection = selection.toString().trim();

  if (currentSelection && currentSelection.length < 50) {
    const range = selection.getRangeAt(0);
    const rect = range.getBoundingClientRect();
    showToolbar(rect.left + rect.width / 2, rect.top + window.scrollY);
  } else {
    hideToolbar();
  }
});

document.addEventListener('click', (e) => {
  if (!e.target.closest('.selection-toolbar')) {
    setTimeout(() => {
      const selection = window.getSelection();
      if (selection.isCollapsed) {
        hideToolbar();
      }
    }, 100);
  }
});

function explainSelection() {
  if (!currentSelection) return;

  // Check glossary first
  if (glossary[currentSelection]) {
    alert(`「${currentSelection}」的解释：\\n\\n${glossary[currentSelection]}`);
  } else {
    // Try case-insensitive match
    const key = Object.keys(glossary).find(k => k.toLowerCase() === currentSelection.toLowerCase());
    if (key) {
      alert(`「${key}」的解释：\\n\\n${glossary[key]}`);
    } else {
      alert(`「${currentSelection}」的解释：\\n\\n这是一个技术术语，建议通过搜索或查阅文档了解更多信息。`);
    }
  }
  hideToolbar();
}

function searchInGlossary() {
  if (!currentSelection) return;
  toggleGlossary();
  document.getElementById('glossarySearch').value = currentSelection;
  searchGlossary();
  hideToolbar();
}

function webSearch() {
  if (!currentSelection) return;
  window.open(`https://www.google.com/search?q=${encodeURIComponent(currentSelection)}`, '_blank');
  hideToolbar();
}

// ===== TOC Active State =====
function updateActiveTOC() {
  const headings = document.querySelectorAll('main h2[id], main h3[id]');
  const tocItems = document.querySelectorAll('.toc-item');

  let current = '';
  headings.forEach(h => {
    const rect = h.getBoundingClientRect();
    if (rect.top < 200) {
      current = h.id;
    }
  });

  tocItems.forEach(item => {
    item.classList.remove('active');
    if (item.getAttribute('href') === '#' + current) {
      item.classList.add('active');
    }
  });
}

window.addEventListener('scroll', updateActiveTOC);

// ===== Initialize =====
document.addEventListener('DOMContentLoaded', () => {
  populateGlossary();
  updateActiveTOC();
});

// ===== Copy Code =====
document.querySelectorAll('.copy-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    const code = btn.nextElementSibling.textContent;
    navigator.clipboard.writeText(code).then(() => {
      btn.textContent = '已复制';
      btn.classList.add('copied');
      setTimeout(() => {
        btn.textContent = '复制';
        btn.classList.remove('copied');
      }, 2000);
    });
  });
});
    </script>
  </body>
</html>
'''

    return source_panel_html + glossary_html + toolbar_html + js_code

if __name__ == '__main__':
    main()
