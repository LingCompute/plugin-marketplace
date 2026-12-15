"""Building blocks for Tidy3D result dashboards: a quiet reading page in the Tidy3D viewers' colours.

Every function returns an HTML string. page() wraps the parts in one raw HTML block;
print its result from a Quarto cell with `#| output: asis`. Images must be data: URIs
(figure, png_uri, image): the report panel blocks image files, web fonts and external
scripts.

Step-wise runs (optimization iterations, sweep points, experiments) use timeline() and
step_card(). The report panel finds the #tidy3d-timeline slider, keeps the chosen step
when the report renders again, and lets an agent choose a step.

The module imports only the standard library. figure() and plotted_data() import
matplotlib and numpy when they are called.

The main copy is in the Tidy3D editor-integration skill, with its guide in
references/protocols/dashboard-style.md. The autodesign skill ships an identical copy;
a test keeps the two equal.
"""

from __future__ import annotations

import base64
import difflib
import html
import io
import itertools
import json
import math
import operator
import os
import re
import sys

# Solver logs must not print into the page: a tidy3d WARNING, such as a deprecated
# material-library variant, would show at the top of the dashboard.
if "tidy3d" in sys.modules:
    _config = sys.modules["tidy3d"].config
    try:
        _config.logging.level = "ERROR"
    except AttributeError:
        # tidy3d before 2.10 has no config.logging; its setting is config.logging_level.
        _config.logging_level = "ERROR"
else:
    os.environ.setdefault("TIDY3D_LOGGING__LEVEL", "ERROR")

# Charts are drawn for the 860 px reading column and stretched to the column width; SCRIPT
# keeps their text at its pixel size, so a wider or narrower panel does not resize it.
CHART_WIDTH = 880
CHART_HEIGHT = 250
CHART_MARGIN = {"left": 64, "right": 24, "top": 14, "bottom": 46}
# The results viewer's line colours (chart-set.service.ts lineColors).
COLORS = (
    "#176737",
    "#ff7b0d",
    "#979baa",
    "#f44e6a",
    "#0062ff",
    "#26ab5b",
    "#6d3ef2",
    "#f59e0b",
)
MAX_DIFF_LINES = 80
# Step cards that embed their images; see steps_with_images().
MAX_STEP_IMAGES = 30
STATUS_KINDS = ("done", "running", "waiting", "failed")
TAG_KINDS = ("kept", "discarded", "crashed", "best", "neutral")

ICON_RESULTS = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M3 3v18h18"/><path d="M7 15l4-4 3 3 5-6"/></svg>'
)

_clip_ids = itertools.count(1)

