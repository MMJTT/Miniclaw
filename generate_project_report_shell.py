from __future__ import annotations

import argparse
import html
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent


STYLE = """
@font-face {
  font-family: "JetBrains Mono";
  src:
    local("JetBrains Mono"),
    local("JetBrainsMono-Regular"),
    local("JetBrains Mono Regular"),
    url("__ASSET_PREFIX__/JetBrainsMono-Regular.woff2") format("woff2");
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
    url("__ASSET_PREFIX__/JetBrainsMono-SemiBold.woff2") format("woff2");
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
    url("__ASSET_PREFIX__/MapleMonoNormalNL-Regular.ttf.woff2") format("woff2");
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
    url("__ASSET_PREFIX__/MapleMonoNormalNL-Medium.ttf.woff2") format("woff2");
  font-style: normal;
  font-weight: 500 600;
  font-display: swap;
}

:root {
  --bg: #f6f8fa;
  --panel: rgba(255, 255, 255, 0.98);
  --panel-2: #ffffff;
  --panel-3: #f6f8fa;
  --text: #1f2328;
  --muted: #59636e;
  --line: #d0d7de;
  --line-strong: #c1c8d0;
  --accent: #0969da;
  --accent-strong: #0550ae;
  --accent-soft: #ddf4ff;
  --note: #89AA7B;
  --code-border: #d0d7de;
  --shadow: 0 16px 36px rgba(31, 35, 40, 0.07);
  --shadow-soft: 0 8px 20px rgba(31, 35, 40, 0.05);
  --max: 1800px;
  --radius: 24px;
  --font-body: "Avenir Next", "Segoe UI", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
  --font-heading: "Iowan Old Style", Georgia, "Songti SC", "STSong", serif;
  --font-mono: "JetBrains Mono", "SFMono-Regular", Menlo, Monaco, Consolas, "Liberation Mono", monospace;
  --font-note-mono: "Maple Mono", "JetBrains Mono", "SFMono-Regular", Menlo, Monaco, Consolas, "Liberation Mono", monospace;
}
* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0;
  color: var(--text);
  font-family: var(--font-body);
  line-height: 1.76;
  background: linear-gradient(180deg, #f6f8fa 0%, #eef2f6 100%);
}
a {
  color: var(--accent);
  text-decoration: none;
}
a:hover { text-decoration: underline; }
.shell {
  max-width: var(--max);
  margin: 0 auto;
  padding: 26px;
}
.hero {
  position: relative;
  display: grid;
  grid-template-columns: minmax(0, 1.18fr) minmax(300px, 0.82fr);
  gap: 28px;
  padding: 28px;
  border-radius: 28px;
  background: var(--panel);
  border: 1px solid var(--line);
  box-shadow: var(--shadow);
  overflow: hidden;
}
.hero::after {
  content: "";
  position: absolute;
  inset: auto -16% -42% 46%;
  height: 230px;
  border-radius: 999px;
  background: radial-gradient(circle at center, rgba(9, 105, 218, 0.10), rgba(9, 105, 218, 0));
  pointer-events: none;
}
.hero-kicker,
.eyebrow {
  margin: 0 0 8px;
  color: var(--accent-strong);
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.16em;
  text-transform: uppercase;
}
.hero h1,
.main h2,
.main h3 {
  font-family: var(--font-heading);
  letter-spacing: -0.02em;
}
.hero h1 {
  margin: 0 0 12px;
  font-size: 42px;
  line-height: 1.08;
}
.hero p {
  margin: 0;
  color: var(--muted);
}
.pill-row,
.stats {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}
.pill {
  display: inline-flex;
  align-items: center;
  padding: 6px 10px;
  border-radius: 999px;
  border: 1px solid #d8dee4;
  background: #ffffff;
  color: #57606a;
  font-size: 12px;
  font-weight: 700;
}
.hero-actions,
.sidebar-actions,
.faq-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}
.hero-actions { margin-top: 18px; }
.action-btn,
.mini-link,
.faq-action-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 9px 13px;
  border-radius: 12px;
  border: 1px solid #d0d7de;
  background: #ffffff;
  color: #1f2328;
  font-size: 12px;
  font-weight: 700;
  cursor: pointer;
}
.action-btn:hover,
.mini-link:hover,
.faq-action-btn:hover {
  background: #f6f8fa;
  text-decoration: none;
}
.action-btn.primary {
  background: var(--accent);
  border-color: var(--accent);
  color: #ffffff;
}
.stats {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
}
.stat-card {
  padding: 16px;
  border-radius: 18px;
  border: 1px solid var(--line);
  background: rgba(255,255,255,0.92);
}
.stat-label {
  margin-bottom: 5px;
  color: var(--muted);
  font-size: 12px;
  font-weight: 700;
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
  background: rgba(255,255,255,0.96);
  border: 1px solid var(--line);
  box-shadow: var(--shadow-soft);
  max-height: calc(100vh - 36px);
  overflow: auto;
}
.sidebar h2 {
  margin: 0 0 8px;
  font-size: 16px;
}
.sidebar p {
  margin: 0;
  color: var(--muted);
  font-size: 13px;
}
.sidebar-actions { margin: 12px 0 14px; }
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
  background: #eef3f8;
  color: var(--text);
  text-decoration: none;
  transform: translateX(1px);
}
.toc-item.active {
  background: #eaf2ff;
  color: var(--accent-strong);
  font-weight: 700;
}
.toc-item.l1 {
  font-weight: 700;
  color: var(--text);
  margin-top: 7px;
}
.toc-item.l2 {
  padding-left: 16px;
  font-size: 12.5px;
}
.main {
  min-width: 0;
  padding: 34px;
  border-radius: 28px;
  background: var(--panel-2);
  border: 1px solid var(--line);
  box-shadow: var(--shadow);
}
.main h1:first-child { display: none; }
.main h2,
.main h3,
.main h4 {
  line-height: 1.24;
  scroll-margin-top: 28px;
}
.main h2 {
  font-size: 30px;
  margin: 48px 0 16px;
  padding-top: 14px;
  border-top: 1px solid #d8dee4;
}
.main h3 {
  font-size: 22px;
  margin: 30px 0 12px;
}
.main h4 {
  font-size: 18px;
  margin: 18px 0 10px;
}
.main p,
.main li,
.main blockquote,
.main table {
  max-width: 980px;
}
.main p,
.main li { color: #24292f; }
.lead {
  margin: 0;
  color: var(--muted);
  font-size: 15.5px;
}
.report-panel {
  margin: 10px 0 30px;
  padding: 24px;
  border: 1px solid #d8dee4;
  border-radius: 22px;
  background: #ffffff;
  box-shadow: 0 8px 20px rgba(31, 35, 40, 0.04);
}
.report-panel h2 {
  margin-top: 0;
  border-top: none;
  padding-top: 0;
}
.section-note {
  margin-top: 16px;
  padding: 14px 16px;
  border-radius: 16px;
  background: #f6f8fa;
  border: 1px solid #d8dee4;
}
.card-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 14px;
  margin-top: 18px;
}
.info-card {
  border-radius: 18px;
  border: 1px solid var(--line);
  background: #ffffff;
  padding: 18px;
}
.info-card h3 {
  margin: 0 0 8px;
  font-size: 18px;
}
.source-pair {
  display: grid;
  grid-template-columns: minmax(560px, 1.02fr) minmax(700px, 1.08fr);
  gap: 20px;
  align-items: start;
  width: 100%;
}
.source-notes { min-width: 0; }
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
.source-link {
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 6px 10px;
  border-radius: 999px;
  border: 1px solid #d0d7de;
  background: #ffffff;
  color: #0550ae;
  font-size: 11.5px;
  font-weight: 700;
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
  font-family: var(--font-mono);
  font-size: 12.6px;
  line-height: 1.42;
  letter-spacing: -0.01em;
  white-space: normal;
}
.code-line {
  display: grid;
  grid-template-columns: 42px minmax(0, 1fr);
  align-items: stretch;
  min-height: 1.42em;
}
.code-line:hover { background: rgba(9, 105, 218, 0.03); }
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
  white-space: pre-wrap;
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
  color: var(--note);
  font-family: var(--font-note-mono);
  white-space: pre-wrap;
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
.main code {
  font-family: var(--font-mono);
  background: #f6f8fa;
  color: #24292f;
  border: 1px solid #d8dee4;
  padding: 0.08em 0.32em;
  border-radius: 6px;
  font-size: 0.92em;
  font-weight: 600;
}
.faq-toolbar,
.glossary-toolbar-row {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 14px;
  align-items: end;
  margin-top: 18px;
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
}
.faq-filter-row,
.glossary-filter-row {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 14px;
}
.faq-filter,
.glossary-filter {
  border: 1px solid var(--line);
  background: #ffffff;
  color: var(--muted);
  border-radius: 999px;
  padding: 8px 12px;
  font-size: 12px;
  font-weight: 700;
  cursor: pointer;
}
.faq-filter.active,
.glossary-filter.active {
  background: #eaf2ff;
  border-color: #c7d8f5;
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
.faq-item[hidden] { display: none; }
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
}
.faq-item[open] summary::after { content: "−"; }
.faq-item[open] summary {
  background: #f6f8fa;
  border-bottom: 1px solid var(--line);
}
.faq-index,
.drawer-chip,
.glossary-category {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 42px;
  height: 32px;
  border-radius: 999px;
  background: #f6f8fa;
  border: 1px solid #d8dee4;
  color: #57606a;
  font-size: 12px;
  font-weight: 700;
}
.faq-summary-copy {
  flex: 1;
  display: grid;
  gap: 7px;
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
}
.faq-body { padding: 16px 18px 18px; }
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
.faq-chips span {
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
.faq-quick-answer,
.faq-intent {
  margin: 0 0 12px;
  padding: 12px 14px;
  border-radius: 14px;
  border: 1px solid #d8dee4;
  background: #f6f8fa;
}
.faq-followups { margin: 0 0 14px; padding-left: 22px; }
.glossary-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 14px;
  margin-top: 18px;
}
.glossary-card {
  display: grid;
  gap: 10px;
  padding: 16px;
  text-align: left;
  border-radius: 18px;
  border: 1px solid var(--line);
  background: #ffffff;
  cursor: pointer;
}
.glossary-card[hidden] { display: none; }
.glossary-card-head { display: grid; gap: 8px; }
.glossary-term {
  font-weight: 800;
  font-size: 17px;
  color: var(--text);
}
.glossary-brief,
.glossary-scene { color: var(--muted); }
.term-inline {
  position: relative;
  display: inline;
  padding: 0;
  margin: 0 0.04em;
  border: none;
  background: transparent;
  color: #223149;
  font: inherit;
  font-weight: 600;
  text-decoration-line: underline;
  text-decoration-style: dashed;
  text-decoration-color: #b8c7dd;
  text-underline-offset: 0.15em;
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
  background: #fafbfd;
  border: 1px solid #dfe6f1;
  color: #7d93b2;
  font-size: 0.58em;
  font-weight: 700;
  opacity: 0.52;
}
.glossary-drawer {
  position: fixed;
  inset: 0;
  display: none;
  z-index: 60;
}
.glossary-drawer.open { display: block; }
.drawer-backdrop {
  position: absolute;
  inset: 0;
  background: rgba(15, 23, 42, 0.32);
}
.drawer-panel {
  position: absolute;
  top: 0;
  right: 0;
  width: min(460px, 100vw);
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
  cursor: pointer;
}
.drawer-section { margin-top: 18px; }
.drawer-section h4 {
  margin: 0 0 8px;
  color: var(--accent-strong);
  font-size: 12px;
  font-weight: 800;
  letter-spacing: 0.12em;
  text-transform: uppercase;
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
.top-link {
  position: fixed;
  right: 24px;
  bottom: 24px;
  z-index: 40;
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
table {
  width: 100%;
  border-collapse: separate;
  border-spacing: 0;
  margin: 18px 0 24px;
  font-size: 14px;
  border: 1px solid var(--line);
  border-radius: 16px;
  overflow: hidden;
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
  color: #57606a;
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 0.06em;
}
@media (max-width: 1680px) {
  .hero,
  .stats,
  .card-grid,
  .glossary-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .source-pair { grid-template-columns: 1fr; }
  .source-rail { position: relative; top: 0; }
}
@media (max-width: 1100px) {
  .layout { grid-template-columns: 1fr; }
  .sidebar { position: relative; top: 0; max-height: none; }
}
@media (max-width: 780px) {
  .shell { padding: 16px; }
  .hero,
  .main,
  .sidebar { padding: 20px; }
  .hero,
  .stats,
  .card-grid,
  .glossary-grid { grid-template-columns: 1fr; }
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
  .shell { max-width: none; padding: 0; }
  .hero,
  .main { box-shadow: none; border: 1px solid #cfd8e3; }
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
  .faq-item:not([open]) > :not(summary) { display: block !important; }
  .source-pair { display: block; }
}
"""