STYLE = """<style>
/*
 * Tidy3D result dashboard: a quiet reading page. One white page and one reading column;
 * sections are set apart by space and a hairline, not boxed. Colours and chart line colours
 * are the Tidy3D viewers' (fc-zorro variable.less, the results viewer's Plotly defaults).
 * Text uses the system interface font: the report runs in a sandboxed iframe that blocks web
 * fonts, and --vscode-* variables do not reach it.
 */
.ad {
  --primary-color: #00643c;
  --sys-color-primary-default: #00643c;
  --sys-color-primary-hover: #338363;
  --sys-color-primary-background: #e6f0ec;
  --sys-color-primary-03: #8ab8a5;
  --sys-font-color-primary: #262a35;
  --sys-font-color-secondary: #4a4f5e;
  --sys-font-color-body: #3a3f4b;
  --sys-font-color-auxiliary: #6b7080;
  --sys-border-color-default: #e4e6eb;
  --sys-background-color-grey: #f4f5f7;
  --sys-background-color-selected: #eceef1;
  --hairline: #eceef1;
  --ref-color-grey-04: #e0e2e7;
  --ref-color-grey-05: #cdd0d9;
  --font-ui: "Segoe UI Variable Text", "Segoe UI", -apple-system, BlinkMacSystemFont, system-ui,
    "Helvetica Neue", "Noto Sans", "Liberation Sans", Arial, sans-serif;
  --font-mono: "SF Mono", Monaco, Menlo, Consolas, "Ubuntu Mono", monospace;
  --plot-bg: #ffffff;
  --plot-grid: #edf0f3;
  --plot-text: #6b7080;
  --line-1: #176737;
  --line-grey: #979baa;
  --line-red: #f44e6a;
  color-scheme: light;
  display: flex; flex-direction: column;
  min-height: 100vh; padding: 28px max(16px, 4vw) 80px;
  background: #ffffff;
  color: var(--sys-font-color-primary);
  font-family: var(--font-ui); font-size: 13.5px; font-weight: 400; line-height: 1.7;
  -webkit-font-smoothing: antialiased; text-rendering: optimizeLegibility;
}
.ad > * { width: 100%; max-width: 860px; margin-inline: auto; }
.ad *, .ad *::before, .ad *::after { box-sizing: border-box; }
.ad h1, .ad h2, .ad h3, .ad p, .ad dl, .ad dt, .ad dd, .ad figure { margin: 0; border: 0; font-family: inherit; }
.ad h1, .ad h2, .ad h3 { padding: 0; }
.ad button { font-family: inherit; }
/* :where() keeps this below the class rules, so a value set in <b> keeps its own weight. */
:where(.ad) b, :where(.ad) strong { font-weight: 500; }
.ad code { font-family: var(--font-mono); color: inherit; background: none; padding: 0; }
.ad img { max-width: 100%; }

/* Page frame: no margins from Quarto's article layout. */
#quarto-content, #quarto-document-content, main.content {
  margin: 0 !important; padding: 0 !important; max-width: none !important; }
#quarto-content.page-columns { display: block !important; }
html, body { margin: 0 !important; padding: 0 !important; background: #ffffff; }

/* Page header: the title under its breadcrumb, the status and an Open result button. */
.ad-toolbar { display: flex; align-items: flex-end; gap: 12px; padding: 0 0 16px;
  border-bottom: 1px solid var(--hairline); }
.ad-title { flex: 1 1 auto; min-width: 0; display: flex; flex-direction: column-reverse; gap: 4px; }
.ad-title h1 { font-size: 21px; font-weight: 400; line-height: 28px; letter-spacing: -0.01em;
  color: var(--sys-font-color-primary); }
.ad-crumbs { display: flex; flex-wrap: wrap; align-items: center; gap: 4px; min-width: 0;
  font-size: 12px; line-height: 16px; color: var(--sys-font-color-auxiliary); }
.ad-sep { font-size: 13px; }
.ad-status { flex: 0 0 auto; display: inline-flex; align-items: center; gap: 6px; height: 30px;
  font-size: 12px; font-weight: 500; line-height: 20px; white-space: nowrap; color: var(--sys-color-primary-default); }
.ad-status::before { content: ""; width: 7px; height: 7px; border-radius: 50%; background: currentColor; }
.ad-status[data-status="running"] { color: #0058e6; }
.ad-status[data-status="waiting"] { color: #b45309; }
.ad-status[data-status="failed"] { color: #e11d48; }
.ad-tb-btn { flex: 0 0 auto; display: inline-flex; align-items: center; gap: 6px; height: 30px; padding: 0 12px;
  border: 1px solid var(--sys-border-color-default); border-radius: 15px; background: transparent;
  color: var(--sys-font-color-primary); white-space: nowrap; cursor: pointer; }
.ad-tb-btn:hover, .ad-tb-btn:focus-visible { color: var(--primary-color); border-color: var(--sys-color-primary-03); }
.ad-tb-btn:focus-visible { outline: 1px solid var(--primary-color); outline-offset: 1px; }
.ad-tb-icon { display: inline-flex; align-items: center; justify-content: center; width: 16px; height: 16px; }
.ad-tb-icon svg { display: block; width: 15px; height: 15px; }
.ad-tb-text { font-size: 12.5px; line-height: 16px; }

/* Sections: set apart by space, not boxed. */
.ad-card { min-width: 0; margin-top: 36px; }
.ad-card-head { padding: 0 0 10px; }
.ad-card-head h2 { font-size: 16px; font-weight: 500; line-height: 24px; letter-spacing: -0.005em;
  color: var(--sys-font-color-primary); }
.ad-card-sub { display: block; min-width: 0; margin-top: 1px; font-size: 12.5px; line-height: 18px;
  color: var(--sys-font-color-auxiliary); }
.ad-card-body { padding: 2px 0 0; }
.ad-card-body > p + p { margin-top: 12px; }
.ad-card-body p { max-width: 68ch; font-size: 13.5px; line-height: 1.75; color: var(--sys-font-color-body); }
.ad-card.ad-tinted .ad-card-body { padding-left: 16px; border-left: 2px solid var(--sys-color-primary-03); }
.ad-accent { color: var(--sys-color-primary-default); }
.ad-empty { font-size: 13px; color: var(--sys-font-color-auxiliary); }

/* Key figures: a quiet row under the header. */
.ad-stats { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); column-gap: 28px; row-gap: 12px;
  margin-top: 0; padding: 16px 0 18px; border-bottom: 1px solid var(--hairline); }
.ad-stat { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.ad-stat-label, .ad-stat-sub { font-size: 12px; line-height: 16px; color: var(--sys-font-color-auxiliary);
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.ad-stat-value { font-size: 22px; font-weight: 300; line-height: 30px; letter-spacing: -0.015em;
  color: var(--sys-font-color-primary); font-variant-numeric: tabular-nums;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.ad-stat-value.ad-accent { color: var(--sys-color-primary-default); }
.ad-stat-value.ad-long { font-size: 17px; }
.ad-gain { color: var(--sys-color-primary-default); font-weight: 500; }
.ad-stat-bar { display: block; margin-top: 8px; height: 2px; border-radius: 1px; background: var(--sys-background-color-selected); }
.ad-stat-bar i { display: block; height: 100%; border-radius: 1px; background: var(--sys-color-primary-default); }

/* Charts: the results viewer's line colours on a plain plot. SCRIPT sets --ad-k, so chart
   text keeps its pixel size and lines their width when the chart is stretched to the column.
   Below a 1.3x squeeze (a narrow panel) the text shrinks with the chart, so the labels stay
   inside the margins; overflow lets the last x label pass the edge instead of clipping it. */
.ad-chart-body { position: relative; }
.ad-legend { display: flex; justify-content: flex-start; flex-wrap: wrap; gap: 4px 18px; padding: 0 0 8px;
  font: 11.5px/16px var(--font-ui); color: var(--sys-font-color-secondary); }
.ad-legend span { display: inline-flex; align-items: center; gap: 2px; }
.ad-legend svg { width: 28px; height: 12px; overflow: visible; }
.ad-chart { display: block; width: 100%; height: auto; overflow: visible; }
.ad-chart text { font-family: var(--font-ui); font-size: calc(11px * min(var(--ad-k, 1), 1.3)); fill: var(--plot-text); }
.ad-chart path, .ad-chart line, .ad-chart circle { vector-effect: non-scaling-stroke; }
.ad-plot-bg { fill: var(--plot-bg); }
.ad-grid { stroke: var(--plot-grid); stroke-width: 1; }
.ad-m-open { fill: var(--plot-bg); stroke: var(--line-grey); stroke-width: 1.5; }
.ad-legend .ad-m-open { fill: #fff; }
.ad-m-halo { fill: #fff; stroke-width: 1.5; }
.ad-m-cross { stroke: var(--line-red); stroke-width: 2; }
.ad-chart .ad-val { font-size: calc(10.5px * min(var(--ad-k, 1), 1.3)); }
.ad-chart .ad-val-best { fill: var(--line-1); font-weight: 500; }
.ad-chart .ad-mark-label { font-weight: 500; fill: var(--line-1); }
.ad-pt { cursor: pointer; }
.ad-hit { fill: transparent; }
.ad-sel { stroke: rgba(0, 0, 0, 0.3); stroke-width: 1; stroke-dasharray: 2 2; visibility: hidden; }
.ad-pt.is-selected .ad-sel { visibility: visible; }

/* Timeline: a slim bar that stays at the top while the step below it is read. */
#tidy3d-timeline.ad-timeline { position: sticky; top: 0; z-index: 15; margin-top: 28px; padding: 10px 0 6px;
  background: rgba(255, 255, 255, 0.96); backdrop-filter: blur(6px); border-bottom: 1px solid var(--hairline); }
#tidy3d-timeline .ad-card-head { display: flex; flex-wrap: wrap; align-items: baseline; column-gap: 10px; padding: 0 0 4px; }
#tidy3d-timeline .ad-card-head h2 { font-size: 13px; line-height: 20px; }
#tidy3d-timeline > .ad-seg-scroll { display: block; position: relative; overflow-x: auto; }
.ad-seg { display: flex; min-width: 100%; width: max-content; gap: 2px; }
.ad-seg-btn { flex: 0 0 auto; display: inline-flex; align-items: center; justify-content: center; gap: 6px;
  height: 30px; padding: 0 12px; border: 0; border-bottom: 2px solid transparent; background: transparent;
  font-size: 12px; font-weight: 400; line-height: 28px; white-space: nowrap; cursor: pointer;
  color: var(--sys-font-color-auxiliary); font-variant-numeric: tabular-nums;
  transition: color 0.12s ease, border-color 0.12s ease; }
.ad-seg-btn b { font-weight: 500; color: var(--sys-font-color-secondary); }
.ad-seg-btn:hover:not([aria-pressed="true"]) { color: var(--sys-font-color-primary); }
.ad-seg-btn[aria-pressed="true"] { color: var(--sys-color-primary-default); border-bottom-color: var(--sys-color-primary-default); }
.ad-seg-btn[aria-pressed="true"] b { color: var(--sys-color-primary-default); }
.ad-seg-btn:focus-visible { outline: 1px solid var(--primary-color); outline-offset: -1px; }
.ad-dot { flex: 0 0 auto; width: 7px; height: 7px; border-radius: 50%; background: var(--line-1); }
.ad-dot-discarded { background: transparent; border: 1.5px solid var(--line-grey); }
.ad-dot-crashed { background: var(--line-red); }
.ad-dot-neutral { background: var(--line-grey); }
#tidy3d-timeline > .ad-range-row { display: flex; align-items: center; gap: 10px; padding: 6px 0 2px; }
.ad-range-end { flex: 0 0 auto; font-size: 12px; color: var(--sys-font-color-auxiliary); font-variant-numeric: tabular-nums; }
#tidy3d-timeline input[type="range"].ad-range { --ad-fill: 100%;
  flex: 1 1 auto; width: auto; min-width: 0; height: 14px; margin: 0; padding: 0;
  -webkit-appearance: none; appearance: none; background: transparent; cursor: pointer; }
.ad-range::-webkit-slider-runnable-track { height: 4px; border-radius: 2px;
  background: linear-gradient(to right, var(--sys-color-primary-03) var(--ad-fill), var(--ref-color-grey-04) var(--ad-fill)); }
.ad-range:hover::-webkit-slider-runnable-track {
  background: linear-gradient(to right, #54977c var(--ad-fill), var(--ref-color-grey-05) var(--ad-fill)); }
.ad-range::-webkit-slider-thumb { -webkit-appearance: none; appearance: none; width: 14px; height: 14px;
  margin-top: -5px; border-radius: 50%; background: #fff; border: 1px solid var(--ref-color-grey-05);
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.12); }
.ad-range::-moz-range-track { height: 4px; border-radius: 2px; background: var(--ref-color-grey-04); }
.ad-range::-moz-range-progress { height: 4px; border-radius: 2px; background: var(--sys-color-primary-03); }
.ad-range::-moz-range-thumb { width: 14px; height: 14px; border-radius: 50%; background: #fff;
  border: 1px solid var(--ref-color-grey-05); box-shadow: 0 1px 2px rgba(0, 0, 0, 0.12); }
.ad-range:focus-visible { outline: 1px solid var(--primary-color); outline-offset: 2px; }

/* One step of a step-wise run */
.ad-step { margin-top: 28px; }
.ad-step[hidden] { display: none; }
.ad-step-head { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
.ad-tag { display: inline-flex; align-items: center; height: 22px; padding: 0 9px; border-radius: 11px;
  font-size: 12px; font-weight: 500; line-height: 22px; white-space: nowrap; }
.ad-tag-kept { color: var(--sys-color-primary-default); background: var(--sys-color-primary-background); }
.ad-tag-discarded, .ad-tag-neutral { color: var(--sys-font-color-secondary); background: var(--sys-background-color-grey); }
.ad-tag-crashed { color: #e11d48; background: #fff1f2; }
.ad-tag-best { color: #fff; background: var(--sys-color-primary-default); }
.ad-step-value { margin-left: auto; display: inline-flex; align-items: baseline; gap: 6px; }
.ad-step-value span { font-size: 12px; color: var(--sys-font-color-auxiliary); }
.ad-step-value b { font-size: 18px; font-weight: 400; font-variant-numeric: tabular-nums; }
.ad-step-meta { padding: 0 0 4px; font-size: 12.5px; line-height: 18px; color: var(--sys-font-color-auxiliary); }

/* Images with an Open in Results Viewer button */
.ad-map { display: flex; flex-direction: column; gap: 10px; padding: 2px 0 0; }
.ad-map img { display: block; width: auto; max-width: 100%; height: auto; max-height: 460px;
  border-radius: 6px; background: #fff; }
.ad-map-actions { display: flex; align-items: center; gap: 8px; min-width: 0; padding: 2px 0; }
.ad-btn { flex: 0 0 auto; display: inline-flex; align-items: center; gap: 6px;
  height: 26px; padding: 0 10px; border: 1px solid transparent; border-radius: 6px;
  font-size: 12px; font-weight: 500; line-height: 1; white-space: nowrap; cursor: pointer; }
.ad-btn svg { width: 13px; height: 13px; }
.ad-btn-primary { color: var(--primary-color); background: transparent; border-color: var(--sys-color-primary-03); }
.ad-btn-primary:hover { background: var(--sys-color-primary-background); }
.ad-btn:focus-visible { outline: 1px solid var(--primary-color); outline-offset: 2px; }
.ad .ad-path { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  font-size: 12px; color: var(--sys-font-color-auxiliary); }

/* Notes and labelled blocks */
.ad-notes { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px 40px; padding: 16px 0 0; }
.ad h3.ad-label { margin: 0 0 4px; font-size: 12px; font-weight: 500; line-height: 16px;
  color: var(--sys-font-color-auxiliary); }
.ad-label span { font-weight: 400; }
.ad-notes p { font-size: 13.5px; line-height: 1.7; color: var(--sys-font-color-body); }
.ad-block { padding: 18px 0 0; }

/* Code diff: a light diff, so it does not pull the eye on a white page. */
.ad-diff { max-height: 16rem; overflow: auto; padding: 6px 0;
  border: 1px solid var(--hairline); border-radius: 8px; background: #fafbfc; color: #24292f;
  font-family: var(--font-mono); font-size: 12px; line-height: 1.6; }
.ad-diff-lines { display: inline-block; min-width: 100%; }
.ad-diff-row { display: flex; white-space: pre; }
.ad-diff-row .ln { flex: 0 0 40px; padding: 0 8px 0 4px; text-align: right; user-select: none; color: #9aa0ab; }
.ad-diff-row .sg { flex: 0 0 16px; text-align: center; user-select: none; }
.ad-diff-row .tx { padding-right: 16px; }
.ad-diff-add { background: #e9f6ed; }
.ad-diff-add .sg { color: #1a7f37; }
.ad-diff-del { background: #fcecec; }
.ad-diff-del .sg { color: #cf222e; }
.ad-diff-hunk .ln { text-align: center; }
.ad-diff .hl-c { color: #6e7781; font-style: italic; }
.ad-diff .hl-k { color: #8250df; }
.ad-diff .hl-s { color: #0a3069; }
.ad-diff .hl-n { color: #0550ae; }

/* Setup list, tables, image strips, side-by-side sections */
.ad-pair { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); column-gap: 48px; }
.ad-setup { display: grid; grid-template-columns: minmax(80px, max-content) minmax(0, 1fr); gap: 6px 20px;
  font-size: 13px; line-height: 20px; }
.ad-setup dt { color: var(--sys-font-color-auxiliary); font-weight: 400; }
.ad-setup dd { color: var(--sys-font-color-primary); overflow-wrap: anywhere; }
.ad-table-wrap { overflow-x: auto; }
.ad-table { width: 100%; border-collapse: collapse; font-size: 13px; line-height: 20px; font-variant-numeric: tabular-nums; }
.ad-table th { text-align: left; padding: 6px 16px 8px 0; font-size: 12px; font-weight: 500;
  color: var(--sys-font-color-auxiliary); border-bottom: 1px solid var(--sys-border-color-default); }
.ad-table td { padding: 8px 16px 8px 0; border-bottom: 1px solid var(--hairline); }
.ad-table tr:last-child td { border-bottom: 0; }
.ad-strip { display: grid; grid-template-columns: repeat(auto-fit, minmax(110px, 1fr)); gap: 10px; }
.ad-strip figure { display: flex; flex-direction: column; align-items: center; gap: 4px; }
.ad-strip img { display: block; width: 100%; height: auto; border-radius: 6px; background: #fff; }
.ad-strip figcaption { font-size: 12px; color: var(--sys-font-color-auxiliary); text-align: center; }
.ad-strip figure.ad-final img { box-shadow: 0 0 0 2px var(--sys-color-primary-default); }
.ad-strip figure.ad-final figcaption { color: var(--sys-color-primary-default); font-weight: 500; }

.ad ::-webkit-scrollbar { width: 10px; height: 10px; }
.ad ::-webkit-scrollbar-track { background: transparent; }
.ad ::-webkit-scrollbar-thumb { background: #c9ccd3; border-radius: 5px; }
.ad ::-webkit-scrollbar-thumb:hover { background: #a5a9b3; }

@media (max-width: 479px) {
  .ad-stats { grid-template-columns: repeat(2, minmax(0, 1fr)) !important; }
  .ad-toolbar { flex-wrap: wrap; }
}
</style>"""

SCRIPT = """<script>
(() => {
  "use strict";
  for (const button of document.querySelectorAll("button[data-open-result]")) {
    button.addEventListener("click", () => {
      parent.postMessage(
        { source: "tidy3d-report", type: "open-result", path: button.dataset.openResult },
        "*",
      );
    });
  }
  // A chart is drawn in fixed units and stretched to the column; --ad-k counter-scales its
  // text (see .ad-chart text) so labels keep their pixel size at any panel width.
  const charts = [...document.querySelectorAll("svg.ad-chart")];
  const fitCharts = () => {
    for (const svg of charts) {
      const box = svg.viewBox.baseVal;
      const width = svg.getBoundingClientRect().width;
      if (box && box.width && width) svg.style.setProperty("--ad-k", String(box.width / width));
    }
  };
  fitCharts();
  if (charts.length && "ResizeObserver" in window) {
    const observer = new ResizeObserver(fitCharts);
    for (const svg of charts) observer.observe(svg);
  }
  const timeline = document.getElementById("tidy3d-timeline");
  if (!timeline) return;
  const input = timeline.querySelector("input[type=range]");
  let steps;
  try {
    steps = JSON.parse(timeline.getAttribute("data-steps"));
  } catch {
    return;
  }
  if (!input || !Array.isArray(steps) || !steps.length) return;
  const chips = [...timeline.querySelectorAll("button[data-index]")];
  const strip = timeline.querySelector(".ad-seg-scroll");
  const points = [...document.querySelectorAll("[data-chart-step]")];
  const keepInView = (chip) => {
    if (!strip) return;
    const left = chip.offsetLeft;
    const right = left + chip.offsetWidth;
    if (left < strip.scrollLeft) strip.scrollLeft = left - 12;
    else if (right > strip.scrollLeft + strip.clientWidth) strip.scrollLeft = right - strip.clientWidth + 12;
  };
  const show = () => {
    const step = String(steps[Number(input.value)]);
    for (const section of document.querySelectorAll(".ad-step[data-step]")) {
      section.hidden = section.dataset.step !== step;
    }
    for (const chip of chips) {
      const pressed = chip.dataset.index === input.value;
      chip.setAttribute("aria-pressed", String(pressed));
      if (pressed) keepInView(chip);
    }
    for (const point of points) {
      point.classList.toggle("is-selected", point.dataset.chartStep === step);
    }
    const max = Number(input.max) || 0;
    input.style.setProperty("--ad-fill", `${max ? (Number(input.value) / max) * 100 : 100}%`);
  };
  const choose = (index) => {
    input.value = String(index);
    input.dispatchEvent(new Event("input", { bubbles: true }));
    input.dispatchEvent(new Event("change", { bubbles: true }));
  };
  input.addEventListener("input", show);
  for (const chip of chips) {
    chip.addEventListener("click", () => choose(chip.dataset.index));
  }
  for (const point of points) {
    point.addEventListener("click", () => {
      const index = steps.findIndex((step) => String(step) === point.dataset.chartStep);
      if (index >= 0) choose(index);
    });
  }
  show();
})();
</script>"""