SCRIPT = """
(function () {
  const glossaryNode = document.getElementById('glossary-data');
  const glossaryData = glossaryNode ? JSON.parse(glossaryNode.textContent) : [];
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
  const drawerProject = document.getElementById('drawerProject');
  const drawerRelated = document.getElementById('drawerRelated');
  const drawerNote = document.getElementById('drawerNote');
  const topLink = document.getElementById('topLink');
  const aliasLookup = Object.create(null);
  let currentSelectionText = '';
  let activeGlossaryCategory = 'all';
  let activeFaqDifficulty = 'all';
  let toastTimer = null;

  function normalizeTerm(value) {
    return (value || '').toLowerCase().replace(/[–—]/g, '-').replace(/\\s+/g, ' ').trim();
  }

  glossaryData.forEach((item) => {
    [item.term].concat(item.aliases || []).forEach((alias) => {
      aliasLookup[normalizeTerm(alias)] = item;
    });
  });

  function showToast(message) {
    if (!toast) return;
    toast.textContent = message;
    toast.classList.add('visible');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toast.classList.remove('visible'), 1600);
  }

  function escapeHtml(value) {
    return value.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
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
    source = source.replace(/\\b(def|class)\\s+([A-Za-z_][A-Za-z0-9_]*)/g, (_m, kw, name) => `<span class="tok-keyword">${kw}</span> <span class="tok-function">${name}</span>`);
    source = source.replace(/\\b(async|await|return|if|else|elif|for|while|try|except|finally|raise|import|from|as|with|in|is|not|and|or|pass|continue|break|yield|lambda|global|nonlocal|assert|del)\\b/g, '<span class="tok-keyword">$1</span>');
    source = source.replace(/\\b(True|False|None)\\b/g, '<span class="tok-constant">$1</span>');
    source = source.replace(/\\b(self)\\b/g, '<span class="tok-variable">$1</span>');
    source = source.replace(/\\b([A-Z][A-Za-z0-9_]+)(?=\\s*[(:])/g, '<span class="tok-type">$1</span>');
    source = source.replace(/(@[A-Za-z_][A-Za-z0-9_\\.]*)/g, '<span class="tok-decorator">$1</span>');
    source = source.replace(/\\b(\\d+(?:\\.\\d+)?)\\b/g, '<span class="tok-number">$1</span>');
    return source.replace(/__CODETOKEN(\\d+)__/g, (_m, index) => placeholders[Number(index)]);
  }

  function renderCodeLines(rawText, lang, lineNotes) {
    const normalizedText = rawText.replace(/\\u00a0/g, ' ');
    const lines = normalizedText.split(String.fromCharCode(10));
    if (lines.length > 1 && lines[lines.length - 1] === '') lines.pop();
    return lines.map((originalLine, index) => {
      const expandedLine = originalLine.replace(/\\t/g, '    ');
      const indentMatch = expandedLine.match(/^\\s*/);
      const indentChars = indentMatch ? indentMatch[0].length : 0;
      const visiblePart = expandedLine.slice(indentChars);
      const rendered = lang === 'python' ? highlightPythonCode(visiblePart) : escapeHtml(visiblePart || ' ');
      const note = Array.isArray(lineNotes) ? (lineNotes[index] || '') : '';
      const noteHtml = note ? `${rendered && rendered !== '&nbsp;' ? '  ' : ''}<span class="line-inline-note"># ${escapeHtml(note)}</span>` : '';
      return `<span class="code-line"><span class="line-no">${index + 1}</span><span class="line-content" style="--indent-ch:${indentChars};">${rendered || '&nbsp;'}${noteHtml}</span></span>`;
    }).join('');
  }

  document.querySelectorAll('.code-block').forEach((block) => {
    const code = block.querySelector('pre code');
    if (!code || code.dataset.highlighted === 'true') return;
    const langNode = block.querySelector('.code-lang');
    const lang = langNode ? langNode.textContent.trim().toLowerCase() : '';
    const text = code.textContent.replace(/\\u00a0/g, ' ');
    let lineNotes = null;
    if (code.dataset.lineNotes) {
      try { lineNotes = JSON.parse(code.dataset.lineNotes); } catch (_error) {}
    }
    code.dataset.rawText = text;
    code.innerHTML = renderCodeLines(text, lang, lineNotes);
    code.dataset.highlighted = 'true';
    if (!block.querySelector('.copy-btn')) {
      const btn = document.createElement('button');
      btn.className = 'copy-btn';
      btn.type = 'button';
      btn.textContent = '复制代码';
      btn.addEventListener('click', async () => {
        try {
          await navigator.clipboard.writeText(code.dataset.rawText || code.innerText);
          btn.textContent = '已复制';
          btn.classList.add('copied');
          setTimeout(() => { btn.textContent = '复制代码'; btn.classList.remove('copied'); }, 1600);
        } catch (_error) {
          btn.textContent = '复制失败';
          setTimeout(() => { btn.textContent = '复制代码'; }, 1600);
        }
      });
      block.appendChild(btn);
    }
  });

  const toc = document.getElementById('toc');
  const targets = [];
  if (toc) {
    document.querySelectorAll('.main h2, .main h3').forEach((heading) => {
      const parentSection = heading.parentElement && heading.parentElement.matches('section[id]') ? heading.parentElement : null;
      const targetId = heading.id || (parentSection ? parentSection.id : '');
      if (!targetId) return;
      targets.push({ id: targetId, label: heading.textContent.trim(), level: heading.tagName === 'H2' ? 'l1' : 'l2', element: heading.id ? heading : parentSection });
    });
    const links = targets.map((target) => {
      const link = document.createElement('a');
      link.className = 'toc-item ' + target.level;
      link.href = '#' + target.id;
      link.textContent = target.label;
      toc.appendChild(link);
      return link;
    });
    function activateToc(id) {
      links.forEach((link) => link.classList.toggle('active', link.getAttribute('href') === '#' + id));
    }
    if ('IntersectionObserver' in window) {
      const observer = new IntersectionObserver((entries) => {
        const visible = entries.filter((entry) => entry.isIntersecting);
        if (!visible.length) return;
        visible.sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
        activateToc(visible[0].target.id);
      }, { rootMargin: '-16% 0px -70% 0px', threshold: 0.01 });
      targets.forEach((target) => observer.observe(target.element));
    }
  }

  function findGlossaryEntry(term) {
    const normalized = normalizeTerm(term);
    if (aliasLookup[normalized]) return aliasLookup[normalized];
    return glossaryData.find((item) => {
      if (normalizeTerm(item.term).includes(normalized) || normalized.includes(normalizeTerm(item.term))) return true;
      return (item.aliases || []).some((alias) => {
        const aliasNorm = normalizeTerm(alias);
        return aliasNorm.includes(normalized) || normalized.includes(aliasNorm);
      });
    }) || null;
  }

  function openGlossary(term) {
    if (!drawer) return;
    const entry = findGlossaryEntry(term);
    if (entry) {
      drawerCategory.textContent = entry.category_label || 'Glossary';
      drawerTitle.textContent = entry.term;
      drawerBrief.textContent = entry.brief || '';
      drawerDefinition.textContent = entry.definition || '';
      drawerProject.textContent = entry.project_meaning || entry.project || '这个词在当前项目里可以看成一个局部结构或机制。';
      drawerRelated.innerHTML = '';
      (entry.related || []).forEach((text) => {
        const chip = document.createElement('span');
        chip.className = 'drawer-chip';
        chip.textContent = text;
        drawerRelated.appendChild(chip);
      });
      drawerNote.textContent = entry.note || '提示：正文点击术语，或选中文本后点击“解释”，都可以打开这里。';
    } else {
      drawerCategory.textContent = '未收录';
      drawerTitle.textContent = term;
      drawerBrief.textContent = '当前 glossary 暂未收录该词';
      drawerDefinition.textContent = '你可以先结合所在段落理解它在当前项目中的局部意义，再用页内搜索或外部搜索继续确认。';
      drawerProject.textContent = '如果它是项目专有词，建议补到 glossary 数据里，保持页面壳不变、只更新内容层。';
      drawerRelated.innerHTML = '';
      drawerNote.textContent = '提示：未收录不代表不重要，只是当前模板数据里还没有这条。';
    }
    drawer.classList.add('open');
  }

  function closeGlossary() {
    if (drawer) drawer.classList.remove('open');
  }

  if (drawer) {
    drawer.addEventListener('click', (event) => {
      if (event.target.matches('[data-close-drawer="true"]')) closeGlossary();
    });
  }
  const drawerClose = document.getElementById('drawerClose');
  if (drawerClose) drawerClose.addEventListener('click', closeGlossary);

  function applyGlossaryFilters() {
    if (!glossaryGrid) return;
    const query = normalizeTerm(glossarySearch ? glossarySearch.value : '');
    let visibleCount = 0;
    Array.from(glossaryGrid.querySelectorAll('.glossary-card')).forEach((card) => {
      const term = card.getAttribute('data-term') || '';
      const category = card.getAttribute('data-category') || '';
      const entry = findGlossaryEntry(term);
      const haystack = [
        entry ? entry.term : term,
        entry ? entry.brief || '' : '',
        entry ? entry.definition || '' : '',
        entry ? entry.project_meaning || entry.project || '' : ''
      ].concat(entry ? entry.aliases || [] : []).join(' ').toLowerCase();
      const categoryMatched = activeGlossaryCategory === 'all' || category === activeGlossaryCategory;
      const queryMatched = !query || haystack.includes(query);
      const matched = categoryMatched && queryMatched;
      card.hidden = !matched;
      if (matched) visibleCount += 1;
    });
    if ((query || activeGlossaryCategory !== 'all') && visibleCount === 0) showToast('当前筛选条件下没有匹配术语');
  }

  if (glossarySearch) glossarySearch.addEventListener('input', applyGlossaryFilters);
  if (glossaryFilters) {
    glossaryFilters.addEventListener('click', (event) => {
      const button = event.target.closest('.glossary-filter');
      if (!button) return;
      activeGlossaryCategory = button.getAttribute('data-category') || 'all';
      Array.from(glossaryFilters.querySelectorAll('.glossary-filter')).forEach((item) => item.classList.toggle('active', item === button));
      applyGlossaryFilters();
    });
  }
  if (glossaryGrid) {
    glossaryGrid.addEventListener('click', (event) => {
      const card = event.target.closest('.glossary-card');
      if (card) openGlossary(card.getAttribute('data-term'));
    });
  }

  function escapeRegExp(value) {
    return value.replace(/[.*+?^${}()|[\\]\\\\]/g, '\\\\$&');
  }
  const aliasList = [];
  glossaryData.forEach((item) => [item.term].concat(item.aliases || []).forEach((alias) => { if (!aliasList.includes(alias)) aliasList.push(alias); }));
  aliasList.sort((a, b) => b.length - a.length);
  const patternParts = [];
  const asciiAliases = aliasList.filter((alias) => /^[\\x00-\\x7F]+$/.test(alias));
  const nonAsciiAliases = aliasList.filter((alias) => !/^[\\x00-\\x7F]+$/.test(alias));
  if (asciiAliases.length) patternParts.push('\\\\b(?:' + asciiAliases.map(escapeRegExp).join('|') + ')\\\\b');
  if (nonAsciiAliases.length) patternParts.push('(?:' + nonAsciiAliases.map(escapeRegExp).join('|') + ')');
  const aliasPattern = patternParts.length ? new RegExp(patternParts.join('|'), 'gi') : null;

  function autoLinkGlossaryTerms(root) {
    if (!aliasPattern || !root) return;
    const linkedTermsByBlock = new WeakMap();
    function shouldSkip(node) {
      const parent = node.parentElement;
      if (!parent || !node.nodeValue || !node.nodeValue.trim()) return true;
      return !!parent.closest('script, style, code, pre, a, button, input, textarea, summary, h1, h2, h3, h4, h5, h6, .sidebar, .hero, .glossary-card, .glossary-drawer, .selection-toolbar, .code-block');
    }
    function block(node) {
      return node.parentElement ? node.parentElement.closest('p, li, blockquote, td, th, summary, .lead, .section-note') : null;
    }
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
      acceptNode(node) {
        if (shouldSkip(node)) return NodeFilter.FILTER_REJECT;
        aliasPattern.lastIndex = 0;
        return aliasPattern.test(node.nodeValue) ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT;
      }
    });
    const nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    nodes.forEach((node) => {
      const text = node.nodeValue;
      const container = block(node);
      let linkedTerms = container ? linkedTermsByBlock.get(container) : null;
      if (!linkedTerms) {
        linkedTerms = new Set();
        if (container) linkedTermsByBlock.set(container, linkedTerms);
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
          button.textContent = match;
          fragment.appendChild(button);
        }
        lastIndex = offset + match.length;
      });
      if (!matched) return;
      fragment.appendChild(document.createTextNode(text.slice(lastIndex)));
      node.parentNode.replaceChild(fragment, node);
    });
  }

  const main = document.querySelector('.main');
  autoLinkGlossaryTerms(main);
  if (main) {
    main.addEventListener('click', (event) => {
      const termTrigger = event.target.closest('.term-inline');
      if (termTrigger) openGlossary(termTrigger.getAttribute('data-term'));
    });
  }
  applyGlossaryFilters();

  function applyFaqFilters() {
    if (!faqList) return;
    const query = normalizeTerm(faqSearch ? faqSearch.value : '');
    Array.from(faqList.querySelectorAll('.faq-item')).forEach((item) => {
      const difficulty = item.getAttribute('data-difficulty') || 'all';
      const haystack = item.getAttribute('data-search') || '';
      const matchesDifficulty = activeFaqDifficulty === 'all' || difficulty === activeFaqDifficulty;
      const matchesQuery = !query || haystack.includes(query);
      item.hidden = !(matchesDifficulty && matchesQuery);
    });
  }
  if (faqSearch) faqSearch.addEventListener('input', applyFaqFilters);
  if (faqFilters) {
    faqFilters.addEventListener('click', (event) => {
      const button = event.target.closest('.faq-filter');
      if (!button) return;
      activeFaqDifficulty = button.getAttribute('data-difficulty') || 'all';
      Array.from(faqFilters.querySelectorAll('.faq-filter')).forEach((item) => item.classList.toggle('active', item === button));
      applyFaqFilters();
    });
  }
  if (faqExpandAll) faqExpandAll.addEventListener('click', () => document.querySelectorAll('#faqList .faq-item:not([hidden])').forEach((item) => item.open = true));
  if (faqCollapseAll) faqCollapseAll.addEventListener('click', () => document.querySelectorAll('#faqList .faq-item').forEach((item) => item.open = false));
  applyFaqFilters();

  function clearSelection() {
    const selection = window.getSelection();
    if (selection) selection.removeAllRanges();
  }
  function hideSelectionToolbar() {
    if (selectionToolbar) selectionToolbar.hidden = true;
    currentSelectionText = '';
  }
  function isCodeRange(range) {
    const node = range.commonAncestorContainer.nodeType === 1 ? range.commonAncestorContainer : range.commonAncestorContainer.parentElement;
    return !!(node && node.closest('pre, code, .code-block'));
  }
  function positionSelectionToolbar() {
    if (!selectionToolbar) return;
    const selection = window.getSelection();
    if (!selection || selection.rangeCount === 0 || selection.isCollapsed) return hideSelectionToolbar();
    const text = selection.toString().replace(/\\s+/g, ' ').trim();
    if (!text || text.length > 120) return hideSelectionToolbar();
    const range = selection.getRangeAt(0);
    if (isCodeRange(range)) return hideSelectionToolbar();
    const rect = range.getBoundingClientRect();
    if (!rect.width && !rect.height) return hideSelectionToolbar();
    currentSelectionText = text;
    selectionToolbar.hidden = false;
    let top = window.scrollY + rect.top - selectionToolbar.offsetHeight - 12;
    if (top < window.scrollY + 8) top = window.scrollY + rect.bottom + 12;
    let left = window.scrollX + rect.left + rect.width / 2 - selectionToolbar.offsetWidth / 2;
    left = Math.max(12, Math.min(left, window.scrollX + window.innerWidth - selectionToolbar.offsetWidth - 12));
    selectionToolbar.style.top = top + 'px';
    selectionToolbar.style.left = left + 'px';
  }
  document.addEventListener('selectionchange', () => requestAnimationFrame(positionSelectionToolbar));
  document.addEventListener('scroll', () => { if (selectionToolbar && !selectionToolbar.hidden) requestAnimationFrame(positionSelectionToolbar); }, { passive: true });
  if (selectionToolbar) {
    selectionToolbar.addEventListener('click', (event) => {
      const button = event.target.closest('button[data-action]');
      if (!button || !currentSelectionText) return;
      const action = button.getAttribute('data-action');
      if (action === 'explain') {
        openGlossary(currentSelectionText);
        hideSelectionToolbar();
      } else if (action === 'find') {
        const entry = findGlossaryEntry(currentSelectionText);
        if (entry) {
          const glossarySection = document.getElementById('glossary');
          if (glossarySection) glossarySection.scrollIntoView({ behavior: 'smooth', block: 'start' });
          openGlossary(entry.term);
        } else if (typeof window.find === 'function') {
          window.find(currentSelectionText);
          showToast('已尝试在页面中定位该短语');
        }
        hideSelectionToolbar();
      } else if (action === 'web') {
        window.open('https://www.google.com/search?q=' + encodeURIComponent(currentSelectionText), '_blank', 'noopener');
        hideSelectionToolbar();
        clearSelection();
      }
    });
  }

  function toggleTopLink() {
    if (topLink) topLink.classList.toggle('visible', window.scrollY > 520);
  }
  document.addEventListener('scroll', toggleTopLink, { passive: true });
  toggleTopLink();
})();
"""