# ---------------------------------------------------------------------------
# Text and numbers
# ---------------------------------------------------------------------------


def text(value) -> str:
    """Escaped text. Backticks are escaped too, so no line can close the raw HTML block."""
    return html.escape(str(value), quote=True).replace("`", "&#96;")


def caps(value) -> str:
    """Escaped text for a label. Labels are no longer upper-case; kept for older reports."""
    return text(value)


def _finite(value) -> bool:
    try:
        return value is not None and math.isfinite(float(value))
    except (TypeError, ValueError):
        return False


def _step_id(value):
    """A step id as int or str, so Python and the page script write it the same way."""
    try:
        return operator.index(value)
    except TypeError:
        pass
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return str(value)


def _tick_label(value: float, decimals: int) -> str:
    if value != 0 and (abs(value) >= 1e5 or abs(value) < 1e-3):
        return f"{value:.3g}"
    return f"{value:.{decimals}f}"


def _spread(low: float, high: float) -> float:
    """high - low, or 0 when the range is not finite or only floating-point rounding noise.

    Values a few units in the last place apart, such as 0.3 and 0.1 + 0.2, cannot be split
    into ticks: a step that small does not change the value it is added to."""
    span = high - low
    return span if span > 64 * math.ulp(max(abs(low), abs(high))) else 0.0


def _axis_range(values, name: str) -> tuple[float, float]:
    try:
        low, high = (float(v) for v in values)
    except (TypeError, ValueError):
        low = high = math.nan
    if not (math.isfinite(low) and math.isfinite(high) and high > low):
        raise ValueError(
            f"{name} must be two finite numbers, low below high, not {values!r}"
        )
    return low, high


def ticks(low: float, high: float, count: int = 4) -> list[tuple[float, str]]:
    """Round axis values between low and high, with labels.

    A range that is empty, not finite, or only rounding noise gives one tick at low."""
    span = _spread(low, high)
    if span <= 0:
        return [(low, _tick_label(low, 2))]
    magnitude = 10 ** math.floor(math.log10(span / count))
    for factor in (1, 2, 2.5, 5, 10):
        step = factor * magnitude
        if span / step <= count:
            break
    decimals = max(0, -math.floor(math.log10(step))) + (
        1 if factor == 2.5 and magnitude <= 1 else 0
    )
    value = math.ceil(low / step) * step
    result = []
    while value <= high + step * 1e-9 and len(result) <= 2 * count + 2:
        result.append(
            (value, _tick_label(0.0 if abs(value) < step * 1e-9 else value, decimals))
        )
        value += step
    return result


# ---------------------------------------------------------------------------
# Images
# ---------------------------------------------------------------------------


def png_uri(figure) -> str:
    """A matplotlib figure as a PNG data: URI."""
    buffer = io.BytesIO()
    figure.savefig(
        buffer, format="png", dpi=110, bbox_inches="tight", facecolor="white"
    )
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode(
        "ascii"
    )


def image(uri: str, alt: str) -> str:
    """An <img> for a data: URI. The report panel blocks image files."""
    if not str(uri).startswith("data:image/"):
        raise ValueError(
            f"image '{alt}' must be a data:image URI; the report panel blocks files"
        )
    return f'<img src="{text(uri)}" alt="{text(alt)}">'


IMAGE_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".svg": "image/svg+xml",
}


def image_file(path, alt: str, missing: str = "No image saved yet.") -> str:
    """A saved PNG, JPEG or SVG file as an inline <img>; a short note while the file is missing."""
    from pathlib import Path

    kind = IMAGE_TYPES.get(Path(path).suffix.lower())
    if kind is None:
        raise ValueError(
            f"image_file() takes {', '.join(IMAGE_TYPES)} files, not {path}"
        )
    try:
        data = Path(path).read_bytes()
    except OSError:
        return empty_text(missing)
    return image(f"data:{kind};base64," + base64.b64encode(data).decode("ascii"), alt)


def steps_with_images(steps: list, best=None, count: int = MAX_STEP_IMAGES) -> set:
    """The step ids whose cards show their images: the newest `count` steps and the best one.

    Every embedded image adds its size to the page, and the report panel opens a page of at
    most 64 MiB, so a run of hundreds of steps cannot show every step's maps. The other step
    cards keep their value, notes and result button."""
    ids = [_step_id(s) for s in steps]
    shown = set(ids[-count:]) if count > 0 else set()
    if best is not None:
        shown.add(_step_id(best))
    return shown


def plotted_data(fig) -> list:
    """The data arrays drawn on a figure's plot axes (colour bars and guide lines excluded)."""
    import numpy as np

    arrays = []
    for axis in fig.axes:
        if axis.get_label() == "<colorbar>":
            continue
        for artist in [*axis.images, *axis.collections]:
            values = artist.get_array()
            if values is not None:
                arrays.append(np.ma.filled(np.ma.asarray(values, dtype=float), np.nan))
        for line in axis.lines:
            # axhline and axvline guides span the axes, not the data: they show no result.
            if not line.get_transform().contains_branch(axis.transData):
                continue
            arrays.append(np.asarray(line.get_ydata(), dtype=float))
    return arrays


def _plot_axes(fig) -> list:
    return [axis for axis in fig.axes if axis.get_label() != "<colorbar>"]


def _drawn_shapes(fig) -> list:
    """The coordinates of shapes without colour data on a figure's plot axes: patches (bars,
    Tidy3D structure plots), plain scatter markers and filled areas."""
    import numpy as np
    from matplotlib.collections import PathCollection

    arrays = []
    for axis in _plot_axes(fig):
        for patch in axis.patches:
            arrays.append(np.asarray(patch.get_verts(), dtype=float).ravel())
        for collection in axis.collections:
            if collection.get_array() is not None:
                continue
            if isinstance(collection, PathCollection):
                arrays.append(np.asarray(collection.get_offsets(), dtype=float).ravel())
            else:
                arrays.extend(
                    np.asarray(p.vertices, dtype=float).ravel()
                    for p in collection.get_paths()
                )
    return arrays


def figure(fig, alt: str) -> str:
    """A matplotlib figure as an <img>; closes the figure.

    Raises ValueError when no image, colour map or line on the figure shows a finite value:
    a map with nothing but NaN almost always means a wrong selection (monitor, mode, port,
    frequency). Constant data passes, zero included: a uniform 300 K temperature map, a flat
    spectrum, or the difference of two identical results is a valid result. A figure without
    images, colour maps or lines passes when it draws finite shapes: bars, scatter markers,
    filled areas, or a structure plot."""
    import matplotlib.pyplot as plt
    import numpy as np

    axes = _plot_axes(fig)
    maps = sum(
        len(a.images) + sum(c.get_array() is not None for c in a.collections)
        for a in axes
    )
    lines = sum(len(a.lines) for a in axes)
    shapes = _drawn_shapes(fig)
    shows = any(np.isfinite(a).any() for a in plotted_data(fig) if a.size)
    if not shows and not maps:
        shows = any(np.isfinite(a).any() for a in shapes if a.size)
    if not shows:
        plt.close(fig)
        raise ValueError(
            f"figure '{alt}' shows no finite data (checked {maps} image or colour map(s), "
            f"{lines} line(s) and {len(shapes)} shape(s)): check the data selection"
        )
    uri = png_uri(fig)
    plt.close(fig)
    return image(uri, alt)


# ---------------------------------------------------------------------------
# Page parts
# ---------------------------------------------------------------------------


def header(
    eyebrow: str,
    title: str,
    stats: list[tuple],
    *,
    status: str | None = None,
    status_kind: str = "done",
    open_path: str | None = None,
    open_label: str = "Open result",
) -> str:
    """The page header and a row of key figures.

    eyebrow: what the page is; parts split by " · " show as a breadcrumb under the title.
    stats: tuples (value, label, accent, note) with an optional fifth item, a fraction from 0
    to 1 drawn as a bar under the cell. status: a short state ("Complete", "Running") with
    status_kind one of done, running, waiting, failed. open_path adds a toolbar button that
    opens that result file (relative to the .qmd) in the Results Viewer."""
    crumbs = [part.strip() for part in str(eyebrow).split("·") if part.strip()]
    crumb_html = '<span class="ad-sep">›</span>'.join(
        f"<span>{text(c)}</span>" for c in crumbs
    )
    parts = [
        '<header class="ad-toolbar"><div class="ad-title">',
        f'<h1 title="{text(title)}">{text(title)}</h1>',
        f'<div class="ad-crumbs">{crumb_html}</div></div>',
    ]
    if status:
        kind = status_kind if status_kind in STATUS_KINDS else "done"
        parts.append(
            f'<span class="ad-status" data-status="{kind}">{text(status)}</span>'
        )
    if open_path:
        parts.append(
            f'<button type="button" class="ad-tb-btn" data-open-result="{text(open_path)}" '
            f'title="Open {text(open_path)} in the Results Viewer">'
            f'<span class="ad-tb-icon">{ICON_RESULTS}</span>'
            f'<span class="ad-tb-text">{text(open_label)}</span></button>'
        )
    parts.append("</header>")
    if stats:
        cells = []
        for stat in stats:
            value, label = stat[0], stat[1]
            accent = len(stat) > 2 and bool(stat[2])
            note = stat[3] if len(stat) > 3 else ""
            fraction = stat[4] if len(stat) > 4 else None
            bar = ""
            if _finite(fraction):
                width = min(1.0, max(0.0, float(fraction))) * 100
                bar = (
                    '<span class="ad-stat-bar" aria-hidden="true">'
                    f'<i style="width:{width:.0f}%"></i></span>'
                )
            sub = (
                f'<span class="ad-stat-sub{" ad-gain" if accent else ""}" '
                f'title="{text(note)}">{text(note)}</span>'
                if note
                else ""
            )
            cells.append(
                '<div class="ad-stat">'
                f'<span class="ad-stat-label" title="{text(label)}">{text(label)}</span>'
                f'<b class="ad-stat-value{" ad-accent" if accent else ""}'
                f'{" ad-long" if len(str(value)) > 9 else ""}" title="{text(value)}">'
                f"{text(value)}</b>"
                f"{sub}{bar}</div>"
            )
        parts.append(
            '<section class="ad-card ad-stats" aria-label="Summary" '
            f'style="grid-template-columns:repeat({len(cells)},minmax(0,1fr))">{"".join(cells)}</section>'
        )
    return "".join(parts)


def _color(series: dict, index: int) -> str:
    return series.get("color") or COLORS[index % len(COLORS)]


def _has_markers(series: dict) -> bool:
    return bool(
        series.get("dots")
        or series.get("line") is False
        or series.get("steps")
        or series.get("kinds")
    )