def esc(value: str) -> str:
    return html.escape(value, quote=True)


def render_code_block(code: str, language: str = "text", line_notes: list[str] | None = None) -> str:
    notes_attr = ""
    if line_notes:
        notes_attr = f' data-line-notes="{esc(json.dumps(line_notes, ensure_ascii=False))}"'
    return (
        '<div class="code-block source-code-block">'
        f'<div class="code-lang">{esc(language)}</div>'
        f'<pre><code{notes_attr}>{html.escape(code)}</code></pre>'
        "</div>"
    )


def render_source_cards(cards: list[dict[str, Any]]) -> str:
    html_parts: list[str] = []
    for card in cards:
        link_html = ""
        if card.get("url"):
          link_html = f'<a class="source-link" href="{esc(card["url"])}" target="_blank" rel="noopener noreferrer">源码位置</a>'
        html_parts.append(
            f"""
            <article class="source-code-card">
              <div class="source-code-head">
                <div>
                  <p class="source-code-label">{esc(card.get("label", "源码节选"))}</p>
                  <p class="source-code-meta"><code>{esc(card.get("file", ""))}</code>{(" · " + esc(card.get("line_range", ""))) if card.get("line_range") else ""}</p>
                </div>
                {link_html}
              </div>
              {render_code_block(card.get("code", ""), card.get("language", "text"), card.get("line_notes"))}
            </article>
            """
        )
    return "".join(html_parts)


def render_section(section: dict[str, Any]) -> str:
    eyebrow = f'<p class="eyebrow">{esc(section["eyebrow"])}</p>' if section.get("eyebrow") else ""
    lead = f'<p class="lead">{section["lead_html"]}</p>' if section.get("lead_html") else ""
    body = section.get("body_html", "")
    note = f'<p class="section-note">{section["note_html"]}</p>' if section.get("note_html") else ""
    if section.get("layout") == "source_pair":
        body_html = (
            f'<section class="source-pair" id="{esc(section["id"])}">'
            f'<div class="source-notes">{eyebrow}<h2>{section["title_html"]}</h2>{lead}{body}{note}</div>'
            f'<aside class="source-rail">{render_source_cards(section.get("source_cards", []))}</aside>'
            f"</section>"
        )
        return body_html
    return (
        f'<section class="report-panel" id="{esc(section["id"])}">'
        f"{eyebrow}<h2>{section['title_html']}</h2>{lead}{body}{note}"
        f"</section>"
    )


def summarize_answer(answer_html: str) -> str:
    text = " ".join(answer_html.replace("</p>", " ").replace("<br>", " ").split())
    text = (
        text.replace("<p>", "")
        .replace("<strong>", "")
        .replace("</strong>", "")
        .replace("<code>", "")
        .replace("</code>", "")
    )
    return (text[:86] + "…") if len(text) > 86 else text