def line_chart(
    series: list[dict],
    x_label: str,
    y_range: tuple[float, float] | None = None,
    marker: dict | None = None,
    x_integer: bool = False,
    *,
    y_label: str | None = None,
    x_range: tuple[float, float] | None = None,
) -> str:
    """Lines over a shared x axis, drawn like the results viewer's charts.

    A series is a dict with "name", "x" and "y". Optional keys: color, width, dash ("6 4"),
    fill=True (shade under the line), shape="hv" (a step line), dots=True, line=False
    (markers only), legend=False. Per-point lists, as long as "x": steps (step ids: a click
    on the point chooses that step in the timeline), labels (text above the point), tips
    (hover text), kinds ("filled", "open" or "best"). A point whose y is None or not finite
    is a gap; in a series with steps or kinds it shows as a red cross on the x axis.

    Returns a short note instead of a chart when every series is step-wise (steps or kinds)
    and no step has a value yet, for example when every finished step failed. Raises
    ValueError when another chart has no finite point, and when y_range, x_range or marker
    is not finite."""
    finite = [
        (float(x), float(y))
        for s in series
        for x, y in zip(s["x"], s["y"])
        if _finite(x) and _finite(y)
    ]
    if not finite:
        step_wise = series and all(s.get("steps") or s.get("kinds") for s in series)
        if step_wise and any(_finite(x) for s in series for x in s["x"]):
            return empty_text("No finished step has a value to plot yet.")
        raise ValueError(
            f"line chart '{x_label}' has no finite data: check the data selection"
        )
    if marker and not (_finite(marker.get("x")) and _finite(marker.get("y"))):
        raise ValueError(f"marker needs a finite x and y, not {marker!r}")
    markers = any(_has_markers(s) for s in series)
    labelled = any(s.get("labels") for s in series)
    if x_range:
        x_low, x_high = _axis_range(x_range, "x_range")
    else:
        xs = [x for s in series for x in s["x"] if _finite(x)]
        x_low, x_high = float(min(xs)), float(max(xs))
        spread = _spread(x_low, x_high)
        pad = spread * (0.04 if markers else 0) or (0.5 if spread == 0 else 0)
        x_low, x_high = x_low - pad, x_high + pad
    if y_range:
        y_low, y_high = _axis_range(y_range, "y_range")
    else:
        ys = [y for _, y in finite]
        y_low, y_high = min(ys), max(ys)
        span = _spread(y_low, y_high) or abs(y_high) * 0.1 or 1.0
        y_low, y_high = y_low - span * 0.08, y_high + span * (0.2 if labelled else 0.08)
    left, right = CHART_MARGIN["left"], CHART_WIDTH - CHART_MARGIN["right"]
    top, bottom = CHART_MARGIN["top"], CHART_HEIGHT - CHART_MARGIN["bottom"]

    def px(x: float) -> float:
        return left + (float(x) - x_low) / ((x_high - x_low) or 1) * (right - left)

    def py(y: float) -> float:
        return top + (y_high - float(y)) / ((y_high - y_low) or 1) * (bottom - top)

    clip = f"ad-clip-{next(_clip_ids)}"
    parts = [
        f'<svg class="ad-chart" viewBox="0 0 {CHART_WIDTH} {CHART_HEIGHT}" role="img" '
        f'aria-label="{text(y_label or "Value")} against {text(x_label)}">',
        f'<defs><clipPath id="{clip}"><rect x="{left}" y="{top}" width="{right - left}" '
        f'height="{bottom - top}"></rect></clipPath></defs>',
        f'<rect class="ad-plot-bg" x="{left}" y="{top}" width="{right - left}" height="{bottom - top}"></rect>',
    ]
    for value, label in ticks(y_low, y_high):
        y = py(value)
        parts.append(
            f'<line class="ad-grid" x1="{left}" y1="{y:.1f}" x2="{right}" y2="{y:.1f}"></line>'
            f'<text x="{left - 6}" y="{y + 4:.1f}" text-anchor="end">{text(label)}</text>'
        )
    x_ticks = ticks(x_low, x_high, 5)
    if x_integer:
        x_ticks = [(v, f"{v:.0f}") for v, _ in x_ticks if abs(v - round(v)) < 1e-9]
    for value, label in x_ticks:
        x = px(value)
        parts.append(
            f'<line class="ad-grid" x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{bottom}"></line>'
            f'<text x="{x:.1f}" y="{bottom + 16}" text-anchor="middle">{text(label)}</text>'
        )
    parts.append(
        f'<text x="{(left + right) / 2:.1f}" y="{CHART_HEIGHT - 6}" text-anchor="middle">{text(x_label)}</text>'
    )
    if y_label:
        parts.append(
            f'<text transform="translate(14,{(top + bottom) / 2:.1f}) rotate(-90)" '
            f'text-anchor="middle">{text(y_label)}</text>'
        )
    for index, s in enumerate(series):
        color = _color(s, index)
        pairs = list(zip(s["x"], s["y"]))
        segments, current = [], []
        for x, y in pairs:
            if _finite(x) and _finite(y):
                current.append((px(x), py(y)))
            elif current:
                segments.append(current)
                current = []
        if current:
            segments.append(current)
        name = f"<title>{text(s.get('name', ''))}</title>"
        if s.get("line") is not False:
            dash = f' stroke-dasharray="{text(s["dash"])}"' if s.get("dash") else ""
            for segment in segments:
                if s.get("shape") == "hv":
                    path = f"M{segment[0][0]:.1f},{segment[0][1]:.1f}" + "".join(
                        f"H{a:.1f}V{b:.1f}" for a, b in segment[1:]
                    )
                else:
                    path = "M" + "L".join(f"{a:.1f},{b:.1f}" for a, b in segment)
                if s.get("fill"):
                    parts.append(
                        f'<path clip-path="url(#{clip})" d="{path}V{bottom}H{segment[0][0]:.1f}Z" '
                        f'fill="{text(color)}" fill-opacity="0.15" stroke="none"></path>'
                    )
                width = float(s["width"]) if _finite(s.get("width")) else 2.0
                parts.append(
                    f'<path clip-path="url(#{clip})" d="{path}" fill="none" stroke="{text(color)}" '
                    f'stroke-width="{width:g}" stroke-linejoin="round"{dash}>{name}</path>'
                )
        if not _has_markers(s):
            continue
        steps, labels = s.get("steps"), s.get("labels")
        tips, kinds = s.get("tips"), s.get("kinds")
        points_series = bool(steps or kinds)
        for j, (x, y) in enumerate(pairs):
            if not _finite(x):
                continue
            kind = kinds[j] if kinds else "filled"
            step = _step_id(steps[j]) if steps and steps[j] is not None else None
            label = labels[j] if labels else None
            tip = (
                tips[j]
                if tips
                else f"{s.get('name', '')}: {float(x):.4g}, "
                + (f"{float(y):.4g}" if _finite(y) else "no value")
            )
            a = px(x)
            if _finite(y):
                b = py(y)
                if kind == "open":
                    mark = f'<circle class="ad-m-open" cx="{a:.1f}" cy="{b:.1f}" r="3.5"></circle>'
                elif kind == "best":
                    mark = (
                        f'<circle class="ad-m-halo" stroke="{text(color)}" cx="{a:.1f}" cy="{b:.1f}" r="7.5"></circle>'
                        f'<circle fill="{text(color)}" cx="{a:.1f}" cy="{b:.1f}" r="4"></circle>'
                    )
                else:
                    mark = f'<circle fill="{text(color)}" cx="{a:.1f}" cy="{b:.1f}" r="3.5"></circle>'
                if label:
                    css = "ad-val ad-val-best" if kind == "best" else "ad-val"
                    mark += (
                        f'<text class="{css}" x="{a:.1f}" y="{b - 11:.1f}" '
                        f'text-anchor="middle">{text(label)}</text>'
                    )
            elif points_series:
                b = bottom - 7
                mark = f'<path class="ad-m-cross" d="M{a - 5:.1f},{b - 5:.1f}l10,10m0,-10l-10,10"></path>'
            else:
                continue
            if step is not None:
                parts.append(
                    f'<g class="ad-pt" data-chart-step="{text(step)}">'
                    f'<line class="ad-sel" x1="{a:.1f}" y1="{top}" x2="{a:.1f}" y2="{bottom}"></line>'
                    f'{mark}<circle class="ad-hit" cx="{a:.1f}" cy="{b:.1f}" r="12">'
                    f"<title>{text(tip)}</title></circle></g>"
                )
            else:
                parts.append(f"<g>{mark}<title>{text(tip)}</title></g>")
    if marker:
        mx, my = px(marker["x"]), py(marker["y"])
        anchor = "end" if mx > (left + right) / 2 + 120 else "start"
        offset = -10 if anchor == "end" else 10
        parts.append(
            f'<line x1="{mx:.1f}" y1="{top}" x2="{mx:.1f}" y2="{bottom}" stroke="rgba(0,0,0,0.35)" '
            'stroke-dasharray="3 3"></line>'
            f'<circle class="ad-m-halo" stroke="{COLORS[0]}" cx="{mx:.1f}" cy="{my:.1f}" r="7.5"></circle>'
            f'<circle fill="{COLORS[0]}" cx="{mx:.1f}" cy="{my:.1f}" r="4"></circle>'
            f'<text class="ad-mark-label" x="{mx + offset:.1f}" y="{max(top + 12, my - 10):.1f}" '
            f'text-anchor="{anchor}">{text(marker.get("label", ""))}</text>'
        )
    parts.append("</svg>")
    return "".join(parts)