def render_faq(faq_items: list[dict[str, Any]]) -> str:
    if not faq_items:
        return ""
    items_html = []
    for index, item in enumerate(faq_items, start=1):
        difficulty = item.get("difficulty", "core")
        theme = item.get("theme", "项目问题")
        quick_answer = item.get("quick_answer") or summarize_answer(item.get("answer_html", ""))
        chips = "".join(f"<span>{esc(tag)}</span>" for tag in item.get("tags", []))
        followups = "".join(f"<li>{esc(text)}</li>" for text in item.get("follow_ups", []))
        search_text = " ".join([item.get("question", ""), " ".join(item.get("tags", [])), quick_answer]).lower()
        items_html.append(
            f"""
            <details class="faq-item" data-difficulty="{esc(difficulty)}" data-search="{esc(search_text)}">
              <summary>
                <span class="faq-index">Q{index}</span>
                <span class="faq-summary-copy">
                  <span class="faq-question">{esc(item.get("question", ""))}</span>
                  <span class="faq-summary-meta">
                    <span class="faq-pill">{esc(item.get("difficulty_label", difficulty))}</span>
                    <span class="faq-pill">{esc(theme)}</span>
                  </span>
                </span>
              </summary>
              <div class="faq-body">
                <div class="faq-chips">{chips}</div>
                <p class="faq-label">30 秒快答</p>
                <p class="faq-quick-answer">{esc(quick_answer)}</p>
                {f'<p class="faq-label">面试官想听什么</p><p class="faq-intent">{esc(item["intent"])}</p>' if item.get("intent") else ""}
                {f'<p class="faq-label">可能的追问</p><ul class="faq-followups">{followups}</ul>' if followups else ""}
                <p class="faq-label">回答</p>
                {item.get("answer_html", "")}
                {f'<p class="faq-label">表达建议</p>{item["tip_html"]}' if item.get("tip_html") else ""}
              </div>
            </details>
            """
        )
    return f"""
    <section class="report-panel" id="faq">
      <p class="eyebrow">FAQ</p>
      <h2>高频问题</h2>
      <p class="lead">这一块是通用的 FAQ 页面壳。你以后换项目时，只要替换题目和答案，交互和风格不需要重做。</p>
      <div class="faq-toolbar">
        <label class="search-field" for="faqSearch">
          <span>FAQ 检索</span>
          <input id="faqSearch" type="search" placeholder="输入关键词，例如 架构 / 检索 / 部署 / 性能" />
        </label>
        <div class="faq-actions">
          <button class="faq-action-btn" id="faqExpandAll" type="button">全部展开</button>
          <button class="faq-action-btn" id="faqCollapseAll" type="button">全部收起</button>
        </div>
      </div>
      <div class="faq-filter-row" id="faqFilters">
        <button class="faq-filter active" type="button" data-difficulty="all">全部</button>
        <button class="faq-filter" type="button" data-difficulty="core">基础</button>
        <button class="faq-filter" type="button" data-difficulty="advanced">进阶</button>
        <button class="faq-filter" type="button" data-difficulty="deep">深挖</button>
      </div>
      <div class="faq-list" id="faqList">{''.join(items_html)}</div>
    </section>
    """