def _key(kind: str, color: str) -> str:
    """A legend swatch: line, dash, fill, step, filled, open or cross."""
    shapes = {
        "line": f'<path d="M2 6H26" stroke="{color}" stroke-width="2" fill="none"/>',
        "dash": f'<path d="M2 6H26" stroke="{color}" stroke-width="2" stroke-dasharray="6 4" fill="none"/>',
        "fill": (
            f'<rect x="2" y="3" width="24" height="7" fill="{color}" fill-opacity="0.15"/>'
            f'<path d="M2 3H26" stroke="{color}" stroke-width="2"/>'
        ),
        "step": f'<path d="M2 9H14V3H26" stroke="{color}" stroke-width="2" fill="none"/>',
        "filled": f'<circle cx="14" cy="6" r="3.5" fill="{color}"/>',
        "open": '<circle cx="14" cy="6" r="3.5" class="ad-m-open"/>',
        "cross": '<path class="ad-m-cross" d="M10 2l8 8m0-8l-8 8"/>',
    }
    shape = shapes.get(kind, shapes["line"])
    return f'<svg viewBox="0 0 28 12" aria-hidden="true">{shape}</svg>'


def legend(series: list[dict], keys: list[tuple[str, str]] = ()) -> str:
    """Legend entries: extra keys (label, kind) first, then each series with legend not False."""
    items = [
        f"<span>{_key(kind, COLORS[0])}{text(label)}</span>" for label, kind in keys
    ]
    for index, s in enumerate(series):
        if s.get("legend") is False:
            continue
        color = text(_color(s, index))
        if s.get("line") is False:
            kind = "filled"
        elif s.get("fill"):
            kind = "fill"
        elif s.get("shape") == "hv":
            kind = "step"
        else:
            kind = "dash" if s.get("dash") else "line"
        items.append(f"<span>{_key(kind, color)}{text(s.get('name', ''))}</span>")
    return f'<div class="ad-legend">{"".join(items)}</div>' if items else ""


def card(
    title: str,
    caption: str = "",
    body: str = "",
    series: list[dict] | None = None,
    keys: list[tuple[str, str]] = (),
) -> str:
    """A titled section. A line chart body gets the legend of series and keys."""
    sub = f'<span class="ad-card-sub">{text(caption)}</span>' if caption else ""
    head = f'<div class="ad-card-head"><h2>{text(title)}</h2>{sub}</div>'
    if 'class="ad-chart"' in body:
        inner = f'<div class="ad-chart-body">{legend(series or [], keys)}{body}</div>'
    else:
        inner = f'<div class="ad-card-body">{body}</div>'
    return f'<section class="ad-card">{head}{inner}</section>'


def open_button(path: str, label: str = "Open in Results Viewer") -> str:
    """A button that opens a result file (relative to the .qmd) in the Results Viewer."""
    return (
        '<div class="ad-map-actions">'
        f'<button type="button" class="ad-btn ad-btn-primary" data-open-result="{text(path)}">'
        f"{ICON_RESULTS}<span>{text(label)}</span></button>"
        f'<code class="ad-path" title="{text(path)}">{text(path)}</code></div>'
    )


def media(image_html: str, open_path: str | None = None) -> str:
    """An image with an optional Open in Results Viewer button right below it."""
    button = open_button(open_path) if open_path else ""
    return f'<div class="ad-map">{image_html}{button}</div>'


def panel(
    eyebrow: str, title: str, image_html: str, open_path: str | None = None
) -> str:
    """A large image (field, temperature, mode profile) with an optional Open in Results Viewer
    button. open_path is the result file path relative to the .qmd file."""
    sub = f'<span class="ad-card-sub">{text(eyebrow)}</span>' if eyebrow else ""
    return (
        f'<section class="ad-card"><div class="ad-card-head"><h2>{text(title)}</h2>{sub}</div>'
        f"{media(image_html, open_path)}</section>"
    )


def notes_card(title: str, paragraphs: list[str], tinted: bool = True) -> str:
    """Short paragraphs under a title. Paragraphs are HTML: they may contain <b> tags."""
    body = "".join(f"<p>{p}</p>" for p in paragraphs)
    css = "ad-card ad-tinted" if tinted else "ad-card"
    return (
        f'<section class="{css}"><div class="ad-card-head"><h2>{text(title)}</h2></div>'
        f'<div class="ad-card-body">{body}</div></section>'
    )


def setup_card(rows: list[tuple[str, str]], title: str = "Setup") -> str:
    """(label, value) rows read from the saved simulation."""
    items = "".join(f"<dt>{text(k)}</dt><dd>{text(v)}</dd>" for k, v in rows)
    return card(title, "", f'<dl class="ad-setup">{items}</dl>')


def strip(title: str, caption: str, frames: list[tuple[str, str, bool]]) -> str:
    """A row of small images: (img html, caption, highlighted)."""
    items = []
    for img, label, highlight in frames:
        css = ' class="ad-final"' if highlight else ""
        items.append(
            f"<figure{css}>{img}<figcaption>{text(label)}</figcaption></figure>"
        )
    return card(title, caption, f'<div class="ad-strip">{"".join(items)}</div>')


def table(headers: list[str], rows: list[list[str]]) -> str:
    """A small table for per-mode or per-port numbers."""
    head = "".join(f"<th>{text(h)}</th>" for h in headers)
    body = "".join(
        "<tr>" + "".join(f"<td>{text(c)}</td>" for c in row) + "</tr>" for row in rows
    )
    return (
        '<div class="ad-table-wrap"><table class="ad-table">'
        f"<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>"
    )


def pair(left: str, right: str) -> str:
    """Two sections side by side (stacked on a narrow panel). Line charts need the full width."""
    if 'class="ad-chart"' in left + right:
        raise ValueError(
            "a line chart needs the full width: give it its own card, outside pair()"
        )
    return f'<div class="ad-pair">{left}{right}</div>'


def empty(message: str) -> str:
    """A section with a single short message, for a page with nothing to show yet."""
    return f'<section class="ad-card ad-empty-card"><p class="ad-empty">{text(message)}</p></section>'