def render_glossary(glossary: list[dict[str, Any]]) -> str:
    if not glossary:
        return ""
    categories: list[tuple[str, str]] = []
    seen: set[str] = set()
    for item in glossary:
        category = item.get("category", "general")
        label = item.get("category_label", category)
        if category not in seen:
            categories.append((category, label))
            seen.add(category)
    filter_html = '<button class="glossary-filter active" type="button" data-category="all">全部</button>' + "".join(
        f'<button class="glossary-filter" type="button" data-category="{esc(category)}">{esc(label)}</button>'
        for category, label in categories
    )
    cards_html = "".join(
        f"""
        <button class="glossary-card" type="button" data-term="{esc(item.get('term', ''))}" data-category="{esc(item.get('category', 'general'))}">
          <span class="glossary-card-head">
            <span class="glossary-category">{esc(item.get('category_label', item.get('category', 'General')))}</span>
            <span class="glossary-term">{esc(item.get('term', ''))}</span>
          </span>
          <span class="glossary-brief">{esc(item.get('brief', ''))}</span>
          <span class="glossary-scene">{esc(item.get('project_meaning', item.get('project', '')))}</span>
        </button>
        """
        for item in glossary
    )
    return f"""
    <section class="report-panel" id="glossary">
      <p class="eyebrow">Glossary</p>
      <h2>术语表</h2>
      <p class="lead">这是项目无关的 glossary 页面壳。项目不同，只替换词条数据；搜索、筛选、点击解释和选中文本工具条保持不变。</p>
      <div class="glossary-toolbar-row">
        <label class="search-field" for="glossarySearch">
          <span>术语检索</span>
          <input id="glossarySearch" type="search" placeholder="输入术语，例如 pipeline / cache / scheduler / component" />
        </label>
      </div>
      <div class="glossary-filter-row" id="glossaryFilters">{filter_html}</div>
      <div class="glossary-grid" id="glossaryGrid">{cards_html}</div>
    </section>
    """


def render_cards(cards: list[dict[str, Any]]) -> str:
    if not cards:
        return ""
    return '<div class="card-grid">' + "".join(
        f'<article class="info-card"><h3>{esc(card.get("title", ""))}</h3><p>{card.get("body_html", "")}</p></article>'
        for card in cards
    ) + "</div>"


def build_html(spec: dict[str, Any]) -> str:
    asset_prefix = spec.get("asset_prefix", "./assets/fonts")
    title = spec.get("page_title") or spec.get("title") or "Technical Project Report"
    hero = spec.get("hero", {})
    hero_title = hero.get("title_html") or esc(spec.get("title", "Technical Project Report"))
    hero_summary = hero.get("summary_html", "")
    hero_kicker = esc(hero.get("kicker", "Project Report"))
    hero_pills = "".join(f'<span class="pill">{esc(text)}</span>' for text in hero.get("pills", []))
    hero_actions = "".join(
        f'<a class="action-btn {esc(action.get("variant", "secondary"))}" href="{esc(action.get("href", "#"))}">{esc(action.get("label", "跳转"))}</a>'
        for action in hero.get("actions", [])
    )
    stats = "".join(
        f'<div class="stat-card"><div class="stat-label">{esc(item.get("label", ""))}</div><div class="stat-value">{esc(item.get("value", ""))}</div></div>'
        for item in hero.get("stats", [])
    )

    sections_html = "".join(render_section(section) for section in spec.get("sections", []))
    faq_html = render_faq(spec.get("faq", []))
    glossary_html = render_glossary(spec.get("glossary", []))
    cards_html = render_cards(spec.get("summary_cards", []))
    sidebar_note = esc(spec.get("toc_note", "目录、FAQ 和 Glossary 会自动进入 TOC。"))
    sidebar_links = "".join(
        f'<a class="mini-link" href="{esc(link.get("href", "#"))}">{esc(link.get("label", "跳转"))}</a>'
        for link in spec.get("sidebar_links", [{"href": "#faq", "label": "FAQ"}, {"href": "#glossary", "label": "Glossary"}, {"href": "#top", "label": "顶部"}])
    )

    html_doc = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{esc(title)}</title>
  <style>{STYLE.replace('__ASSET_PREFIX__', asset_prefix)}</style>