def empty_text(message: str) -> str:
    return f'<p class="ad-empty">{text(message)}</p>'


# ---------------------------------------------------------------------------
# Step-wise runs: timeline and step cards
# ---------------------------------------------------------------------------


def timeline(
    steps: list[dict],
    title: str = "Steps",
    caption: str = "Choose one to see its details",
    *,
    selected: int | None = None,
) -> str:
    """Chips and a slider over the steps of a run; at most one timeline per page.

    steps: dicts with "step" (the id, as in step_card), "label" (short, for example "03"),
    optional "value" (short text) and "state" (kept, discarded, crashed or neutral).
    selected: index of the step shown first; the newest step when None. The report panel
    keeps the chosen step when the report renders again, and follows the newest step when
    the newest was shown."""
    if not steps:
        raise ValueError(
            "timeline() needs at least one step: before the first step finishes, show "
            "empty('No finished step yet') instead of the chart and the timeline"
        )
    ids = [_step_id(s["step"]) for s in steps]
    if len({str(i) for i in ids}) != len(ids):
        raise ValueError("timeline() step ids must be unique")
    last = len(steps) - 1
    chosen = last if selected is None else min(max(int(selected), 0), last)
    chips = []
    for index, s in enumerate(steps):
        state = s.get("state") or "neutral"
        state = state if state in ("kept", "discarded", "crashed") else "neutral"
        value = s.get("value")
        chips.append(
            f'<button type="button" class="ad-seg-btn" data-index="{index}" '
            f'aria-pressed="{"true" if index == chosen else "false"}">'
            f'<i class="ad-dot ad-dot-{state}" aria-hidden="true"></i>'
            f'<b>{text(s.get("label", s["step"]))}</b>'
            + (f"<span>{text(value)}</span>" if value not in (None, "") else "")
            + "</button>"
        )
    first, final = steps[0], steps[-1]
    return (
        f'<section id="tidy3d-timeline" class="ad-card ad-timeline" data-steps="{text(json.dumps(ids))}">'
        f'<div class="ad-card-head"><h2>{text(title)}</h2>'
        f'<span class="ad-card-sub">{text(caption)}</span></div>'
        f'<div class="ad-seg-scroll"><div class="ad-seg" role="group" aria-label="{text(title)}">'
        f'{"".join(chips)}</div></div>'
        '<div class="ad-range-row">'
        f'<span class="ad-range-end">{text(first.get("label", first["step"]))}</span>'
        f'<input type="range" class="ad-range" min="0" max="{last}" step="1" value="{chosen}" '
        f'aria-label="{text(title)}">'
        f'<span class="ad-range-end">{text(final.get("label", final["step"]))}</span>'
        "</div></section>"
    )


def tag(label: str, kind: str = "neutral") -> str:
    """A small status tag: kept, discarded, crashed, best or neutral."""
    kind = kind if kind in TAG_KINDS else "neutral"
    return f'<span class="ad-tag ad-tag-{kind}">{text(label)}</span>'


def step_card(
    step,
    title: str,
    body: str,
    *,
    tags: list[str] = (),
    value: str | None = None,
    value_label: str = "",
    meta: str = "",
    selected: bool = False,
    accent: bool = False,
) -> str:
    """The details of one step; the timeline shows one step card at a time.

    step: the same id as in timeline(). tags: from tag(). value: the step's key number as
    text. body: HTML, for example media(), notes() and block()."""
    number = ""
    if value not in (None, ""):
        css = ' class="ad-accent"' if accent else ""
        label = f"<span>{text(value_label)}</span>" if value_label else ""
        number = f'<span class="ad-step-value">{label}<b{css}>{text(value)}</b></span>'
    info = f'<p class="ad-step-meta">{text(meta)}</p>' if meta else ""
    return (
        f'<section class="ad-card ad-step" data-step="{text(_step_id(step))}"{"" if selected else " hidden"}>'
        f'<div class="ad-card-head ad-step-head"><h2>{text(title)}</h2>{"".join(tags)}{number}</div>'
        f"{info}{body}</section>"
    )


def notes(items: list[tuple[str, str]]) -> str:
    """Labelled short texts side by side, for example a hypothesis and a lesson. Texts are escaped."""
    cells = "".join(
        f'<div><h3 class="ad-label">{text(label)}</h3><p>{text(value)}</p></div>'
        for label, value in items
    )
    return f'<div class="ad-notes">{cells}</div>'


def block(label: str, body: str, note: str = "") -> str:
    """A labelled block with a hairline above it."""
    extra = f" <span>{text(note)}</span>" if note else ""
    return f'<div class="ad-block"><h3 class="ad-label">{text(label)}{extra}</h3>{body}</div>'


TOKEN = re.compile(
    r"(?P<c>#.*$)"
    r"|(?P<s>\"[^\"]*\"|'[^']*')"
    r"|(?P<k>\b(?:def|return|import|from|as|if|else|elif|for|in|while|class|None|True|False|and|or|not|with|lambda)\b)"
    r"|(?P<n>\b\d+(?:\.\d+)?\b)"
)


def _highlight(code: str) -> str:
    out, position = [], 0
    for match in TOKEN.finditer(code):
        out.append(text(code[position : match.start()]))
        out.append(f'<span class="hl-{match.lastgroup}">{text(match.group())}</span>')
        position = match.end()
    out.append(text(code[position:]))
    return "".join(out)


def code_diff(before: str, after: str, max_lines: int = MAX_DIFF_LINES) -> str:
    """A unified diff of two Python sources, in the editor's colours; "" when they are equal."""
    lines = [
        line
        for line in difflib.unified_diff(
            before.splitlines(), after.splitlines(), lineterm="", n=1
        )
        if not line.startswith(("+++", "---"))
    ]
    if not lines:
        return ""
    hidden = max(0, len(lines) - max_lines)
    rows, old, new = [], 0, 0
    for line in lines[:max_lines]:
        hunk = re.match(r"@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@", line)
        if hunk:
            if rows:
                rows.append(
                    '<div class="ad-diff-row ad-diff-hunk"><span class="ln">⋯</span>'
                    '<span class="sg"></span><span class="tx"></span></div>'
                )
            old, new = int(hunk[1]), int(hunk[2])
            continue
        if line.startswith("+"):
            kind, number, sign = "add", new, "+"
            new += 1
        elif line.startswith("-"):
            kind, number, sign = "del", old, "−"
            old += 1
        else:
            kind, number, sign = "ctx", new, ""
            old += 1
            new += 1
        rows.append(
            f'<div class="ad-diff-row ad-diff-{kind}"><span class="ln">{number}</span>'
            f'<span class="sg">{sign}</span><span class="tx">{_highlight(line[1:])}</span></div>'
        )
    if hidden:
        rows.append(
            '<div class="ad-diff-row ad-diff-hunk"><span class="ln">⋯</span><span class="sg"></span>'
            f'<span class="tx">{hidden} more lines</span></div>'
        )
    return (
        f'<div class="ad-diff"><div class="ad-diff-lines">{"".join(rows)}</div></div>'
    )


def page(parts: list[str]) -> str:
    """The whole dashboard as one raw HTML block; print it from a cell with `#| output: asis`."""
    return (
        "```{=html}\n"
        + STYLE
        + '<div class="ad">'
        + "".join(parts)
        + "</div>"
        + SCRIPT
        + "\n```"
    )