</head>
<body id="top">
  <div class="shell">
    <section class="hero">
      <div>
        <p class="hero-kicker">{hero_kicker}</p>
        <h1>{hero_title}</h1>
        <p>{hero_summary}</p>
        {f'<div class="pill-row" style="margin-top:14px;">{hero_pills}</div>' if hero_pills else ''}
        {f'<div class="hero-actions">{hero_actions}</div>' if hero_actions else ''}
      </div>
      <div class="stats">{stats}</div>
    </section>
    <section class="layout">
      <aside class="sidebar">
        <h2>{esc(spec.get("sidebar_title", "目录导航"))}</h2>
        <p>{sidebar_note}</p>
        <div class="sidebar-actions">{sidebar_links}</div>
        <nav id="toc" aria-label="页面目录"></nav>
      </aside>
      <main class="main">
        <h1>{esc(spec.get("title", "Technical Project Report"))}</h1>
        {cards_html}
        {sections_html}
        {faq_html}
        {glossary_html}
        <div class="footer" style="margin-top:24px; color:#6b7280; font-size:13px;">{esc(spec.get("footer", "Generated with a reusable offline HTML project report shell."))}</div>
      </main>
    </section>
  </div>
  <a class="action-btn top-link" id="topLink" href="#top">回到顶部</a>
  <div class="glossary-drawer" id="glossaryDrawer" aria-hidden="true">
    <div class="drawer-backdrop" data-close-drawer="true"></div>
    <aside class="drawer-panel" role="dialog" aria-modal="true" aria-labelledby="drawerTitle">
      <button class="drawer-close" id="drawerClose" type="button" aria-label="关闭术语抽屉">×</button>
      <p class="eyebrow">术语解释</p>
      <div><span class="drawer-chip" id="drawerCategory">Glossary</span></div>
      <h3 id="drawerTitle">Glossary</h3>
      <p id="drawerBrief"></p>
      <div class="drawer-section"><h4>定义</h4><p id="drawerDefinition"></p></div>
      <div class="drawer-section"><h4>在当前项目里</h4><p id="drawerProject"></p></div>
      <div class="drawer-section"><h4>相关术语</h4><div id="drawerRelated" style="display:flex; flex-wrap:wrap; gap:8px;"></div></div>
      <div class="section-note" id="drawerNote">提示：点击正文术语或选中文本后点“解释”，都可以打开这里。</div>
    </aside>
  </div>
  <div class="selection-toolbar" id="selectionToolbar" hidden>
    <button type="button" data-action="explain">解释</button>
    <button type="button" data-action="find">页内搜索</button>
    <button type="button" data-action="web">外部搜索</button>
  </div>
  <div class="toast" id="pageToast"></div>
  <script id="glossary-data" type="application/json">{json.dumps(spec.get("glossary", []), ensure_ascii=False)}</script>
  <script>{SCRIPT}</script>
</body>
</html>
"""
    return html_doc


def load_spec(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a reusable HTML technical report shell.")
    parser.add_argument("spec", type=Path, help="Path to the JSON spec file.")
    parser.add_argument("output", type=Path, help="Path to the output HTML file.")
    args = parser.parse_args()

    spec = load_spec(args.spec)
    html_doc = build_html(spec)
    args.output.write_text(html_doc, encoding="utf-8")
    print(args.output)


if __name__ == "__main__":
    main()
